

/* v30-lang-map */
let __LANG_MAP = null;
async function __ensureLangMap(base) {
  if (__LANG_MAP) return __LANG_MAP;
  try {
    const url = base ? `${base}/lang_map.json` : "./data/build/lang_map.json";
    const r = await fetch(url);
    if (r.ok) __LANG_MAP = await r.json();
  } catch (_) {}
  if (!__LANG_MAP) __LANG_MAP = {};
  return __LANG_MAP;
}

/* v28-ol-source-bonus */
let __OL_SET = null;
async function __ensureOlSet(base) {
  if (__OL_SET) return __OL_SET;
  try {
    const url = base ? `${base}/ol_ids.json` : "./data/build/ol_ids.json";
    const r = await fetch(url);
    if (r.ok) __OL_SET = new Set(await r.json());
  } catch (_) {}
  if (!__OL_SET) __OL_SET = new Set();
  return __OL_SET;
}
function __sourceRimeBonus(row, mode) {
  if (mode !== "rimes" && mode !== "assonance" && mode !== "fiches") return 0;
  const id = Array.isArray(row) ? row[0] : (row && row.id);
  const w = mode === "fiches" ? 0.4 : 1;
  const lang = (__LANG_MAP && __LANG_MAP[id]) || "fr";
  let delta = 0;
  if (__OL_SET && __OL_SET.has(id)) delta -= 15;
  else delta += 20;
  if (lang === "other") delta -= 30;
  else if (lang === "en") delta -= 10;
  return delta * w;
}


