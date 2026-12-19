import re
import json
import sys
from pathlib import Path

AXES = {
    "trahisons_proces",
    "milieu_hors_la_loi",
    "pactes_occulte_cas",
    "empires_guerre",
    "creatures_totems",
    "dieux_enfers",
}

def main():
    index_path = Path("data/puits_index.json")
    if not index_path.exists():
        print("MISSING data/puits_index.json")
        sys.exit(1)

    rows = json.loads(index_path.read_text(encoding="utf-8"))
    if isinstance(rows, dict):
        rows = rows.get("items") or rows.get("fiches") or []

    errors = []
    for i, r in enumerate(rows):
        axe = r.get("axe")
        if axe not in AXES:
            errors.append(f"[{i}] axe invalide: {axe!r} ({r.get('titre')})")
        if not r.get("cle"):
            errors.append(f"[{i}] cle manquante: {r.get('titre')}")
        resume = (r.get("resume_court") or r.get("resume") or "")
        if resume.endswith("…") or resume.endswith("..."):
            errors.append(f"[{i}] troncature finale: {r.get('titre')}")
        if "\\" in resume or re.search(r"/(?:[^\s/]{1,25}/|[^\s/]*[ipaɛɔœ̃ɑ̃ʁʃʒ][^\s/]*)", resume):
            errors.append(f"[{i}] phonetique brute dans resume: {r.get('titre')}")

    rimes_test = Path("tests/rimes.json")
    if rimes_test.exists():
        cases = json.loads(rimes_test.read_text(encoding="utf-8"))
        by_titre = { (r.get("titre") or "").lower(): r for r in rows }
        for c in cases:
            src = by_titre.get((c.get("mot") or "").lower())
            if not src:
                continue
            want_cle = c.get("cle")
            if want_cle and src.get("cle") != want_cle:
                errors.append(f"[test] {c.get('mot')} cle={src.get('cle')} != {want_cle}")

    if errors:
        print(f"FAIL ({len(errors)} erreurs):")
        for e in errors[:25]:
            print(" -", e)
        sys.exit(1)

    print(f"OK: {len(rows)} fiches valides")

if __name__ == "__main__":
    main()
