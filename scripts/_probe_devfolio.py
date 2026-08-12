"""Ad-hoc probe for Devfolio API — page 1 vs page 2, status/private/type breakdown."""
import httpx

CLIENT = httpx.Client(
    timeout=90,
    follow_redirects=True,
    headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"},
)


def probe(url: str) -> dict:
    r = CLIENT.get(url)
    r.raise_for_status()
    return r.json()


def summarize(d: dict) -> None:
    res = d.get("result", [])
    priv = sum(1 for r in res if r.get("private"))
    pub = sum(1 for r in res if not r.get("private"))
    statuses: dict = {}
    for r in res:
        statuses[r.get("status")] = statuses.get(r.get("status"), 0) + 1
    types = {r.get("type") for r in res}
    print(f"count={d.get('count')} pages={d.get('pages')} len={len(res)} priv/pub={priv}/{pub}")
    print(f"statuses={statuses} types={types}")
    if res:
        print(f"first slugs: {[r.get('slug') for r in res[:3]]}")


if __name__ == "__main__":
    base = "https://api.devfolio.co/api/hackathons"
    d1 = probe(f"{base}?page=1&type=HACKATHON")
    d2 = probe(f"{base}?page=2&type=HACKATHON")
    print("== page 1 ==")
    summarize(d1)
    print("== page 2 ==")
    summarize(d2)
    ids1 = {r.get("uuid") for r in d1.get("result", [])}
    ids2 = {r.get("uuid") for r in d2.get("result", [])}
    print(f"== overlap: {len(ids1 & ids2)}, unique p1={len(ids1)}, unique p2={len(ids2)}")