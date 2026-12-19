import json, time, urllib.parse, urllib.request
from pathlib import Path

CACHE_PATH = Path("data/enrich_cache.json")
cache = json.loads(CACHE_PATH.read_text(encoding="utf-8")) if CACHE_PATH.exists() else {}

def fetch_summary(title: str):
    key = title.strip().lower()
    if key in cache:
        return cache[key]
    url = "https://fr.wikipedia.org/api/rest_v1/page/summary/" + urllib.parse.quote(title.replace(" ", "_"))
    req = urllib.request.Request(url, headers={"User-Agent": "PuitsAnecdotesEnrich/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=8) as r:
            data = json.loads(r.read().decode("utf-8"))
        extract = (data.get("extract") or "").strip()
        if extract and data.get("type") != "disambiguation":
            cache[key] = extract[:420]
            return cache[key]
    except Exception:
        pass
    cache[key] = ""
    return ""

p = Path("data/puits_index.json")
items = json.loads(p.read_text(encoding="utf-8"))
updated = 0

for it in items:
    acc = str(it.get("accroche") or "").strip()
    nom = str(it.get("nom") or "").strip()
    if not nom or len(acc) >= 90:
        continue
    ext = fetch_summary(nom)
    if ext and len(ext) > len(acc):
        it["accroche"] = ext
        updated += 1
        if updated % 25 == 0:
            CACHE_PATH.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"Enrichies: {updated}")
        time.sleep(0.15)

CACHE_PATH.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")
p.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"Terminé. Fiches mises à jour: {updated}")
