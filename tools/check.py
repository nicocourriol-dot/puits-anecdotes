import json
import sys
from pathlib import Path

BUILD = Path(__file__).resolve().parent.parent / "data" / "build"

def main() -> int:
    cards = json.loads((BUILD / "cards.json").read_text(encoding="utf-8"))
    errors = []
    seen_ids = set()

    for c in cards:
        if c["id"] in seen_ids:
            errors.append(f"Doublon id: {c['id']}")
        seen_ids.add(c["id"])
        if not c.get("phon") or not c.get("cle_rime"):
            errors.append(f"Phonétique manquante: {c['titre']}")
        if len(c.get("resume", "")) < 25:
            errors.append(f"Résumé trop court: {c['titre']}")
        if any("Catégorie:" in cat for cat in c.get("categories", [])):
            errors.append(f"Préfixe Catégorie: restant: {c['titre']}")

    if errors:
        for e in errors[:25]:
            print("ERR:", e)
        print(f"ÉCHEC : {len(errors)} erreur(s)")
        return 1

    print(f"CHECK OK : {len(cards)} fiches validées, 0 erreur")
    return 0

if __name__ == "__main__":
    sys.exit(main())
