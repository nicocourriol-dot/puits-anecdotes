import json, re, sys
from pathlib import Path

SRC = Path("data/collecte_auto/pepites_rap_final.jsonl")
BL = Path("data/collecte_auto/blacklist.txt")
OUT = Path("data/collecte_auto/pepites_rap_curated.jsonl")
DROPPED = Path("data/collecte_auto/blacklist_dropped.jsonl")

exact = set()
patterns = []
for raw in BL.read_text(encoding="utf-8").splitlines():
    line = raw.strip()
    if not line or line.startswith("#"):
        continue
    if line.startswith("re:"):
        patterns.append(re.compile(line[3:], re.I))
    else:
        exact.add(line.lower())

kept, dropped = [], []
for line in SRC.read_text(encoding="utf-8").splitlines():
    if not line.strip():
        continue
    r = json.loads(line)
    nom = (r.get("nom") or "").strip()
    if nom.lower() in exact or any(p.search(nom) for p in patterns):
        dropped.append(r)
    else:
        kept.append(r)

OUT.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in kept), encoding="utf-8")
DROPPED.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in dropped), encoding="utf-8")
print(f"Curated: {len(kept)} | Exclus: {len(dropped)} -> {OUT}")
