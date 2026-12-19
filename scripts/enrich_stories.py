import json, re, time, urllib.parse, urllib.request
from pathlib import Path

OUT_CACHE = Path("data/story_cache.json")
cache = json.loads(OUT_CACHE.read_text(encoding="utf-8")) if OUT_CACHE.exists() else {}

def fetch_story_snippet(title: str) -> str:
    key = title.strip().lower()
    if key in cache:
        return cache[key]
    clean = re.sub(r"\s*\([^)]*\)\s*$", "", title).strip()
    qs = urllib.parse.urlencode({
        "action": "query",
        "format": "json",
        "prop": "extracts",
        "explaintext": "1",
        "exsectionformat": "plain",
        "redirects": "1",
        "titles": clean,
    })
    url = f"https://fr.wikipedia.org/w/api.php?{qs}"
    req = urllib.request.Request(url, headers={"User-Agent": "PuitsAnecdotesStories/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=8) as r:
            data = json.loads(r.read().decode("utf-8"))
        pages = data.get("query", {}).get("pages", {})
        for _, pg in pages.items():
            ext = (pg.get("extract") or "").strip()
            if not ext:
                continue
            paras = [p.strip() for p in re.split(r"\n{2,}", ext) if len(p.strip()) > 60]
            # Chercher un paragraphe qui n'est pas juste "né le ... mort le ..." et pas une section bibliographie
            for p in paras[1:6]:
                if re.search(r"(bibliographie|notes et r[ée]f[ée]rences|voir aussi|articles connexes)", p, re.I):
                    continue
                if re.search(r"(condamn|fusill|guillotin|évad|espion|vol|incend|duel|proc[èe]s|arrest|tortur|myster|rumeur|trahis|déguis|surnom)", p, re.I):
                    cache[key] = p[:380]
                    return cache[key]
            if len(paras) > 1:
                cache[key] = paras[1][:340]
                return cache[key]
    except Exception:
        pass
    cache[key] = ""
    return ""

targets = ["reel.json", "mythes.json", "fiction.json"]
added = 0
for fname in targets:
    p = Path(fname)
    if not p.exists():
        continue
    items = json.loads(p.read_text(encoding="utf-8"))
    for it in items:
        if not isinstance(it, dict):
            continue
        nom = str(it.get("nom") or it.get("n") or "").strip()
        acc = str(it.get("accroche") or it.get("a") or "").strip()
        if not nom or len(nom.split()) > 5:
            continue
        # Cibler les fiches biographiques plates (naissance/mort) sans fait marquant explicite
        if re.search(r"\b(n[ée]e? le|mort[ée]? le|est un(e)? (écrivain|acteur|homme|femme|contrebandier|chef))\b", acc, re.I) and not re.search(r"(condamn|fusill|guillotin|évad|espion|surnom|trahis)", acc, re.I):
            snip = fetch_story_snippet(nom)
            if snip and snip not in acc:
                it["accroche"] = f"{acc} — Fait : {snip}"
                added += 1
                if added % 20 == 0:
                    OUT_CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")
                    p.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
                    print(f"Ajouts narratifs: {added}")
                time.sleep(0.15)
    p.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")

OUT_CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"Terminé -> {added} fiches enrichies avec un passage narratif")
