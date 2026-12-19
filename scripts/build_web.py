from pathlib import Path
import json, os

IDX = "data/puits_index.json"
OUT_DIR = "dist"
OUT_HTML = os.path.join(OUT_DIR, "index.html")
OUT_MANIFEST = os.path.join(OUT_DIR, "manifest.webmanifest")
OUT_SW = os.path.join(OUT_DIR, "sw.js")

os.makedirs(OUT_DIR, exist_ok=True)

with open(IDX, encoding="utf-8") as f:
    data = json.load(f)

payload = [
    {
        "nom": (x.get("nom") or "").strip(),
        "accroche": (x.get("accroche") or "").strip(),
        "type": (x.get("type") or "").strip(),
        "source": (x.get("source") or "").strip(),
    }
    for x in data
]


lex_path = Path("data/lexique_punchlines.json")
if lex_path.exists():
    import json
    lex_items = json.loads(lex_path.read_text(encoding="utf-8"))
    if isinstance(payload, list):
        payload.extend(lex_items)
    elif isinstance(payload, dict) and "items" in payload:
        payload["items"].extend(lex_items)


_stop = {"assassinat", "meurtre", "vol", "mort", "chapitre", "annexe", "glossaire"}
if isinstance(payload, list):
    payload = [x for x in payload if not (isinstance(x, dict) and str(x.get("nom", "")).strip().lower() in _stop)]
elif isinstance(payload, dict) and isinstance(payload.get("items"), list):
    payload["items"] = [x for x in payload["items"] if not (isinstance(x, dict) and str(x.get("nom", "")).strip().lower() in _stop)]

json_str = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")

manifest = {
    "name": "Puits d'Anecdotes",
    "short_name": "Anecdotes",
    "start_url": "./",
    "scope": "./",
    "display": "standalone",
    "background_color": "#0d0d0f",
    "theme_color": "#0d0d0f",
    "icons": [
        {
            "src": "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 192 192'%3E%3Crect width='192' height='192' rx='36' fill='%230d0d0f'/%3E%3Ctext x='96' y='124' font-size='96' text-anchor='middle' fill='%23a78bfa' font-family='sans-serif'%3EP%3C/text%3E%3C/svg%3E",
            "sizes": "192x192",
            "type": "image/svg+xml",
            "purpose": "any"
        }
    ]
}

sw_js = """const CACHE = "puits-anecdotes-v16";
const ASSETS = ["./", "./index.html", "./manifest.webmanifest"];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(ASSETS)));
  self.skipWaiting();
});

self.addEventListener("activate", (e) => {
  e.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k)))
    )
  );
  self.clients.claim();
});

self.addEventListener("fetch", (e) => {
  if (e.request.method !== "GET") return;
  e.respondWith(
    caches.match(e.request).then((cached) =>
      cached ||
      fetch(e.request)
        .then((res) => {
          const copy = res.clone();
          caches.open(CACHE).then((c) => c.put(e.request, copy));
          return res;
        })
        .catch(() => cached)
    )
  );
});
"""

