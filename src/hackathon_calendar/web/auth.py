"""Clerk JWT verification for the web API.

The flow: Clerk frontend SDK (React) signs the user in; the browser holds a
Clerk session JWT. Every /api request carries it as `Authorization: Bearer …`.
This module verifies that token against Clerk's public JWKS and re-checks the
email against WEB_ALLOWED_EMAILS (defense in depth on top of Clerk's own
allowlist), then maps the user onto the app's single owner chat id so the
existing Telegram/bot data model keeps working unchanged.
"""
from __future__ import annotations

import base64
import hmac
import logging
import time
from dataclasses import dataclass

import httpx
from fastapi import Depends, Header, HTTPException, status

from ..core.config import get_settings

log = logging.getLogger(__name__)

# Cached JWKS (Clerk keys rotate rarely; refresh every 15 min).
_JWKS_CACHE: dict[str, object] = {"keys": []}
_JWKS_FETCHED_AT: float = 0.0
_JWKS_TTL = 15 * 60


@dataclass(frozen=True)
class WebUser:
    """The authenticated owner behind a Clerk session."""

    clerk_user_id: str
    email: str
    name: str | None
    chat_id: int  # owner's chat id — maps web actions onto existing Subscriptions


def derive_issuer(publishable_key: str) -> str:
    """Derive Clerk's frontend API issuer from a `pk_…` key.

    The key is `pk_<env>_<base64(<subdomain>.clerk.accounts)>`; base64-decoding
    the last segment yields the issuer host.
    """
    if not publishable_key:
        return ""
    # pk_test_Y2Fy… / pk_live_Y2Fy…
    for prefix in ("pk_test_", "pk_live_"):
        if publishable_key.startswith(prefix):
            encoded = publishable_key[len(prefix):]
            break
    else:
        return ""
    try:
        padded = encoded + "=" * (-len(encoded) % 4)
        host = base64.urlsafe_b64decode(padded).decode("utf-8")
    except Exception:  # noqa: BLE001 - malformed key, just no issuer
        return ""
    if not host.endswith(".clerk.accounts"):
        return ""
    return f"https://{host}"


def _issuer() -> str:
    settings = get_settings()
    if settings.clerk_issuer:
        return settings.clerk_issuer.rstrip("/")
    derived = derive_issuer(settings.clerk_publishable_key)
    if not derived:
        raise HTTPException(
            status_code=500,
            detail="Clerk not configured: set CLERK_ISSUER (or CLERK_PUBLISHABLE_KEY).",
        )
    return derived


def _jwk_from_kid(token_payload: dict, keys: list[dict]) -> dict | None:
    """Pick the signing key matching the JWT header's `kid`."""
    kid = token_payload.get("header", {}).get("kid")
    if not kid:
        return None
    for key in keys:
        if key.get("kid") == kid and key.get("kty") == "RSA":
            return key
    return None


def _cached_jwks() -> list[dict]:
    """JWKS from `{issuer}/.well-known/jwks.json`, cached with TTL."""
    global _JWKS_CACHE, _JWKS_FETCHED_AT
    now = time.time()
    if _JWKS_CACHE.get("keys") and now - _JWKS_FETCHED_AT < _JWKS_TTL:
        return _JWKS_CACHE["keys"]
    url = f"{_issuer()}/.well-known/jwks.json"
    try:
        resp = httpx.get(url, timeout=10, follow_redirects=True)
        resp.raise_for_status()
        _JWKS_CACHE = resp.json()
        _JWKS_FETCHED_AT = now
        return _JWKS_CACHE.get("keys", [])
    except Exception as exc:  # noqa: BLE001
        log.warning("jwks fetch failed: %r", exc)
        return _JWKS_CACHE.get("keys", [])  # stale keys better than nothing


def verify_token(token: str) -> WebUser:
    """Verify a Clerk session JWT; raise HTTPException(401) when invalid."""
    if not token:
        raise HTTPException(status_code=401, detail="Missing bearer token.")

    try:
        from jose import jwt
    except ImportError as exc:  # pragma: no cover - fail loudly, jose is a dep
        raise HTTPException(status_code=500, detail="jose not installed.") from exc

    try:
        header = jwt.get_unverified_header(token)
    except Exception:  # noqa: BLE001 - malformed/non-JWT bearer → clean 401, never 500
        raise HTTPException(status_code=401, detail="Invalid session token.")
    keys = _cached_jwks()
    signing_key = _jwk_from_kid({"header": header}, keys)

    try:
        payload = jwt.decode(
            token,
            signing_key or None,  # noqa: E501
            algorithms=["RS256"],
            issuer=_issuer(),
            options={"verify_aud": False},  # Clerk sets azp (frontend API), not aud
        )
    except Exception as exc:  # noqa: BLE001 - any jose failure → unauthorized
        log.info("clerk token verify failed: %r", exc)
        raise HTTPException(status_code=401, detail="Invalid or expired session.") from exc

    email = (payload.get("email") or payload.get("email_address") or "").lower()
    allowed = [e.strip().lower() for e in get_settings().web_allowed_emails if e.strip()]
    if allowed and email not in allowed:
        log.info("rejecting clerk user %s: email not allowed", email)
        raise HTTPException(status_code=403, detail="Email not authorized.")

    chat_ids = get_settings().allowed_chat_ids
    if not chat_ids:
        raise HTTPException(status_code=500, detail="ALLOWED_CHAT_IDS not configured.")

    return WebUser(
        clerk_user_id=payload.get("sub", ""),
        email=email,
        name=payload.get("name") or payload.get("first_name"),
        chat_id=chat_ids[0],
    )


def require_user(authorization: str | None = Header(default=None)) -> WebUser:
    """FastAPI dependency: `user: WebUser = Depends(require_user)`."""
    if not authorization:
        raise HTTPException(status_code=401, detail="Missing Authorization header.")
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(status_code=401, detail="Expected 'Bearer <token>'.")
    return verify_token(token)


def require_upload_authorization(authorization: str | None = Header(default=None)) -> bool:
    """Session-upload endpoint guard: allow either a valid Clerk session or UPLOAD_TOKEN.

    Returns True once authorized (Clerk or token) so the caller can proceed.
    """
    if authorization:
        scheme, _, value = authorization.partition(" ")
        if scheme.lower() == "bearer":
            # If a shared upload token is configured, accept it (constant-time)
            # BEFORE trying Clerk: `verify_token` can raise 500 when Clerk isn't
            # configured yet, and an arbitrary token being parsed as a JWT is
            # wasted work anyway.
            token = get_settings().upload_token
            if token and hmac.compare_digest(value, token):
                return True
            # Otherwise treat it as a Clerk session.
            try:
                verify_token(value)
                return True
            except HTTPException:
                pass
    # Empty upload_token means "no extra secret set" — still require Clerk.
    raise HTTPException(status_code=401, detail="Not authorized.")