/* v25-asso-alli-audit */
function __assoKey(q, rimeKey) {
  const raw = (rimeKey || q || "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").trim();
  if (!raw) return "";
  const m = raw.match(/[51329@aeoiuyEOWø]/g);
  return m ? m[m.length - 1] : raw.slice(-1);
}
function __alliKey(q) {
  const s = (q || "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
  const m = s.match(/[a-z]/);
  return m ? m[0] : "";
}

/* v22-worker-phon */
function __phonKey(q) {
  let s = (q || "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").trim();
  s = s.split(/\s+/).pop() || "";
  if (s === "chien" || s === "chiens") return "5";
  s = s.replace(/e$/, "");
  s = s.replace(/(ien|yen|ain|ein|in|im)(?![aeiouy])/g, "5");
  s = s.replace(/(un|um)(?![aeiouy])/g, "1");
  s = s.replace(/(on|om)(?![aeiouy])/g, "3");
  s = s.replace(/(an|am|en|em)(?![aeiouy])/g, "@");
  s = s.replace(/ou/g, "u").replace(/oi/g, "wa").replace(/(au|eau)/g, "o").replace(/(ai|ei|et|er|ez)/g, "E");
  const m = s.match(/[aeiouy29@513EOW][^aeiouy29@513EOW]*$/);
  return m ? m[0] : s.slice(-2);
}


function __phonKey(q) {
  let s = (q || "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").trim();
  s = s.replace(/e$/, "");
  s = s.replace(/(ien|yen|ain|ein|in|im)(?![aeiouy])/g, "5");
  s = s.replace(/(un|um)(?![aeiouy])/g, "1");
  s = s.replace(/(on|om)(?![aeiouy])/g, "3");
  s = s.replace(/(an|am|en|em)(?![aeiouy])/g, "@");
  s = s.replace(/ou/g, "u").replace(/oi/g, "wa").replace(/(au|eau)/g, "o").replace(/(ai|ei|et|er|ez)/g, "E");
  const m = s.match(/[aeiouy29@513EOW][^aeiouy29@513EOW]*$/);
  return m ? m[0] : s.slice(-2);
}
let ASSOS = {};
let ALLIS = {};
let INDEX = [];
let RIMES = {};
let SEARCH = {};
const SHARD_CACHE = new Map();

function normalize(s) {
  return (s || "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").trim();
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


function __lastWordNorm(s = "") {
  const clean = String(s).normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, " ").trim();
  const parts = clean.split(/\s+/).filter(Boolean);
  return parts.length ? parts[parts.length - 1] : "";
}
function __suffixMatchLen(word, target, maxLen) {
  if (!word || !target) return 0;
  const lim = Math.min(maxLen || 3, word.length, target.length);
  let k = 0;
  for (let i = 1; i <= lim; i++) {
    if (word.slice(-i) === target.slice(-i)) k = i;
    else break;
  }
  return k;
}


const __AXE_KEYS = new Set(["trahisons","milieu","occulte","empires","creatures","enfers"]);
function __mapAxeNoir(axe = "") {
  if (__AXE_KEYS.has(axe)) return axe;
  const k = String(axe).toLowerCase();
  if (k.includes("trah") || k.includes("proces") || k.includes("hist")) return "trahisons";
  if (k.includes("milieu") || k.includes("crime") || k.includes("loi")) return "milieu";
  if (k.includes("occult") || k.includes("pact") || k.includes("mag")) return "occulte";
  if (k.includes("empir") || k.includes("guerr") || k.includes("bat")) return "empires";
  if (k.includes("creat") || k.includes("best") || k.includes("anim")) return "creatures";
  return "enfers";
}

self.onmessage = async (e) => {
  const { type, payload, base } = e.data;
  await Promise.all([__ensureOlSet(base), __ensureLangMap(base)]);
  if (type === "init") {
    try {
    const [idxRes, rimesRes, assoRes, alliRes, searchRes] = await Promise.all([
      fetch(`${base}/index.json`),
      fetch(`${base}/rimes.json`),
      fetch(`${base}/assonance.json`),
      fetch(`${base}/alliteration.json`),
      fetch(`${base}/search.json`),
    ]);
    INDEX = await idxRes.json();
    RIMES = await rimesRes.json();
    ASSOS = await assoRes.json();
    ALLIS = await alliRes.json();
    SEARCH = await searchRes.json();
    self.postMessage({ type: "ready", total: INDEX.length });
    return;
    } catch (err) {
      self.postMessage({ type: "worker_error", message: String((err && err.message) || err) });
    }
  }

  if (type === "query") {
    const { q = "", mode = "fiches", axe = "", axeNoir = "", typeFilter = "", maxSyll = 0, rhymeLen = 3, sort = "punch" } = payload;
    const nq = normalize(q);
    const rimeKey = __phonKey(nq) || guessRimeKey(nq);

    let candidates = INDEX;
    let skipTextFilter = false;
    if (mode === "rimes" && nq) {
        const targetWord = typeof __lastWordNorm === "function" ? __lastWordNorm(nq) : nq;
        const maxN = Math.max(1, Math.min(5, Number(rhymeLen) || 3));
        const scored = [];
        for (const row of INDEX) {
          const [id, titre, rowAxe, cleRime, syll, punch, shardId] = row;
          if (axe && rowAxe !== axe) continue;
          if (axeNoir && __mapAxeNoir(rowAxe) !== axeNoir) continue;
          if (maxSyll && syll > maxSyll) continue;
          const mLen = typeof __suffixMatchLen === "function"
            ? __suffixMatchLen(__lastWordNorm(titre), targetWord, maxN)
            : 0;
          if (mLen >= 2) scored.push({ row, mLen });
        }
        scored.sort((a, b) => {
          const idA = a.row[0], idB = b.row[0];
          const langA = (__LANG_MAP && __LANG_MAP[idA]) || "fr";
          const langB = (__LANG_MAP && __LANG_MAP[idB]) || "fr";
          const enA = (langA === "en" || langA === "other" || (__OL_SET && __OL_SET.has(idA))) ? 1 : 0;
          const enB = (langB === "en" || langB === "other" || (__OL_SET && __OL_SET.has(idB))) ? 1 : 0;
          return (enA - enB) || (b.mLen - a.mLen) || (__sourceRimeBonus(b.row, mode) - __sourceRimeBonus(a.row, mode)) || (b.row[5] - a.row[5]);
        });
        candidates = scored.map((x) => x.row);
        skipTextFilter = true;
      } else if (mode === "assonance" && (nq || rimeKey)) {
        const ak = __assoKey(nq, rimeKey);
        const exact = Array.isArray(ASSOS[ak]) ? ASSOS[ak] : [];
        const keys = exact.length ? [ak] : Object.keys(ASSOS).filter((k) => ak && k.includes(ak));
        const ids = new Set(exact.length ? exact : keys.flatMap((k) => ASSOS[k] || []));
        candidates = INDEX.filter((row) => ids.has(Array.isArray(row) ? row[0] : row.id));
        skipTextFilter = true;
      } else if (mode === "alliteration" && nq) {
        const atk = __alliKey(nq);
        const exact = atk && Array.isArray(ALLIS[atk]) ? ALLIS[atk] : [];
        const keys = exact.length ? [atk] : Object.keys(ALLIS).filter((k) => atk && (k === atk || k.startsWith(atk)));
        const ids = new Set(exact.length ? exact : keys.flatMap((k) => ALLIS[k] || []));
        candidates = INDEX.filter((row) => ids.has(Array.isArray(row) ? row[0] : row.id));
        skipTextFilter = true;
      }

    const filtered = [];
    for (const row of candidates) {
      const [id, titre, rowAxe, cleRime, syll, punch, shardId] = row;
      if (axe && rowAxe !== axe) continue;
      if (axeNoir && __mapAxeNoir(rowAxe) !== axeNoir) continue;
      if (maxSyll && syll > maxSyll) continue;
      if (nq && !skipTextFilter) {
        const hay = SEARCH[id] || normalize(titre);
        if (!hay.includes(nq)) continue;
      }
      const __rhymeScore = (mode === "rimes" && nq)
        ? (typeof __suffixMatchLen === "function"
            ? __suffixMatchLen(typeof __lastWordNorm === "function" ? __lastWordNorm(titre) : normalize(titre), typeof __lastWordNorm === "function" ? __lastWordNorm(nq) : nq, Math.max(1, Math.min(5, Number(rhymeLen) || 3)))
            : 0)
        : 0;
      const __lang = (__LANG_MAP && __LANG_MAP[id]) || "fr";
      const __rhymeEn = (__lang === "en" || __lang === "other" || (__OL_SET && __OL_SET.has(id))) ? 1 : 0;
      if (mode === "rimes" && nq && __rhymeScore < 2) continue;
      filtered.push({ id, titre, axe: rowAxe, cleRime, syll, punch, shardId, __rhymeScore, __rhymeEn });
    }

    if (mode === "rimes" && nq) {
      filtered.sort((a, b) =>
        (a.__rhymeEn - b.__rhymeEn) ||
        (b.__rhymeScore - a.__rhymeScore) ||
        (__sourceRimeBonus(b, mode) - __sourceRimeBonus(a, mode)) ||
        (b.punch - a.punch)
      );
    } else if (sort === "rare") {
      filtered.sort((a, b) => (__sourceRimeBonus(b, mode) - __sourceRimeBonus(a, mode)) || ((RIMES[a.cleRime]?.length || 999) - (RIMES[b.cleRime]?.length || 999)) || (b.punch - a.punch));
    } else if (sort === "alpha") {
      filtered.sort((a, b) => a.titre.localeCompare(b.titre, "fr"));
    } else {
      filtered.sort((a, b) => (b.punch + __sourceRimeBonus(b, mode)) - (a.punch + __sourceRimeBonus(a, mode)));
    }

    const top = filtered.slice(0, 60);
    const neededShards = [...new Set(top.map((x) => x.shardId))];
    await Promise.all(neededShards.map((s) => loadShard(s, base)));

    const items = top.map((x) => {
      const card = SHARD_CACHE.get(x.shardId)?.get(x.id);
      if (typeFilter && card?.type !== typeFilter) return null;
      const baseCard = card || { id: x.id, titre: x.titre, axe: x.axe, cle_rime: x.cleRime, syllabes: x.syll, score_punch: x.punch, resume: "" };
      if (mode === "rimes" && nq && x.__rhymeScore >= 2 && typeof __lastWordNorm === "function") {
        const w = __lastWordNorm(x.titre);
        return { ...baseCard, cle_rime: w.slice(-x.__rhymeScore) };
      }
      return baseCard;
    }).filter(Boolean);

    const __debugMeta = { langCount: Object.keys(__LANG_MAP || {}).length, olCount: __OL_SET ? __OL_SET.size : -1, mode, sort, base: base || "" }; self.postMessage({ type: "results", target: e.data.target || "search", items, totalMatches: filtered.length, rimeKey, debugMeta: __debugMeta });
  }
};
