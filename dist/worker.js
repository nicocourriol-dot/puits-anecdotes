let INDEX = [];
let RIMES = {};
let SEARCH = {};
const SHARD_CACHE = new Map();

function normalize(s) {
  return (s || "").toLowerCase().normalize("NFD").replace(/\p{Diacritic}/gu, "").trim();
}

function guessRimeKey(query) {
  const q = normalize(query).split(/\s+/).pop() || "";
  if (!q) return "";
  const m = q.match(/[aeiouy]+[^aeiouy]*$/);
  return m ? m[0] : q.slice(-2);
}

async function loadShard(shardId, base) {
  if (SHARD_CACHE.has(shardId)) return SHARD_CACHE.get(shardId);
  const id = String(shardId).padStart(2, "0");
  const res = await fetch(`${base}/shards/shard_${id}.json`);
  const data = await res.json();
  const map = new Map(data.map((c) => [c.id, c]));
  SHARD_CACHE.set(shardId, map);
  return map;
}

self.onmessage = async (e) => {
  const { type, payload, base } = e.data;
  if (type === "init") {
    const [idxRes, rimesRes, searchRes] = await Promise.all([
      fetch(`${base}/index.json`),
      fetch(`${base}/rimes.json`),
      fetch(`${base}/search.json`),
    ]);
    INDEX = await idxRes.json();
    RIMES = await rimesRes.json();
    SEARCH = await searchRes.json();
    self.postMessage({ type: "ready", total: INDEX.length });
    return;
  }

  if (type === "query") {
    const { q = "", mode = "fiches", axe = "", typeFilter = "", maxSyll = 0, sort = "punch" } = payload;
    const nq = normalize(q);
    const rimeKey = guessRimeKey(nq);

    let candidates = INDEX;
    if (mode === "rimes" && rimeKey) {
      const matchingKeys = Object.keys(RIMES).filter((k) => k.includes(rimeKey) || rimeKey.includes(k));
      const ids = new Set(matchingKeys.flatMap((k) => RIMES[k] || []));
      candidates = INDEX.filter((row) => ids.has(row[0]));
    }

    const filtered = [];
    for (const row of candidates) {
      const [id, titre, rowAxe, cleRime, syll, punch, shardId] = row;
      if (axe && rowAxe !== axe) continue;
      if (maxSyll && syll > maxSyll) continue;
      if (nq && mode !== "rimes") {
        const hay = SEARCH[id] || normalize(titre);
        if (!hay.includes(nq)) continue;
      }
      filtered.push({ id, titre, axe: rowAxe, cleRime, syll, punch, shardId });
    }

    if (sort === "rare") {
      filtered.sort((a, b) => (RIMES[a.cleRime]?.length || 999) - (RIMES[b.cleRime]?.length || 999) || b.punch - a.punch);
    } else if (sort === "alpha") {
      filtered.sort((a, b) => a.titre.localeCompare(b.titre, "fr"));
    } else {
      filtered.sort((a, b) => b.punch - a.punch);
    }

    const top = filtered.slice(0, 60);
    const neededShards = [...new Set(top.map((x) => x.shardId))];
    await Promise.all(neededShards.map((s) => loadShard(s, base)));

    const items = top.map((x) => {
      const card = SHARD_CACHE.get(x.shardId)?.get(x.id);
      if (typeFilter && card?.type !== typeFilter) return null;
      return card || { id: x.id, titre: x.titre, axe: x.axe, cle_rime: x.cleRime, syllabes: x.syll, score_punch: x.punch, resume: "" };
    }).filter(Boolean);

    self.postMessage({ type: "results", items, totalMatches: filtered.length, rimeKey });
  }
};