html = r"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="apple-mobile-web-app-title" content="Anecdotes">
<meta name="theme-color" content="#0d0d0f">
<link rel="manifest" href="./manifest.webmanifest">
<title>Puits d'Anecdotes</title>
<style>
  :root {
    --bg: #0d0d0f;
    --card: #16161a;
    --border: #26262e;
    --text: #e8e8ed;
    --muted: #9494a3;
    --accent: #a78bfa;
    --reel: #34d399;
    --fiction: #f59e0b;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    background: var(--bg);
    color: var(--text);
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    line-height: 1.5;
    padding: 16px;
    max-width: 780px;
    margin: 0 auto;
  }
  header {
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    margin-bottom: 14px;
  }
  h1 { font-size: 1.25rem; letter-spacing: -0.02em; }
  #count { font-size: 0.85rem; color: var(--muted); }
  .controls {
    display: flex;
    flex-direction: column;
    gap: 10px;
    margin-bottom: 18px;
    position: sticky;
    top: 0;
    background: var(--bg);
    padding: 8px 0 12px;
    z-index: 10;
    border-bottom: 1px solid var(--border);
  }
  input[type="search"] {
    width: 100%;
    padding: 12px 14px;
    border-radius: 10px;
    border: 1px solid var(--border);
    background: var(--card);
    color: var(--text);
    font-size: 1rem;
    outline: none;
  }
  input[type="search"]:focus { border-color: var(--accent); }
  .row { display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }
  button, select {
    background: var(--card);
    color: var(--text);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 8px 12px;
    font-size: 0.9rem;
    cursor: pointer;
  }
  button.active {
    background: var(--accent);
    color: #0d0d0f;
    border-color: var(--accent);
    font-weight: 600;
  }
  select { flex: 1; min-width: 150px; }
  .btn-random {
    margin-left: auto;
    border-color: var(--accent);
    color: var(--accent);
    font-weight: 600;
  }
  #results { display: flex; flex-direction: column; gap: 12px; }
  .card {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 14px 16px;
  }
  .card-head {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
    margin-bottom: 6px;
  }
  .title { font-weight: 700; font-size: 1.05rem; }
  .badge {
    font-size: 0.7rem;
    font-weight: 700;
    padding: 2px 7px;
    border-radius: 99px;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    flex-shrink: 0;
  }
  .badge.REEL { background: rgba(52,211,153,.15); color: var(--reel); }
  .badge.FICTION { background: rgba(245,158,11,.15); color: var(--fiction); }
  .source { font-size: 0.78rem; color: var(--muted); margin-bottom: 8px; }
  .accroche { font-size: 0.95rem; color: #d4d4dc; }
  .empty { text-align: center; color: var(--muted); padding: 40px 0; }
  mark { background: rgba(167,139,250,.35); color: #fff; border-radius: 3px; padding: 0 2px; }
  #more { width: 100%; margin-top: 16px; padding: 12px; display: none; }
.lex-btn{padding:6px 10px;border-radius:8px;border:1px solid #333;background:#16161d;color:#ddd;cursor:pointer}.lex-btn.active{background:#6d5dfc;border-color:#6d5dfc;color:#fff}
</style>
</head>
<body>
  <header>
    <h1>Puits d'Anecdotes</h1>
    <span id="count"></span>
  </header>

  <div class="controls">
    <input type="search" id="q" placeholder="Rechercher un mot, un nom, un thème…" autocomplete="off">
    <select id="searchMode" style="margin-top:8px;padding:8px 10px;border-radius:10px;border:1px solid #333;background:#16161d;color:#fff;width:100%"><option value="mot">Mode : Mot entier (nom + accroche)</option><option value="rime">Mode : Rime (sur le nom)</option><option value="assonance">Mode : Assonance (voyelle + finale)</option><option value="alliteration">Mode : Allitération (attaque)</option><option value="dico_rime">Mode : Dico Rimes (silo séparé)</option></select>
    <div class="row lex-row" style="margin-bottom:8px"><button class="lex-btn active" data-lex="">Tout</button><button class="lex-btn" data-lex="nom">Noms</button><button class="lex-btn" data-lex="mot">Mots</button></div>
    <div class="row">
      <button class="type-btn active" data-type="">Tous</button>
      <button class="type-btn" data-type="REEL">Réel</button>
      <button class="type-btn" data-type="FICTION">Fiction</button>
      <button class="type-btn" data-type="MYTHES">Mythes</button>
      <button class="type-btn" data-type="RIME">Rimes</button>
      <select id="src"><option value="">Toutes les sources</option></select>
      <button class="btn-random" id="rand">Hasard</button>
    </div>
  </div>

  <div id="results"></div>
  <button id="more">Afficher plus</button>

<script>
const DATA = __JSON_PAYLOAD__;
const qEl = document.getElementById("q");
const srcEl = document.getElementById("src");
const resEl = document.getElementById("results");
const countEl = document.getElementById("count");
const moreEl = document.getElementById("more");
const randEl = document.getElementById("rand");

let currentType = "";
let filtered = [];
let shown = 0;
const STEP = 30;

const sources = [...new Set(DATA.map(x => x.source).filter(Boolean))].sort((a, b) => a.localeCompare(b, "fr"));
sources.forEach(s => {
  const opt = document.createElement("option");
  opt.value = s;
  opt.textContent = s.replace(/^Catégorie:/, "");
  srcEl.appendChild(opt);
});

function esc(s) {
  return s.replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

function highlight(text, q) {
  const safe = esc(text);
  const k = (q || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").trim();
  if (!k) return safe;
  const escK = k.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const re = new RegExp("(^|[^a-z0-9])(" + escK + ")(?=$|[^a-z0-9])", "gi");
  const normSafe = safe.normalize("NFD").replace(/[\u0300-\u036f]/g, "");
  let out = "", lastIdx = 0, m;
  re.lastIndex = 0;
  while ((m = re.exec(normSafe)) !== null) {
    const start = m.index + m[1].length;
    const end = start + m[2].length;
    out += safe.slice(lastIdx, start) + "<mark>" + safe.slice(start, end) + "</mark>";
    lastIdx = end;
  }
  return out + safe.slice(lastIdx);
}


const modeEl = document.getElementById("searchMode");
if (modeEl) modeEl.addEventListener("change", applyFilters);

function renderBatch(reset = false) {
  if (reset) { resEl.innerHTML = ""; shown = 0; }
  const q = qEl.value.trim();
  const slice = filtered.slice(shown, shown + STEP);
  if (!slice.length && reset) {
    resEl.innerHTML = '<div class="empty">Aucun résultat.</div>';
  }
  slice.forEach(x => {
    const div = document.createElement("div");
    div.className = "card";
    div.innerHTML = `
      <div class="card-head">
        <span class="title">${highlight(cleanTitle(x.nom), q)}</span>
        <span class="badge ${esc(x.type)}">${esc(x.type)}</span>
      </div>
      <div class="source">${esc(x.source.replace(/^Catégorie:/, ""))}</div>
      <div class="accroche">${highlight(x.accroche, q)}</div>
    `;
    resEl.appendChild(div);
  });
  shown += slice.length;
  moreEl.style.display = shown < filtered.length ? "block" : "none";
}

function rimeKey(t) {
  const clean = cleanTitle(t)
    .replace(/\([^)]*\)|\[[^\]]*\]/g, " ")
    .normalize("NFD").replace(/[\u0300-\u036f]/g, "")
    .toLowerCase().replace(/[^a-z0-9\s-]/g, " ").trim();
  const last = (clean.split(/[\s-]+/).filter(Boolean).pop() || "");
  const match = last.match(/([aeiouy]+[^aeiouy]*)$/);
  return match ? match[1] : last;
}

function phonScore(nom, qRaw, mode) {
  const norm = (t) => (t || "")
    .replace(/\([^)]*\)|\[[^\]]*\]/g, " ")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .replace(/[^a-z0-9\s-]/g, " ")
    .trim();
  const lastNom = (norm(nom).split(/[\s-]+/).filter(Boolean).pop() || "");
  const lastQ = (norm(qRaw).split(/[\s-]+/).filter(Boolean).pop() || "");
  if (!lastNom || !lastQ) return 0;
  let score = 0;
  const maxLen = Math.min(lastNom.length, lastQ.length, 8);
  for (let i = 1; i <= maxLen; i++) {
    if (lastNom[lastNom.length - i] === lastQ[lastQ.length - i]) score += i * 25;
    else break;
  }
  const keyFn = mode === "assonance" ? assonanceKey : rimeKey;
  if (keyFn(nom) === keyFn(qRaw)) score += 40;
  if (lastNom === lastQ) score += 200;
  return score;
}

function assonanceKey(t) {
  const clean = (t || "").replace(/\([^)]*\)|\[[^\]]*\]/g, " ")
    .normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase()
    .replace(/[^a-z0-9\s-]/g, " ").trim();
  const last = (clean.split(/[\s-]+/).filter(Boolean).pop() || "");
  const m = last.match(/([aeiouy]+[^aeiouy]*)$/);
  if (!m) return "";
  return m[1].replace(/(es|s|x|z|e)$/i, "");
}
function allitKey(t) {
  const clean = (t || "").replace(/\([^)]*\)|\[[^\]]*\]/g, " ")
    .normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().trim();
  const m = clean.match(/[a-z0-9]+/);
  return m ? m[0].slice(0, 2) : "";
}


