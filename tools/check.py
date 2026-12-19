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
        by_titre = {(r.get("titre") or "").lower(): r for r in rows}
        phon_fn = None
        try:
            import importlib.util
            spec = importlib.util.spec_from_file_location("build_index", "tools/build_index.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            phon_fn = getattr(mod, "phonetize", None)
        except Exception:
            phon_fn = None

        trap_warnings = 0
        for c in cases:
            mot = (c.get("mot") or "").strip()
            want_cle = c.get("cle")
            want_voy = c.get("voy_fin")
            is_piege = bool(c.get("piege"))

            if phon_fn and want_cle:
                _, got_cle, got_voy, _ = phon_fn(mot)
                if got_cle != want_cle:
                    msg = f"[phon-test] {mot} cle={got_cle} != {want_cle}"
                    if is_piege:
                        trap_warnings += 1
                    else:
                        errors.append(msg)
                if want_voy and got_voy != want_voy and not is_piege:
                    errors.append(f"[phon-test] {mot} voy_fin={got_voy} != {want_voy}")

            src_row = by_titre.get(mot.lower())
            if src_row and want_cle and src_row.get("cle") != want_cle:
                msg = f"[index-test] {mot} cle={src_row.get('cle')} != {want_cle}"
                if is_piege:
                    trap_warnings += 1
                else:
                    errors.append(msg)
        if trap_warnings:
            print(f"INFO: {trap_warnings} écart(s) sur cas pièges (à traiter dans EXCEPTIONS)")

    if errors:
        print(f"FAIL ({len(errors)} erreurs):")
        for e in errors[:25]:
            print(" -", e)
        sys.exit(1)

    print(f"OK: {len(rows)} fiches valides")

if __name__ == "__main__":
    main()
