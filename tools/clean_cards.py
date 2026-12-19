import hashlib
import json
import re
import unicodedata
from pathlib import Path
from phonetics import phonetize

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "build" / "cards.json"

SOURCES = [
    ("reel", ROOT / "docs" / "reel.json"),
    ("mythes", ROOT / "docs" / "mythes.json"),
    ("fiction", ROOT / "docs" / "fiction.json"),
    ("refs", ROOT / "data" / "puits_references_3000.json"),
]

REJECT_PREFIXES = ("liste de ", "liste des ", "chronologie ", "communes ")

def norm_key(s: str) -> str:
    s = unicodedata.normalize("NFD", (s or "").lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", s).strip()

def clean_cat(cat: str) -> str:
    c = (cat or "").replace("Catégorie:", "").replace("_", " ").strip()
    return c

def smart_cut(text: str, limit: int = 175) -> str:
    t = re.sub(r"\\[a-zA-Z0-9_.\-̃ɔɛœʁʃʒɲŋ ]+\\|\s+", " ", (text or "")).strip()
    if len(t) <= limit:
        return t
    sub = t[:limit]
    for sep in (". ", "! ", "? "):
        idx = sub.rfind(sep)
        if idx >= 90:
            return sub[: idx + 1].strip()
    idx = sub.rfind(" ")
    return (sub[:idx] if idx > 0 else sub).rstrip(",;:") + "…"

def infer_type(item: dict, silo: str) -> str:
    raw = str(item.get("type") or "").lower()
    for t in ("personne", "œuvre", "affaire", "objet", "lieu", "créature", "notion"):
        if t in raw:
            return t
    if silo == "mythes":
        return "créature"
    if silo == "fiction":
        return "œuvre"
    return "personne"

def punch_score(titre: str, phon: dict, resume: str) -> int:
    score = 40
    words = len(titre.split())
    score += 18 if words == 1 else (10 if words == 2 else 0)
    if len(phon["cle_rime"]) >= 2:
        score += 12
    if re.search(r"\b(mort|sang|crime|poison|trahison|guerre|ombre|roi|diable|couteau)\b", resume.lower()):
        score += 15
    if phon["mute_e"]:
        score += 5
    return min(100, max(0, score))

def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    seen = set()
    cards = []

    for silo, path in SOURCES:
        if not path.exists():
            continue
        items = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(items, list):
            continue
        for item in items:
            titre = re.sub(r"\s+", " ", str(item.get("nom") or "").replace("\u00a0", " ")).strip()
            if not titre or len(titre) < 2:
                continue
            if not re.search(r"[A-Za-zÀ-ÖØ-öø-ÿ]", titre):
                continue
            k = norm_key(titre)
            if not k or k in seen or any(k.startswith(p) for p in REJECT_PREFIXES):
                continue
            full_text = re.sub(r"\s+", " ", str(item.get("accroche") or "")).strip()
            if len(full_text) < 25:
                continue
            seen.add(k)

            cats = [clean_cat(c) for c in (item.get("categories") or []) if clean_cat(c)]
            if not cats and item.get("type"):
                cats = [clean_cat(str(item["type"]))]

            phon = phonetize(titre)
            card_id = hashlib.sha1(f"{silo}:{k}".encode("utf-8")).hexdigest()[:10]
            axe = "mythes" if silo == "mythes" else ("fiction" if silo == "fiction" else "histoire")

            cards.append({
                "id": card_id,
                "titre": titre,
                "axe": axe,
                "silo": silo,
                "type": infer_type(item, silo),
                "source": str(item.get("source") or silo),
                "categories": cats[:4],
                "resume": smart_cut(full_text, 175),
                "texte_complet": full_text,
                "url_wikipedia": item.get("url") or "",
                "score_punch": punch_score(titre, phon, full_text),
                **phon,
            })

    cards.sort(key=lambda c: (-c["score_punch"], c["titre"].lower()))
    OUT.write_text(json.dumps(cards, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"OK : {len(cards)} fiches propres -> {OUT}")

if __name__ == "__main__":
    main()
