import json, re, time, urllib.parse, urllib.request
from pathlib import Path

CACHE_PATH = Path("data/enrich_cache.json")
cache = json.loads(CACHE_PATH.read_text(encoding="utf-8")) if CACHE_PATH.exists() else {}

def clean_wikt(text: str) -> str:
    t = re.sub(r"\\[^\\]+\\", " ", text)
    t = re.sub(r"→\s*Modifier la liste d[’']anagrammes.*$", "", t, flags=re.S)
    t = re.sub(r"\(se conjugue[^)]*\)", "", t)
    t = re.sub(r"\s{2,}", " ", t).strip(" .;-")
    return t

def fetch_wiki(title: str) -> str:
    key = title.strip().lower()
    if key in cache:
        return cache[key]
    clean_title = re.sub(r"\s*\([^)]*\)\s*$", "", title).strip()
    url = "https://fr.wikipedia.org/api/rest_v1/page/summary/" + urllib.parse.quote(clean_title.replace(" ", "_"))
    req = urllib.request.Request(url, headers={"User-Agent": "PuitsAnecdotesEnrich/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=8) as r:
            data = json.loads(r.read().decode("utf-8"))
        extract = (data.get("extract") or "").strip()
        if extract and data.get("type") != "disambiguation":
            cache[key] = extract[:450]
            return cache[key]
    except Exception:
        pass
    cache[key] = ""
    return ""

targets = ["data/puits_index.json", "reel.json", "mythes.json", "fiction.json"]
total_updated = 0
total_cleaned = 0

for fname in targets:
    p = Path(fname)
    if not p.exists():
        continue
    items = json.loads(p.read_text(encoding="utf-8"))
    changed = False
    for it in items:
        if not isinstance(it, dict):
            continue
        nom = str(it.get("nom") or "").strip()
        acc = str(it.get("accroche") or "").strip()
        if not nom:
            continue

        # 1. Nettoyage bruit Wiktionnaire
        if re.search(r"(anagrammes|prononciation \?|se conjugue|\\[^\\]+\\)", acc, re.I):
            cleaned = clean_wikt(acc)
            if cleaned and cleaned != acc:
                it["accroche"] = cleaned
                acc = cleaned
                total_cleaned += 1
                changed = True

        # 2. Enrichissement Wikipédia si trop court ou simple renvoi "Pluriel de..."
        if len(acc) < 95 or re.match(r"^(pluriel de|f[ée]minin de|variante de)\b", acc, re.I):
            ext = fetch_wiki(nom)
            if ext and len(ext) > len(acc):
                it["accroche"] = ext
                total_updated += 1
                changed = True
                if total_updated % 25 == 0:
                    CACHE_PATH.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")
                    p.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
                    print(f"[{fname}] Enrichies: {total_updated} | Nettoyées: {total_cleaned}")
                time.sleep(0.12)

    if changed:
        p.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")

CACHE_PATH.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"Terminé -> Enrichies: {total_updated} | Nettoyées: {total_cleaned}")
