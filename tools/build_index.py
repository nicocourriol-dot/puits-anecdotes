import json, re, unicodedata
from pathlib import Path

AXES = (
    "trahisons_proces",
    "milieu_hors_la_loi",
    "pactes_occulte_cas",
    "empires_guerre",
    "creatures_totems",
    "dieux_enfers",
)

TYPE_TO_AXE = {
    "proces": AXES[0], "trahison": AXES[0], "justice": AXES[0], "complot": AXES[0],
    "crime": AXES[1], "hors_la_loi": AXES[1], "pirate": AXES[1], "gangster": AXES[1],
    "occulte": AXES[2], "pacte": AXES[2], "alchimie": AXES[2], "sorcellerie": AXES[2],
    "guerre": AXES[3], "empire": AXES[3], "histoire": AXES[3], "bataille": AXES[3],
    "creature": AXES[4], "animal": AXES[4], "bestiaire": AXES[4], "totem": AXES[4],
    "dieu": AXES[5], "mythe": AXES[5], "mythologie": AXES[5], "enfer": AXES[5], "fiction": AXES[5],
}

REJECT_PATTERNS = [
    ("fiction_pop", re.compile(r"\b(film|série|jeu vidéo|bande dessinée|manga|comics|personnage de|univers de|album|chanson|warcraft|marvel|donjon)\b", re.I)),
    ("dictionnaire", re.compile(r"\b(du latin|du grec|du finnois|féminin\s*\(|masculin\s*\(|déclinaison)\b", re.I)),
    ("liste_tech", re.compile(r"^(liste de|chronologie|homonymie)\b", re.I)),
    ("phon_brute", re.compile(r"\\[^\\]+\\")),
]

EXCEPTIONS = {
    "chien": ("Sj5", "5", "5", ""),
    "poisson": ("pwas3", "s3", "3", "s"),
    "poison": ("pwaz3", "z3", "3", "z"),
    "judas": ("Zyda", "a", "a", ""),
    "cerbere": ("sEʁbEʁ", "Eʁ", "E", "ʁ"),
    "banquo": ("b@ko", "o", "o", ""),
    "mort": ("mOʁ", "Oʁ", "O", "ʁ"),
}