let RIMES_POOL = null;
async function ensureRimesPool() {
  if (RIMES_POOL) return RIMES_POOL;
  const r = await fetch("./rimes.json");
  const arr = await r.json();
  RIMES_POOL = arr.map(x => ({ nom: x.n, phon: x.p || "", type: "RIME", source: x.c ? "Dico (" + x.c + ")" : "Dico Rimes", accroche: x.p ? "/" + x.p + "/" : "Entrée dictionnaire" }));
  return RIMES_POOL;
}

function cleanTitle(v) {
  return String(v || "")
    .replace(/['"]{2,}/g, " ")
    .replace(/^['"«»\s]+|['"«»\s]+$/g, "")
    .replace(/\s{2,}/g, " ")
    .trim();
}


let currentLex = "";
function isLexWord(item) {
  const s = String((item && (item.source || item.c)) || "").toLowerCase();
  const n = String((item && (item.nom || item.n)) || "").trim();
  if (item && item.type === "RIME") return true;
  if (s.includes("locution") || s.includes("lexique") || s.includes("termes") || s.includes("dico")) return true;
  return !n.includes(" ") && n.length <= 18 && s.startsWith("wiktionnaire:");
}

function applyFilters() {
  const qRaw = qEl.value.trim();
  const sVal = srcEl.value;
  const mode = (modeEl && modeEl.value) || "rime";
  const norm = (t) => (t || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
  const rk = mode === "rime" ? rimeKey(qRaw) : "";
  const k = norm(qRaw);
  const re = k ? new RegExp("(^|[^a-z0-9])" + k.replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + "(?=$|[^a-z0-9])", "i") : null;

  filtered = DATA.filter((x) => {
    if (currentLex === 'mot' && !isLexWord(x)) return false;
    if (currentLex === 'nom' && isLexWord(x)) return false;
    if (currentType && x.type !== currentType) return false;
    if (sVal && x.source !== sVal) return false;
    if (!qRaw) return true;
    if (mode === "rime") return Boolean(rk && rimeKey(cleanTitle(x.nom)) === rk);
    if (mode === "assonance") { const ak = assonanceKey(qRaw); return Boolean(ak && assonanceKey(cleanTitle(x.nom)) === ak); }
    if (mode === "alliteration") { const lk = allitKey(qRaw); return Boolean(lk && allitKey(cleanTitle(x.nom)) === lk); }
    return re.test(norm(cleanTitle(x.nom))) || re.test(norm(x.accroche));
  });
  if (qRaw && (mode === "rime" || mode === "assonance")) {
    filtered.sort((a, b) => phonScore(b.nom, qRaw, mode) - phonScore(a.nom, qRaw, mode) || a.nom.localeCompare(b.nom, "fr"));
  }
  countEl.textContent = filtered.length + " fiche" + (filtered.length > 1 ? "s" : "");
  renderBatch(true);
}

qEl.addEventListener("input", applyFilters);
srcEl.addEventListener("change", applyFilters);
moreEl.addEventListener("click", () => renderBatch(false));

document.querySelectorAll(".type-btn").forEach(btn => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".type-btn").forEach(b => b.classList.remove("active"));
    btn.classList.add("active");
    currentType = btn.dataset.type;
    
document.querySelectorAll(".lex-btn").forEach(btn => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".lex-btn").forEach(b => b.classList.remove("active"));
    btn.classList.add("active");
    currentLex = btn.dataset.lex || "";
    applyFilters();
  });
});

applyFilters();
  });
});

