import json
import re
import time
import unicodedata
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path.cwd()
CFG = json.loads((ROOT / "data/collecte_auto/config_rap.json").read_text(encoding="utf-8"))
OUT_DIR = ROOT / "data/collecte_auto"
OUT_KEEP = OUT_DIR / "pepites_rap.jsonl"
OUT_REJ = OUT_DIR / "rejets_rap.jsonl"
STATE_FP = OUT_DIR / "state.json"

API = "https://fr.wikipedia.org/w/api.php"
UA = "PuitsAnecdotesBot/2.0 (https://github.com/nicocourriol-dot/puits-anecdotes; Termux)"

BAD_TITLE = re.compile(
    r"^(\(\d+\)\s|liste\b|catégorie:|portail:|chronologie\b|bibliographie\b|wikipédia:|modèle:|projet:)"
    r"|\b(film|série|téléfilm|épisode|album|chanson|jeu|bd|manga|anime|comics|"
    r"opéra|ballet|tableau|peinture|sculpture|statue|cratère|galaxie|astéroïde|"
    r"comète|cocktail|navire|bateau|aéroport|commune|canton|département|cathédrale|"
    r"abbaye|chapelle|grotte|musée|université|prix|trophée|festival)\b",
    re.I,
)
BAD_SUBCAT = re.compile(
    r"(art et la culture|culture populaire|fiction|film|série|jeu vidéo|bande dessinée|"
    r"œuvre|littérature|roman|musique|peinture|sculpture|statue|monument|liste|par pays|par ville)",
    re.I,
)
PAREN_RE = re.compile(r"\(([^)]+)\)")

def canon(s: str) -> str:
    s = re.sub(r"\s*\([^)]*\)", "", str(s or ""))
    s = unicodedata.normalize("NFD", s.lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", s).strip()

def valid_title(title: str) -> tuple[bool, str]:
    t = title.strip()
    if not t or len(t) > CFG.get("max_len", 34) or len(t.split()) > CFG.get("max_words", 4):
        return False, "taille"
    if re.fullmatch(r"[A-Z0-9\-]{1,6}", t):
        return False, "sigle"
    if BAD_TITLE.search(t):
        return False, "bruit_titre"
    for m in PAREN_RE.finditer(t):
        tag = m.group(1).lower()
        if not any(ok in tag for ok in CFG.get("paren_ok", [])):
            return False, f"paren:{tag}"
    return True, "ok"

def fetch_members(cat: str, cmcontinue: str | None = None):
    params = {
        "action": "query",
        "list": "categorymembers",
        "cmtitle": cat,
        "cmlimit": str(CFG.get("batch_size", 50)),
        "cmnamespace": "0|14",
        "format": "json",
    }
    if cmcontinue:
        params["cmcontinue"] = cmcontinue
    url = API + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.loads(r.read().decode("utf-8"))

def load_existing_keys() -> set[str]:
    keys = set()
    for fp in (
        ROOT / "data/quarantaine_mots/refs_noyau_dur.json",
        ROOT / "data/quarantaine_mots/noyau_etendu_test.json",
    ):
        if fp.exists():
            for row in json.loads(fp.read_text(encoding="utf-8")):
                k = canon(row.get("nom", ""))
                if k:
                    keys.add(k)
    if OUT_KEEP.exists():
        for line in OUT_KEEP.read_text(encoding="utf-8").splitlines():
            if line.strip():
                k = canon(json.loads(line).get("nom", ""))
                if k:
                    keys.add(k)
    return keys

def main():
    seen = load_existing_keys()
    state = json.loads(STATE_FP.read_text(encoding="utf-8")) if STATE_FP.exists() else {}

    queue = state.get("queue") or [
        {"cat": item["cat"], "pack": item["pack"], "depth": 0}
        for item in CFG["categories"]
    ]
    visited_cats = set(state.get("visited_cats") or [])
    cont = state.get("cmcontinue")

    with OUT_KEEP.open("a", encoding="utf-8") as f_ok, OUT_REJ.open("a", encoding="utf-8") as f_ko:
        while queue:
            cur = queue[0]
            cat, pack, depth = cur["cat"], cur["pack"], cur["depth"]
            try:
                data = fetch_members(cat, cont)
            except Exception as e:
                wait = 30 if "429" in str(e) else 10
                print(f"[pause {wait}s] {cat}: {e}", flush=True)
                time.sleep(wait)
                continue

            members = data.get("query", {}).get("categorymembers", [])
            kept = sub_added = 0
            for m in members:
                ns = m.get("ns")
                title = m.get("title", "")
                if ns == 14:
                    if depth == 0 and title not in visited_cats and not BAD_SUBCAT.search(title):
                        visited_cats.add(title)
                        queue.append({"cat": title, "pack": pack, "depth": 1})
                        sub_added += 1
                    continue

                ok, reason = valid_title(title)
                k = canon(title)
                if not ok:
                    f_ko.write(json.dumps({"cat": cat, "nom": title, "reason": reason}, ensure_ascii=False) + "\n")
                    continue
                if not k or k in seen:
                    continue
                seen.add(k)
                f_ok.write(json.dumps({"nom": title, "categories": [cat], "packs": [pack]}, ensure_ascii=False) + "\n")
                kept += 1

            f_ok.flush()
            f_ko.flush()
            prev_cont = cont
            cont = data.get("continue", {}).get("cmcontinue")
            if cont == prev_cont:
                cont = None
            if not cont:
                visited_cats.add(cat)
                queue.pop(0)

            STATE_FP.write_text(
                json.dumps({"queue": queue, "visited_cats": list(visited_cats), "cmcontinue": cont}, ensure_ascii=False),
                encoding="utf-8",
            )
            print(f"[reste={len(queue)}] {cat} ({pack}) -> +{kept} mots, +{sub_added} sous-cats (vus={len(seen)})", flush=True)
            time.sleep(2.5)

    print("Collecte terminée.", flush=True)

if __name__ == "__main__":
    main()
