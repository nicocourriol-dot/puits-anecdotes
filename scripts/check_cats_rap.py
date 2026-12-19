import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path.cwd()
CFG_PATH = ROOT / "data/collecte_auto/config_rap.json"
OUT_PATH = ROOT / "data/collecte_auto/cats_check.json"

API = "https://fr.wikipedia.org/w/api.php"
UA = "Mozilla/5.0 (Android; Termux) puits-anecdotes-checker/1.0"

def fetch_cat_info(titles: list[str]) -> dict[str, dict]:
    params = {
        "action": "query",
        "titles": "|".join(titles),
        "prop": "categoryinfo",
        "format": "json",
    }
    url = API + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=25) as r:
        data = json.loads(r.read().decode("utf-8"))

    pages = data.get("query", {}).get("pages", {})
    out = {}
    for page in pages.values():
        title = page.get("title", "")
        missing = "missing" in page
        info = page.get("categoryinfo") or {}
        out[title] = {
            "exists": not missing,
            "size": info.get("size", 0),
            "pages": info.get("pages", 0),
            "subcats": info.get("subcats", 0),
            "files": info.get("files", 0),
        }
    return out

def main():
    cfg = json.loads(CFG_PATH.read_text(encoding="utf-8"))
    cats = cfg["categories"]
    results = []

    # L'API MediaWiki accepte jusqu'à 50 titres par requête
    for i in range(0, len(cats), 50):
        chunk = cats[i:i + 50]
        titles = [item["cat"] for item in chunk]
        info_map = fetch_cat_info(titles)
        for item in chunk:
            cat = item["cat"]
            meta = info_map.get(cat, {"exists": False, "size": 0, "pages": 0, "subcats": 0, "files": 0})
            results.append({"cat": cat, "pack": item["pack"], **meta})
        time.sleep(0.6)

    OUT_PATH.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")

    ok = [r for r in results if r["exists"]]
    ko = [r for r in results if not r["exists"]]

    print(f"Total vérifié: {len(results)} | Existantes: {len(ok)} | Absentes: {len(ko)}\n")
    print(f"{'TOTAL':>6} {'PAGES':>6} {'SOUS':>5}  {'PACK':20s}  CATÉGORIE")
    for r in sorted(ok, key=lambda x: -x["size"]):
        print(f"{r['size']:6d} {r['pages']:6d} {r['subcats']:5d}  {r['pack']:20s}  {r['cat']}")

    if ko:
        print("\nAbsentes / à corriger :")
        for r in ko:
            print(f"  - {r['cat']} ({r['pack']})")

if __name__ == "__main__":
    main()