randEl.addEventListener("click", () => {
  const pool = filtered.length ? filtered : DATA;
  const pick = pool[Math.floor(Math.random() * pool.length)];
  filtered = [pick];
  countEl.textContent = "Tirage au hasard";
  renderBatch(true);
});

if ("serviceWorker" in navigator) {
  window.addEventListener("load", () => navigator.serviceWorker.register("./sw.js").catch(() => {}));
}

applyFilters();

function normWord(t){return (t||"").normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase();}
function matchExactWord(text,q){const k=normWord(q).trim();if(!k)return true;const esc=k.replace(/[.*+?^${}()|[\]\\]/g,"\\$&");return new RegExp(`(^|[^a-z0-9])${esc}(?=$|[^a-z0-9])`,"i").test(normWord(text));}
function highlightExactWord(text,q){const k=normWord(q).trim();if(!k||!text)return text;const esc=k.replace(/[.*+?^${}()|[\]\\]/g,"\\$&");return String(text).replace(new RegExp(`(^|[^a-z0-9])(${esc})(?=$|[^a-z0-9])`,"gi"),(m,pre,w)=>`${pre}<mark>${w}</mark>`);}

</script>
<script>(function () {
  const SILO_URLS = { REEL: "./reel.json", MYTHES: "./mythes.json", FICTION: "./fiction.json" };
  const SILO_CACHE = {};
  async function loadSiloFile(type) {
    if (SILO_CACHE[type]) return SILO_CACHE[type];
    const r = await fetch(SILO_URLS[type]);
    const arr = await r.json();
    SILO_CACHE[type] = arr.map(x => ({
      nom: cleanTitle(x.nom) || "",
      accroche: x.accroche || "",
      type: type,
      source: x.source || type.toLowerCase()
    }));
    return SILO_CACHE[type];
  }
  const origApply = typeof applyFilters === "function" ? applyFilters : null;
  if (origApply) {
    window.applyFilters = async function () {
      const active = document.querySelector(".type-btn.active");
      const t = active ? (active.dataset.type || "") : "";
      if (t === "RIME" && typeof ensureRimesPool === "function") {
        const pool = await ensureRimesPool();
        const q = (document.getElementById("q")?.value || "").trim().toLowerCase();
        window.filtered = q ? pool.filter(x => (cleanTitle(x.nom) + " " + x.accroche).toLowerCase().includes(q)) : pool.slice();
        if (typeof countEl !== "undefined") countEl.textContent = filtered.length + " fiche" + (filtered.length > 1 ? "s" : "");
        if (typeof filtered !== "undefined") filtered = window.filtered; if (typeof renderBatch === "function") renderBatch(true);
        return;
      }
      if (SILO_URLS[t]) {
        const pool = await loadSiloFile(t);
        const q = (document.getElementById("q")?.value || "").trim().toLowerCase();
        const src = document.getElementById("src")?.value || "";
        window.filtered = pool.filter(x => (!q || (cleanTitle(x.nom) + " " + x.accroche).toLowerCase().includes(q)) && (!src || x.source === src));
        if (typeof countEl !== "undefined") countEl.textContent = filtered.length + " fiche" + (filtered.length > 1 ? "s" : "");
        if (typeof filtered !== "undefined") filtered = window.filtered; if (typeof renderBatch === "function") renderBatch(true);
        return;
      }
      return origApply();
    };
    document.querySelectorAll(".type-btn").forEach(btn => {
      btn.addEventListener("click", () => { setTimeout(() => window.applyFilters(), 0); });
    });
  }
})();</script>
</body>
</html>
"""

html = html.replace("__JSON_PAYLOAD__", json_str)
with open(OUT_HTML, "w", encoding="utf-8") as f:
    f.write(html)
with open(OUT_MANIFEST, "w", encoding="utf-8") as f:
    json.dump(manifest, f, ensure_ascii=False, indent=2)
with open(OUT_SW, "w", encoding="utf-8") as f:
    f.write(sw_js)

size_mb = os.path.getsize(OUT_HTML) / (1024 * 1024)
print(f"OK : {len(payload)} fiches | index.html={size_mb:.2f} Mo + manifest + sw.js")

import shutil
for _f in ["index.html", "reel.json", "mythes.json", "fiction.json", "rimes.json", "manifest.webmanifest", "sw.js"]:
    _src = Path("dist") / _f
    if _src.exists():
        shutil.copy2(_src, Path(_f))
