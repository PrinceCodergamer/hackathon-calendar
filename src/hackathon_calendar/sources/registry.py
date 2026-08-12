"""Registry mapping adapter names -> classes; driven by SRC_* config toggles."""
from ..core.config import get_settings
from .base import BaseAdapter

# Populated by adapter modules (imported below) via @register.
_REGISTRY: dict[str, type[BaseAdapter]] = {}


def register(cls: type[BaseAdapter]) -> type[BaseAdapter]:
    _REGISTRY[cls.name] = cls
    return cls


def get_adapter(name: str) -> BaseAdapter:
    if name not in _REGISTRY:
        raise KeyError(f"No adapter named {name!r}; registered: {sorted(_REGISTRY)}")
    return _REGISTRY[name]()


def enabled_adapters() -> list[BaseAdapter]:
    """Instances for every adapter whose SRC_<name> toggle is on."""
    settings = get_settings()
    out = []
    for name, cls in _REGISTRY.items():
        if getattr(settings, f"src_{name}", False):
            out.append(cls())
    return out


def all_adapters() -> list[BaseAdapter]:
    return [cls() for cls in _REGISTRY.values()]


# Import adapter modules so their @register calls populate the registry.
from . import commudle, devfolio, devpost, unstop  # noqa: E402,F401