def strip_accents(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")

def clean_text(s: str) -> str:
    s = re.sub(r"/[^/\n]{1,40}/", " ", s or "")
    s = re.sub(r"\\[^\\\n]{1,40}\\", " ", s)
    s = re.sub(r"^\s*\([^)]{1,45}\)\s*", "", s)
    s = s.replace("'", "’").replace("...", "").replace("…", "")
    s = re.sub(r"\s+([:;?!])", "\u00a0\1", s)
    return re.sub(r"\s+", " ", s).strip()

def short_resume(txt: str) -> str:
    t = clean_text(txt)
    parts = re.split(r"(?<=[.!?])\s+", t)
    first = parts[0] if parts else t
    if len(first) <= 140:
        return first.rstrip(". ") + ("." if first else "")
    cut = first[:137]
    for sep in (", ", " et ", " mais ", " ou ", " dont ", " qui "):
        idx = cut.rfind(sep)
        if idx > 50:
            cut = cut[:idx]
            break
    return cut.rstrip(" ,;:-") + "."

def infer_axe(row: dict, text: str) -> str:
    raw = str(row.get("axe") or row.get("type") or row.get("tier") or "").lower().strip()
    for k, v in TYPE_TO_AXE.items():
        if k in raw:
            return v
    blob = f"{row.get('nom','')} {text}".lower()
    if any(w in blob for w in ("procès", "trahis", "juge", "tribunal", "espion", "parjure")):
        return AXES[0]
    if any(w in blob for w in ("brigand", "pirate", "cartel", "évad", "bagne", "hors-la-loi", "voleur")):
        return AXES[1]
    if any(w in blob for w in ("grimoire", "pacte", "alchim", "démon", "sorcier", "occult", "vaudou")):
        return AXES[2]
    if any(w in blob for w in ("dragon", "loup", "corbeau", "serpent", "créature", "monstre", "bête")):
        return AXES[4]
    if any(w in blob for w in ("dieu", "déesse", "hadès", "zeus", "odin", "enfer", "mytholog", "titan")):
        return AXES[5]
    return AXES[3]


# Exceptions phonétiques (pièges homographes / nasales / liaisons)
TRAP_EXCEPTIONS = {
    "fils": ("s", "i"),
    "femme": ("am", "a"),
    "paon": ("@", "@"),
}

def phonetize(titre: str):
    key_mot = (titre or '').strip().lower()
    if key_mot in TRAP_EXCEPTIONS:
        cle, voy = TRAP_EXCEPTIONS[key_mot]
        return key_mot, cle, voy, 1
    key = strip_accents(titre.lower()).strip()
    first = re.split(r"[\s\-’']", key)[0]
    if first in EXCEPTIONS:
        return EXCEPTIONS[first]
    w = re.sub(r"e$", "", key)
    w = re.sub(r"(ien|yen|ain|ein|in|im)(?![aeiouy])", "5", w)
    w = re.sub(r"(un|um)(?![aeiouy])", "1", w)
    w = re.sub(r"(on|om)(?![aeiouy])", "3", w)
    w = re.sub(r"(an|am|en|em)(?![aeiouy])", "@", w)
    w = re.sub(r"ou", "u", w)
    w = re.sub(r"oi", "wa", w)
    w = re.sub(r"(au|eau)", "o", w)
    w = re.sub(r"(ai|ei|et|er|ez)", "E", w)
    w = re.sub(r"ch", "S", w)
    w = re.sub(r"c(?=[eiy])", "s", w)
    w = re.sub(r"qu?", "k", w)
    vowels = set("aeiouy29@513EOW")
    last_v = max((i for i, ch in enumerate(w) if ch in vowels), default=-1)
    if last_v == -1:
        return (w, w, "", w)
    voy_fin = w[last_v]
    coda = re.sub(r"[^bcdfghjklmnpqrstvwxzS]", "", w[last_v + 1:])
    return (w, voy_fin + coda, voy_fin, coda)

def main():
    sources = [
        "data/puits_references_3000.json",
        "data/pepites_nom_s.json",
        "data/puits_index.json",
    ]
    raw = []
    for src in sources:
        p = Path(src)
        if not p.exists():
            continue
        d = json.loads(p.read_text(encoding="utf-8"))
        if isinstance(d, list):
            for r in d:
                if isinstance(r, dict):
                    r = dict(r)
                    r.setdefault("source", src)
                    raw.append(r)

    kept, rejected, seen = [], [], set()
    for i, r in enumerate(raw):
        titre = clean_text(str(r.get("nom") or r.get("titre") or ""))
        if not titre:
            rejected.append({"index": i, "reason": "missing_nom"})
            continue
        accroche = str(r.get("accroche") or r.get("resume") or "")
        reason = next((tag for tag, pat in REJECT_PATTERNS if pat.search(titre) or pat.search(accroche)), None)
        if reason:
            rejected.append({"nom": titre, "reason": reason, "source": r.get("source")})
            continue
        slug = re.sub(r"\W+", "_", strip_accents(titre.lower())).strip("_")
        if not slug or slug in seen:
            continue
        seen.add(slug)

        phon, cle, voy_fin, coda = phonetize(titre)
        syl = max(1, len(re.findall(r"[aeiouy29@513EOW]+", phon)))
        rc = short_resume(accroche or titre)
        axe = infer_axe(r, accroche)

        kept.append({
            "id": slug,
            "titre": titre,
            "axe": axe,
            "cat": "",
            "type": r.get("type") or "personne",
            "resume_court": rc,
            "resume": clean_text(accroche or rc),
            "url": "",
            "phon": phon,
            "syl": syl,
            "cle": cle,
            "cle_riche": (phon[-2:] if len(phon) >= 2 else "") + cle,
            "voy_fin": voy_fin,
            "coda": coda,
            "rarete": 3 if r.get("tier") in ("S", "s", 3) else 1,
            "double_sens": False,
            "long": len(titre) > 28,
            "source": r.get("source") or "puits",
        })

    Path("data/rejets.json").write_text(json.dumps(rejected, ensure_ascii=False, indent=2), encoding="utf-8")
    Path("data/puits_index.json").write_text(json.dumps(kept, ensure_ascii=False), encoding="utf-8")
    print(f"BUILT: {len(kept)} kept, {len(rejected)} rejected")

if __name__ == "__main__":
    main()
