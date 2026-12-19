import datetime
import hashlib
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / "data" / "build"
CARDS_PATH = BUILD / "cards.json"
SHARDS_DIR = BUILD / "shards"
SHARD_SIZE = 250

def main() -> None:
    cards = json.loads(CARDS_PATH.read_text(encoding="utf-8"))
    SHARDS_DIR.mkdir(parents=True, exist_ok=True)

    index_light = []
    rimes = defaultdict(list)
    assonances = defaultdict(list)
    alliterations = defaultdict(list)
    search_index = {}

    for idx, c in enumerate(cards):
        cid = c["id"]
        shard_id = idx // SHARD_SIZE
        index_light.append([
            cid,
            c["titre"],
            c["axe"],
            c["cle_rime"],
            c["syllabes"],
            c["score_punch"],
            shard_id,
        ])
        rimes[c["cle_rime"]].append(cid)
        vowels = "".join(ch for ch in c["phon"] if ch in "aeiouyɑɛɔøə̃")
        assonances[vowels[-2:] or vowels[-1:] or "_"].append(cid)
        if c["attaque"]:
            alliterations[c["attaque"]].append(cid)
        search_index[cid] = f"{c['titre']} {' '.join(c['categories'])}".lower()

    for shard_id in range(0, len(cards), SHARD_SIZE):
        chunk = cards[shard_id : shard_id + SHARD_SIZE]
        out = SHARDS_DIR / f"shard_{shard_id // SHARD_SIZE:02d}.json"
        out.write_text(json.dumps(chunk, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    rimes_sorted = dict(sorted(rimes.items(), key=lambda kv: (len(kv[1]), kv[0])))

    (BUILD / "index.json").write_text(json.dumps(index_light, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (BUILD / "rimes.json").write_text(json.dumps(rimes_sorted, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (BUILD / "assonance.json").write_text(json.dumps(assonances, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (BUILD / "alliteration.json").write_text(json.dumps(alliterations, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (BUILD / "search.json").write_text(json.dumps(search_index, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    digest = hashlib.sha256(CARDS_PATH.read_bytes()).hexdigest()[:12]
    meta = {
        "version": digest,
        "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "total_cards": len(cards),
        "shards": (len(cards) + SHARD_SIZE - 1) // SHARD_SIZE,
        "rhyme_keys": len(rimes_sorted),
    }
    (BUILD / "build.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"OK : {meta['total_cards']} fiches, {meta['shards']} shards, {meta['rhyme_keys']} clés de rime (v={digest})")

if __name__ == "__main__":
    main()
