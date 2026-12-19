import json
from pathlib import Path

CASES = [
    # 10 pièges (homographes, nasales, liaisons, finales muettes)
    {"mot": "chien", "cle": "5", "voy_fin": "5", "piege": True, "note": "diphtongue nasale -ien"},
    {"mot": "poisson", "cle": "s3", "voy_fin": "3", "piege": True, "note": "homographe poison vs poisson (s)"},
    {"mot": "poison", "cle": "z3", "voy_fin": "3", "piege": True, "note": "homographe poisson vs poison (z)"},
    {"mot": "judas", "cle": "a", "voy_fin": "a", "piege": True, "note": "s final muet"},
    {"mot": "cerbere", "cle": "Eʁ", "voy_fin": "E", "piege": True, "note": "accent grave + r final"},
    {"mot": "banquo", "cle": "o", "voy_fin": "o", "piege": True, "note": "digraphe qu = k, finale o"},
    {"mot": "mort", "cle": "Oʁ", "voy_fin": "O", "piege": True, "note": "t muet, r prononcé"},
    {"mot": "fils", "cle": "s", "voy_fin": "i", "piege": True, "note": "liaison/homographe singulier vs pluriel"},
    {"mot": "femme", "cle": "am", "voy_fin": "a", "piege": True, "note": "em noté a (non nasal)"},
    {"mot": "paon", "cle": "@", "voy_fin": "@", "piege": True, "note": "ao nasal = @"},

    # 40 cas supplémentaires (mythologie, histoire, lexique, rimes riches)
    {"mot": "achille", "cle": "il", "voy_fin": "i", "piege": False},
    {"mot": "ajax", "cle": "aks", "voy_fin": "a", "piege": False},
    {"mot": "apollon", "cle": "3", "voy_fin": "3", "piege": False},
    {"mot": "ares", "cle": "Es", "voy_fin": "E", "piege": False},
    {"mot": "artemis", "cle": "is", "voy_fin": "i", "piege": False},
    {"mot": "athena", "cle": "a", "voy_fin": "a", "piege": False},
    {"mot": "atlas", "cle": "as", "voy_fin": "a", "piege": False},
    {"mot": "attila", "cle": "a", "voy_fin": "a", "piege": False},
    {"mot": "auguste", "cle": "yst", "voy_fin": "y", "piege": False},
    {"mot": "babylone", "cle": "On", "voy_fin": "O", "piege": False},
    {"mot": "barbe", "cle": "aʁb", "voy_fin": "a", "piege": False},
    {"mot": "belisaire", "cle": "Eʁ", "voy_fin": "E", "piege": False},
    {"mot": "borgia", "cle": "a", "voy_fin": "a", "piege": False},
    {"mot": "brutus", "cle": "ys", "voy_fin": "y", "piege": False},
    {"mot": "caligula", "cle": "a", "voy_fin": "a", "piege": False},
    {"mot": "carthage", "cle": "aZ", "voy_fin": "a", "piege": False},
    {"mot": "cassandre", "cle": "@dʁ", "voy_fin": "@", "piege": False},
    {"mot": "cesar", "cle": "aʁ", "voy_fin": "a", "piege": False},
    {"mot": "charon", "cle": "3", "voy_fin": "3", "piege": False},
    {"mot": "circe", "cle": "e", "voy_fin": "e", "piege": False},
    {"mot": "cleopatre", "cle": "atʁ", "voy_fin": "a", "piege": False},
    {"mot": "cronos", "cle": "Os", "voy_fin": "O", "piege": False},
    {"mot": "dante", "cle": "@t", "voy_fin": "@", "piege": False},
    {"mot": "dracula", "cle": "a", "voy_fin": "a", "piege": False},
    {"mot": "faust", "cle": "ost", "voy_fin": "o", "piege": False},
    {"mot": "goliath", "cle": "at", "voy_fin": "a", "piege": False},
    {"mot": "hades", "cle": "Es", "voy_fin": "E", "piege": False},
    {"mot": "hannibal", "cle": "al", "voy_fin": "a", "piege": False},
    {"mot": "hector", "cle": "Oʁ", "voy_fin": "O", "piege": False},
    {"mot": "hercule", "cle": "yl", "voy_fin": "y", "piege": False},
    {"mot": "hydra", "cle": "a", "voy_fin": "a", "piege": False},
    {"mot": "icar", "cle": "aʁ", "voy_fin": "a", "piege": False},
    {"mot": "jason", "cle": "3", "voy_fin": "3", "piege": False},
    {"mot": "lilith", "cle": "it", "voy_fin": "i", "piege": False},
    {"mot": "meduse", "cle": "yz", "voy_fin": "y", "piege": False},
    {"mot": "minotaure", "cle": "Oʁ", "voy_fin": "O", "piege": False},
    {"mot": "neptune", "cle": "yn", "voy_fin": "y", "piege": False},
    {"mot": "odyssee", "cle": "e", "voy_fin": "e", "piege": False},
    {"mot": "orphee", "cle": "e", "voy_fin": "e", "piege": False},
    {"mot": "zeus", "cle": "øs", "voy_fin": "ø", "piege": False},
]

def main():
    assert len(CASES) == 50, f"Attendu 50 cas, got {len(CASES)}"
    pieges = sum(1 for c in CASES if c.get("piege"))
    assert pieges == 10, f"Attendu 10 pièges, got {pieges}"
    out = Path("tests/rimes.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(CASES, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"OK: {len(CASES)} cas écrits dans {out} (dont {pieges} pièges)")

if __name__ == "__main__":
    main()
