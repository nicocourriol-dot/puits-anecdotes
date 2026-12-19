import re
import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(".")
DIST = ROOT / "dist"
DIST.mkdir(parents=True, exist_ok=True)

def load_json_list(path: Path):
    if not path.exists():
        return []
    raw = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(raw, list):
        return raw
    if isinstance(raw, dict):
        for k in ("items", "data", "entries"):
            if isinstance(raw.get(k), list):
                return raw[k]
    return []

def norm_item(item: dict, default_type: str):
    nom = str(item.get("nom") or item.get("n") or item.get("titre") or "").strip()
    accroche = str(item.get("accroche") or item.get("a") or item.get("resume") or item.get("texte") or "").strip()
    source = str(item.get("source") or item.get("s") or item.get("categorie") or "").strip()
    typ = str(item.get("type") or default_type or "REEL").upper().strip()
    if typ == "RÉEL":
        typ = "REEL"
    if not nom:
        return None
    return {"nom": nom, "accroche": accroche, "source": source, "type": typ}

index_items = [x for x in (norm_item(r, "REEL") for r in load_json_list(ROOT / "data/puits_index.json")) if x]
silo_files = {
    "REEL": ROOT / "dist/reel.json",
    "MYTHES": ROOT / "dist/mythes.json",
    "FICTION": ROOT / "dist/fiction.json",
    "RIME": ROOT / "dist/rimes.json",
}

merged = []
seen = set()

def push_items(items):
    for it in items:
        key = (it["type"], it["nom"].lower())
        if key in seen:
            continue
        seen.add(key)
        merged.append(it)

push_items(index_items)
for typ, p in silo_files.items():
    if not p.exists():
        p = ROOT / p.name
    push_items([x for x in (norm_item(r, typ) for r in load_json_list(p)) if x])

# Copie des silos vers dist/ si absents
for typ, p in silo_files.items():
    src = p if p.exists() else ROOT / p.name
    dst = DIST / src.name
    if src.exists() and src.resolve() != dst.resolve():
        shutil.copy2(src, dst)

data_json = re.sub(r"</(script)", r"<\\/\1", json.dumps(merged, ensure_ascii=False, separators=(",", ":")), flags=re.I)

html = f"""<!doctype html>
<html lang="fr">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
  <meta name="theme-color" content="#09090d">
  <link rel="manifest" href="manifest.webmanifest">
  <title>Puits d'Anecdotes — Atelier</title>
  <style>
    :root {{
      --bg: #09090d;
      --surface: #111118;
      --surface-2: #181822;
      --line: rgba(255,255,255,.09);
      --txt: #f5f5f9;
      --muted: #8e8ea3;
      --accent: #a78bfa;
      --accent-ink: #0d0a1a;
      --reel: #34d399;
      --mythes: #c084fc;
      --fiction: #38bdf8;
      --rime: #fbbf24;
      --r: 12px;
    }}
    * {{ box-sizing: border-box; }}
    html, body {{ margin: 0; padding: 0; background: var(--bg); color: var(--txt); font-family: ui-sans-serif, -apple-system, BlinkMacSystemFont, "SF Pro Text", "Segoe UI", sans-serif; -webkit-font-smoothing: antialiased; }}
    .topbar {{ max-width: 100vw; overflow-x: clip;
      position: sticky; top: 0; z-index: 30;
      background: rgba(9,9,13,.88); backdrop-filter: blur(16px);
      border-bottom: 1px solid var(--line);
      padding: 10px 14px;
    }}
    .topbar-in {{ max-width: 860px; margin: 0 auto; display: grid; gap: 8px; }}
    .brand-row {{ display: flex; align-items: center; justify-content: space-between; gap: 6px; flex-wrap: wrap; min-width: 0; }}
    .brand {{ display: flex; align-items: baseline; gap: 8px; }}
    .brand h1 {{ margin: 0; font-size: 1rem; font-weight: 700; letter-spacing: -.01em; }}
    .brand span {{ font-size: .76rem; color: var(--muted); font-variant-numeric: tabular-nums; }}
    .search-line {{ display: flex; gap: 6px; }}
    .search-line input {{
      flex: 1; min-width: 0; background: var(--surface); color: var(--txt);
      border: 1px solid var(--line); border-radius: var(--r); padding: 10px 12px; font-size: .95rem; outline: none;
    }}
    .search-line input:focus {{ border-color: var(--accent); }}
    .icon-btn {{
      background: var(--surface); color: var(--txt); border: 1px solid var(--line);
      border-radius: var(--r); padding: 7px 10px; font-size: .8rem; cursor: pointer; white-space: nowrap; flex-shrink: 0;
    }}
    .icon-btn.active {{ background: var(--accent); color: var(--accent-ink); border-color: var(--accent); font-weight: 700; }}
    .seg {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 3px; background: var(--surface); padding: 3px; border-radius: var(--r); border: 1px solid var(--line); width: 100%; }}
    .seg button {{
      background: transparent; color: var(--muted); border: 0; border-radius: 9px;
      padding: 7px 4px; font-size: .74rem; font-weight: 600; cursor: pointer; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
    }}
    .seg button.active {{ background: var(--surface-2); color: var(--txt); box-shadow: inset 0 0 0 1px var(--line); }}
    .main {{ max-width: 860px; margin: 0 auto; padding: 12px 14px calc(92px + env(safe-area-inset-bottom)); display: grid; gap: 12px; }}
    .drawer {{
      background: var(--surface); border: 1px solid var(--line); border-radius: var(--r);
      padding: 12px; display: grid; gap: 10px;
    }}
    .drawer[hidden] {{ display: none; }}
    .chips {{ display: flex; flex-wrap: wrap; gap: 6px; }}
    .chip {{
      background: var(--surface-2); color: var(--muted); border: 1px solid var(--line);
      border-radius: 999px; padding: 6px 11px; font-size: .8rem; cursor: pointer;
    }}
    .chip.active {{ background: var(--accent); color: var(--accent-ink); border-color: var(--accent); font-weight: 700; }}
    select.sel {{
      width: 100%; background: var(--surface-2); color: var(--txt); border: 1px solid var(--line);
      border-radius: 10px; padding: 8px 10px; font-size: .85rem;
    }}
    .rhyme-panel[hidden] {{ display: none; }}
    .rhyme-panel {{
      background: var(--surface); border: 1px solid var(--line); border-radius: var(--r); padding: 12px; display: grid; gap: 10px;
    }}
    .rhyme-head {{ display: flex; justify-content: space-between; align-items: center; gap: 8px; }}
    .rhyme-grid {{ display: flex; flex-wrap: wrap; gap: 6px; max-height: 220px; overflow: auto; }}
    .list {{ display: grid; gap: 8px; }}
    .card {{
      background: var(--surface); border: 1px solid var(--line); border-radius: var(--r);
      padding: 13px 14px; display: grid; gap: 7px;
    }}
    .card-head {{ display: flex; justify-content: space-between; align-items: flex-start; gap: 10px; }}
    .card-title {{ margin: 0; font-size: .98rem; font-weight: 700; line-height: 1.25; }}
    .tag {{ font-size: .68rem; font-weight: 700; letter-spacing: .04em; padding: 2px 7px; border-radius: 6px; border: 1px solid var(--line); color: var(--muted); flex-shrink: 0; }}
    .tag.REEL {{ color: var(--reel); border-color: rgba(52,211,153,.3); }}
    .tag.MYTHES {{ color: var(--mythes); border-color: rgba(192,132,252,.3); }}
    .tag.FICTION {{ color: var(--fiction); border-color: rgba(56,189,248,.3); }}
    .tag.RIME {{ color: var(--rime); border-color: rgba(251,191,36,.3); }}
    .sub {{ font-size: .78rem; color: var(--muted); }}
    .body {{ margin: 0; font-size: .9rem; line-height: 1.5; color: #d8d8e6; }}
    .actions {{ display: flex; gap: 6px; flex-wrap: wrap; margin-top: 2px; }}
    .act {{
      background: transparent; color: var(--muted); border: 1px solid var(--line);
      border-radius: 8px; padding: 5px 9px; font-size: .78rem; cursor: pointer;
    }}
    .act:hover, .act.on {{ color: var(--txt); border-color: var(--accent); background: rgba(167,139,250,.12); }}
    mark {{ background: rgba(167,139,250,.28); color: #fff; border-radius: 3px; padding: 0 2px; }}
    .dock {{
      position: fixed; left: 0; right: 0; bottom: 0; z-index: 30;
      background: rgba(17,17,24,.94); backdrop-filter: blur(14px);
      border-top: 1px solid var(--line); padding: 9px 14px calc(9px + env(safe-area-inset-bottom));
    }}
    .dock-in {{ max-width: 860px; margin: 0 auto; display: flex; justify-content: space-between; align-items: center; gap: 8px; }}
    dialog {{ width: min(820px, 94vw); background: var(--surface); color: var(--txt); border: 1px solid var(--line); border-radius: 16px; padding: 16px; }}
    dialog::backdrop {{ background: rgba(0,0,0,.72); }}
    .duel-cols {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 10px; margin-top: 12px; }}
    .toast {{
      position: fixed; left: 50%; bottom: 72px; transform: translateX(-50%); z-index: 60;
      background: var(--surface-2); color: var(--txt); border: 1px solid var(--accent);
      border-radius: 999px; padding: 7px 14px; font-size: .82rem; opacity: 0; pointer-events: none; transition: opacity .18s;
    }}
    .toast.show {{ opacity: 1; }}
  <style>
    :root {{
      --bg: #090a0f;
      --surface: #11131b;
      --surface-2: #171a26;
      --ink: #f3f5fb;
      --muted: #98a0b8;
      --line: rgba(255, 255, 255, 0.08);
      --accent: #8b7dff;
      --accent-soft: rgba(139, 125, 255, 0.16);
      --reel: #2dd4bf;
      --mythes: #f59e0b;
      --fiction: #fb7185;
      --rime: #a78bfa;
      --radius: 16px;
    }}
    * {{ box-sizing: border-box; }}
    html, body {{
      margin: 0;
      background: radial-gradient(1200px 520px at 50% -120px, rgba(139, 125, 255, 0.14), transparent 65%), var(--bg);
      color: var(--ink);
      font-family: ui-sans-serif, system-ui, -apple-system, "Inter", "SF Pro Text", sans-serif;
      -webkit-font-smoothing: antialiased;
    }}
    .topbar {{
      position: sticky; top: 0; z-index: 20;
      backdrop-filter: blur(16px) saturate(140%);
      background: rgba(9, 10, 15, 0.82);
      border-bottom: 1px solid var(--line);
      padding: 12px 14px 10px;
    }}
    .search-line input {{
      background: var(--surface); border: 1px solid var(--line); border-radius: 14px;
      color: var(--ink); font-size: 15px; padding: 11px 14px;
      transition: border-color .15s ease, box-shadow .15s ease;
    }}
    .search-line input:focus {{
      outline: none; border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-soft);
    }}
    .seg, .chips {{ display: flex; gap: 7px; overflow-x: auto; scrollbar-width: none; padding-bottom: 2px; }}
    .seg::-webkit-scrollbar, .chips::-webkit-scrollbar {{ display: none; }}
    .chip, .seg button {{
      flex: 0 0 auto; border-radius: 999px; border: 1px solid var(--line);
      background: var(--surface); color: var(--muted); font-weight: 600;
      transition: all .14s ease;
    }}
    .chip.active, .seg button.active {{
      background: var(--accent-soft); border-color: rgba(139, 125, 255, 0.55); color: var(--ink);
    }}
    .main {{ max-width: 820px; margin: 0 auto; padding: 14px 14px 84px; }}
    .drawer, .rhyme-panel {{
      background: var(--surface); border: 1px solid var(--line); border-radius: var(--radius);
      padding: 12px; margin-bottom: 12px;
    }}
    .list {{ display: grid; gap: 10px; }}
    .card {{
      position: relative;
      background: linear-gradient(180deg, var(--surface-2) 0%, var(--surface) 100%);
      border: 1px solid var(--line); border-radius: var(--radius); padding: 14px 15px;
      display: grid; gap: 8px; transition: transform .14s ease, border-color .14s ease;
    }}
    .card:active {{ transform: scale(0.992); }}
    .card-title {{ margin: 0; font-size: 16px; font-weight: 700; letter-spacing: -0.01em; }}
    .sub {{ color: var(--muted); font-size: 12px; }}
    .card .body {{
      margin: 0; color: rgba(243, 245, 251, 0.86); font-size: 14px; line-height: 1.5;
      display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden;
    }}
    .tag {{
      font-size: 10px; font-weight: 700; letter-spacing: 0.06em; text-transform: uppercase;
      padding: 4px 8px; border-radius: 999px; border: 1px solid var(--line); background: rgba(255,255,255,0.04);
    }}
    .tag.REEL {{ color: var(--reel); border-color: rgba(45, 212, 191, 0.35); }}
    .tag.MYTHES {{ color: var(--mythes); border-color: rgba(245, 158, 11, 0.35); }}
    .tag.FICTION {{ color: var(--fiction); border-color: rgba(251, 113, 133, 0.35); }}
    .tag.RIME {{ color: var(--rime); border-color: rgba(167, 139, 250, 0.35); }}
    .actions {{ display: flex; flex-wrap: wrap; gap: 6px; padding-top: 4px; }}
    .act {{
      background: rgba(255,255,255,0.03); border: 1px solid var(--line); color: var(--ink);
      border-radius: 10px; padding: 6px 10px; font-size: 12px; font-weight: 600;
    }}
    .act.on {{ background: var(--accent-soft); border-color: rgba(139, 125, 255, 0.55); }}
    mark {{ background: rgba(139, 125, 255, 0.28); color: #fff; border-radius: 4px; padding: 0 2px; }}
    dialog {{
      width: min(720px, calc(100vw - 20px)); background: var(--surface); color: var(--ink);
      border: 1px solid var(--line); border-radius: 20px; padding: 16px;
    }}
    dialog::backdrop {{ background: rgba(3, 4, 8, 0.72); backdrop-filter: blur(6px); }}
  </style>
</head>
<body>
  <header class="topbar">
    <div class="topbar-in">
      <div class="brand-row">
        <div class="brand">
          <h1>Atelier</h1>
          <span id="count">0</span>
        </div>
        <div style="display:flex;gap:6px">
          <button class="icon-btn" id="toggleFilters" type="button">Filtres</button>
          <button class="icon-btn" id="rand" type="button">Tirage</button>
          <button class="icon-btn" id="openSaved" type="button">Notes (<span id="savedCount">0</span>)</button>
        </div>
      </div>
      <div class="search-line">
        <input type="search" id="q" placeholder="Mot, nom, thème ou finale à rimer…" autocomplete="off">
        <button class="icon-btn" id="clearQ" type="button">✕</button>
      </div>
      <div class="seg" id="modeSeg">
        <button class="active" data-mode="mot" type="button">Fiches</button>
        <button data-mode="rime" type="button">Rimes</button>
        <button data-mode="assonance" type="button">Assonance</button>
        <button data-mode="alliteration" type="button">Allitération</button>
      </div>
    </div>
  </header>

  <main class="main">
    <section class="drawer" id="drawer" hidden>
      <div class="chips" id="lexRow">
        <button class="chip active" data-lex="" type="button">Tout</button>
        <button class="chip" data-lex="personne" type="button">Personnes / Œuvres</button>
        <button class="chip" data-lex="affaire" type="button">Affaires / Faits</button>
        <button class="chip" data-lex="mot" type="button">Mots</button>
        <button class="chip" data-lex="pepite" type="button">Pépites</button>
      </div>
      <div class="chips" id="typeRow">
        <button class="chip active" data-type="" type="button">Tous silos</button>
        <button class="chip" data-type="REEL" type="button">Réel</button>
        <button class="chip" data-type="MYTHES" type="button">Mythes</button>
        <button class="chip" data-type="FICTION" type="button">Fiction</button>
        <button class="chip" data-type="RIME" type="button">Rimes</button>
      </div>
      <select class="sel" id="src"><option value="">Toutes les sources</option></select>
      <div class="chips" id="historyRow"></div>
    </section>

    <section class="rhyme-panel" id="rhymeBox" hidden></section>
    <section class="list" id="list"></section>
  </main>

  <div class="dock" id="duelBar" hidden>
    <div class="dock-in">
      <span class="sub" id="duelStatus">Duel 0/2</span>
      <div style="display:flex;gap:6px">
        <button class="icon-btn active" id="openDuel" type="button">Comparer</button>
        <button class="icon-btn" id="clearDuel" type="button">Vider</button>
      </div>
    </div>
  </div>

  <dialog id="dlg">
    <div style="display:flex;justify-content:space-between;align-items:center;gap:8px">
      <strong id="dlgTitle">Atelier</strong>
      <button class="icon-btn" id="closeDlg" type="button">Fermer</button>
    </div>
    <div class="duel-cols" id="dlgBody"></div>
  </dialog>

  <div class="toast" id="toast"></div>

  <script>
    const DATA = {data_json};
    const STORAGE_SAVED = "puits_saved_v1";
    const STORAGE_HIST = "puits_hist_v1";

    let RHYME_FAMILIES = null;
    fetch("rimes_families.json").then((r) => (r.ok ? r.json() : null)).then((d) => {{
      RHYME_FAMILIES = d;
      if (state.q && state.mode === "rime") render();
    }}).catch(() => {{}});

    let state = {{
      q: "",
      mode: "mot",
      lex: "",
      type: "",
      src: "",
      limit: 50,
      saved: new Set(JSON.parse(localStorage.getItem(STORAGE_SAVED) || "[]")),
      history: JSON.parse(localStorage.getItem(STORAGE_HIST) || "[]"),
      duel: []
    }};

    const $ = (id) => document.getElementById(id);
    const norm = (s) => String(s || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/’/g, "'").trim();
    function cleanText(s) {{
      const bs = String.fromCharCode(92);
      return String(s || "").replace(new RegExp(`${{bs}}[^${{bs}}]+${{bs}}`, "g"), " ")
        .replace(/\\(se conjugue[^)]*\\)/gi, "")
        .replace(/→\\s*Modifier la liste d[’']anagrammes[\\s\\S]*$/i, "")
        .replace(/\\s{2,}/g, " ")
        .trim();
    }}

    function splitBio(raw) {{
      const clean = cleanText(raw || "");
      const dates = [];
      const dateMatches = clean.match(/\b(?:1[0-9]{3}|20[0-2][0-9])\b/g);
      if (dateMatches) {{
        for (const d of dateMatches) if (!dates.includes(d)) dates.push(d);
      }}
      const bioMatch = clean.match(/^[^,.;]{1,80},\\s*(?:n[ée]e?[^.;]{0,90}(?:et\\s+mort[^.;]{0,90})?)[,.]\\s*/i);
      const datesLine = bioMatch ? bioMatch[0].replace(/[,.]\\s*$/, "") : "";
      let story = bioMatch ? clean.slice(bioMatch[0].length).trim() : clean;
      if (!story || story.length < 25) story = clean;
      return {{ datesLine, years: dates.slice(0, 4), story }};
    }}

    const esc = (s) => String(s || "").replace(/[&<>"']/g, (c) => ({{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}}[c]));

    function toast(msg) {{
      const t = $("toast");
      t.textContent = msg;
      t.classList.add("show");
      clearTimeout(toast._id);
      toast._id = setTimeout(() => t.classList.remove("show"), 1500);
    }}

        const PEPITES = new Set([
      "paul kern",
      "albert roche",
      "belisaire",
      "victor de l'aveyron",
      "marinus van der lubbe",
      "nicolas jacques pelletier",
      "pierre francois lacenaire",
      "henri desire landru",
      "edme-samuel castaing",
      "lucia de berk",
      "christian ranucci",
      "georges paques"
    ].map((s) => s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase()));

    function isPepite(item) {{
      return PEPITES.has(norm(item.nom));
    }}

    function classifyLex(item) {{
      const s = String(item.source || "").toLowerCase();
      const n = String(item.nom || "").trim();
      const nNorm = norm(n);
      if (item.type === "RIME" || /(locution|lexique|termes|dico|expression|proverbe)/.test(s)) return "mot";
      if (!n.includes(" ") && n.length <= 18 && s.startsWith("wiktionnaire:")) return "mot";
      if (/^(affaire|disparition|meurtre|assassinat|attentat|emeute|guerre|bataille|bombe|attaque|coup d'etat|scandale|proces|massacre|crash|naufrage|vol|braquage)(?:[\\s:,-]|$)/.test(nNorm)) return "affaire";
      if (/^(categorie:|liste de|chronologie de|erreur judiciaire|operation )/.test(nNorm)) return "affaire";
      if (s.includes("categorie:") || n.split(/\\s+/).length > 5) return "affaire";
      return "personne";
    }}

    function rimeKey(word) {{
      const last = norm(word).split(/\\s+/).pop() || "";
      const w = last.replace(/[^a-z]/g, "");
      if (w.length < 2) return "";
      const rules = [
        [/(eres|ere|aire|aires|erre|erres|air|airs|ert|erts|ers|est)$/, "rime en -er"],
        [/(ons|ont|om)$/, "rime en -on"],
        [/(eur|eurs|eure|eures)$/, "rime en -eur"],
        [/(age|ages)$/, "rime en -age"],
        [/(isme|ismes)$/, "rime en -isme"],
        [/(tion|tions|sion|sions)$/, "rime en -tion"],
        [/(ment|ments|ant|ants|ent|ents|and|ands|ang|angs)$/, "rime en -an"],
        [/(eau|eaux|ot|ots|os|au|aux)$/, "rime en -o"],
        [/(in|ins|ain|ains|ein|eins|ien|iens)$/, "rime en -in"],
        [/(ou|ous|out|outs|oup|oups)$/, "rime en -ou"],
        [/(ie|ies|is|it|its|ix)$/, "rime en -i"],
        [/(ee|ees|er|ez|ai|ais|ait|aient)$/, "rime en -e"]
      ];
      for (const [re, tag] of rules) if (re.test(w)) return tag;
      return w.slice(-3);
    }}

    function vowelSig(s) {{
      const v = norm(s).match(/[aeiouy]/g) || [];
      return v.slice(-2).join("");
    }}

    function matchQuery(item, qNorm, mode) {{
      if (!qNorm) return true;
      const nomN = norm(item.nom);
      const accN = norm(item.accroche);
      const srcN = norm(item.source);
      if (mode === "rime") {{
        const rkQ = rimeKey(qNorm);
        return rkQ && rimeKey(nomN) === rkQ;
      }}
      if (mode === "assonance") return vowelSig(nomN) === vowelSig(qNorm) && vowelSig(qNorm).length > 0;
      if (mode === "alliteration") return norm(nomN.split(/\\s+/)[0] || "").startsWith(qNorm.slice(0, 2));
      const tokens = qNorm.split(/\\s+/).filter(Boolean);
      const hay = `${{nomN}} ${{accN}} ${{srcN}}`;
      return tokens.every((tok) => hay.includes(tok));
    }}

    function highlight(text, q) {{
      const safe = esc(text);
      const terms = q.trim().split(/\\s+/).filter((t) => t.length >= 2);
      if (!terms.length || state.mode !== "mot") return safe;
            const re = new RegExp("(" + terms.map((t) => t.replace(/[-/\\^$*+?.()[\\]|]/g, "\\\\$&")).join("|") + ")", "gi");
      return safe.replace(re, "<mark>$1</mark>");
    }}

    function normLex(v) {{ return v === "entite" ? "personne" : (v || ""); }}
    function getFiltered() {{
      const qN = norm(state.q);
      return DATA.filter((x) => {{
        if (state.type && x.type !== state.type) return false;
        if (state.src && x.source !== state.src) return false;
        const _lex = normLex(state.lex);
        if (_lex === "pepite" && !isPepite(x)) return false;
        if (_lex && _lex !== "pepite" && classifyLex(x) !== _lex) return false;
        if (matchQuery(x, qN, state.mode)) return true;
        if (state.mode === "rime" && _lex === "pepite" && qN) {{
          const hay = norm(`${{x.nom || ""}} ${{x.accroche || ""}}`);
          if (hay.includes(qN)) return true;
          const rk = rimeKey(qN);
          const fam = (RHYME_FAMILIES && rk && RHYME_FAMILIES[rk]) ? RHYME_FAMILIES[rk] : [];
          if (fam.some((w) => norm(w) === norm(x.nom) || hay.includes(norm(w)))) return true;
        }}
        return false;
      }}).sort((a, b) => (state.lex === "" && state.type === "")
        ? String(a.nom || "").localeCompare(String(b.nom || ""), "fr", {{ sensitivity: "base" }})
        : 0);
    }}

    function openDetail(item) {{
      const txtAll = String(item.accroche || "");
      const bio = splitBio(txtAll);
      const dates = [...new Set((txtAll.match(/\b(?:1[0-9]{{3}}|20[0-2][0-9]|[IVX]+e?\\s+si[èe]cle)\b/gi) || []))].slice(0, 6);
      const rk = rimeKey(item.nom);
      const rhymes = (RHYME_FAMILIES && rk && RHYME_FAMILIES[rk]) ? RHYME_FAMILIES[rk].slice(0, 24) : [];
      const wikiHost = String(item.source || "").toLowerCase().includes("wiktionnaire") ? "fr.wiktionary.org" : "fr.wikipedia.org";
      const wikiUrl = `https://${{wikiHost}}/wiki/Special:Search?search=${{encodeURIComponent(item.nom || "")}}`;
      $("dlgTitle").textContent = item.nom || "Fiche";
      $("dlgBody").innerHTML = `
        <article class="card" style="grid-column:1/-1;gap:10px">
          <div class="card-head">
            <h2 class="card-title">${{esc(item.nom)}}</h2>
            <span class="tag ${{esc(item.type)}}">${{esc(item.type)}} · ${{esc(classifyLex(item).toUpperCase())}}</span>
          </div>
          ${{item.source ? `<div class="sub">Source : ${{esc(item.source)}}</div>` : ""}}
          ${{dates.length ? `<div class="chips">${{dates.map((d) => `<span class="chip">${{esc(d)}}</span>`).join("")}}</div>` : ""}}
          <p class="body" style="white-space:pre-wrap">${{esc(txtAll || "Aucun détail enregistré.")}}</p>
          ${{rhymes.length ? `<div class="sub">Rimes (${{esc(rk)}}) : ${{rhymes.map((r) => esc(r)).join(" · ")}}</div>` : ""}}
          <div class="actions">
            <button class="act" type="button" id="dlgCopyAll">Copier tout</button>
            <a class="act" href="${{wikiUrl}}" target="_blank" rel="noopener">Chercher en ligne</a>
          </div>
        </article>`;
      $("dlg").showModal();
      const copyBtn = $("dlgCopyAll");
      if (copyBtn) copyBtn.onclick = async () => {{
        await navigator.clipboard?.writeText(`${{item.nom}}\n${{item.source || ""}}\n\n${{txtAll}}`);
        toast("Fiche copiée");
      }};
    }}

    function renderRhymeBox() {{
      const box = $("rhymeBox");
      const qN = norm(state.q);
      if (!qN || state.mode !== "rime" || !RHYME_FAMILIES) {{
        box.hidden = true;
        box.innerHTML = "";
        return;
      }}
      const key = rimeKey(qN);
      const all = RHYME_FAMILIES[key] || [];
      const words = all.filter((w) => state.lex === "entite" ? w.includes(" ") : state.lex === "mot" ? !w.includes(" ") : true);
      if (!words.length) {{ box.hidden = true; box.innerHTML = ""; return; }}
      box.hidden = false;
      box.innerHTML = `
        <div class="rhyme-head">
          <strong>${{esc(key)}} · ${{words.length}} rimes</strong>
          <span class="sub">Tap = copier</span>
        </div>
        <div class="rhyme-grid">
          ${{words.slice(0, 140).map((w) => `<button type="button" class="chip" data-rw="${{esc(w)}}">${{esc(w)}}</button>`).join("")}}
        </div>`;
      box.querySelectorAll("[data-rw]").forEach((b) => {{
        b.onclick = async () => {{ await navigator.clipboard?.writeText(b.dataset.rw); toast("Copié : " + b.dataset.rw); }};
      }});
    }}

    function renderHistory() {{
      const row = $("historyRow");
      row.innerHTML = state.history.slice(0, 8).map((h) => `<button type="button" class="chip" data-h="${{esc(h)}}">${{esc(h)}}</button>`).join("");
      row.querySelectorAll("[data-h]").forEach((b) => {{
        b.onclick = () => {{ $("q").value = b.dataset.h; state.q = b.dataset.h; state.limit = 50; render(); }};
      }});
    }}

    function renderDuelBar() {{
      $("duelBar").hidden = state.duel.length === 0;
      $("duelStatus").textContent = `Duel ${{state.duel.length}}/2`;
    }}

    function render() {{
      renderRhymeBox();
      const list = getFiltered();
      const activeFilters = [state.lex, state.type, state.src].filter(Boolean).length;
      $("toggleFilters").classList.toggle("active", activeFilters > 0 || !$("drawer").hidden);
      $("toggleFilters").textContent = activeFilters ? `Filtres (${{activeFilters}})` : "Filtres";
      $("count").textContent = `${{list.length}}/${{DATA.length}}`;
      $("savedCount").textContent = state.saved.size;

      const slice = list.slice(0, state.limit);
      const container = $("list");
      container.innerHTML = slice.map((x, i) => {{
        const key = `${{x.type}}::${{x.nom}}`;
        const saved = state.saved.has(key);
        const duel = state.duel.some((d) => `${{d.type}}::${{d.nom}}` === key);
        const lexTag = isPepite(x) ? "PEPITE" : classifyLex(x).toUpperCase();
        return `
          <article class="card">
            <div class="card-head">
              <h2 class="card-title">${{highlight(x.nom, state.q)}}</h2>
              <span class="tag ${{esc(x.type)}}">${{esc(x.type)}} · ${{lexTag}}</span>
            </div>
            ${{x.source ? `<div class="sub">${{highlight(x.source, state.q)}}</div>` : ""}}
            ${{x.accroche ? `<p class="body">${{highlight(x.accroche.length > 220 ? x.accroche.slice(0, 220).replace(/\\s+\\S*$/, "") + "…" : x.accroche, state.q)}}</p>` : ""}}
            <div class="actions">
              <button class="act" type="button" data-i="${{i}}" data-a="detail">Détails</button>
              <button class="act" type="button" data-i="${{i}}" data-a="punch">Punchline</button>
              <button class="act ${{saved ? "on" : ""}}" type="button" data-i="${{i}}" data-a="save">${{saved ? "Noté" : "Noter"}}</button>
              <button class="act ${{duel ? "on" : ""}}" type="button" data-i="${{i}}" data-a="duel">${{duel ? "En duel" : "Duel"}}</button>
            </div>
          </article>`;
      }}).join("") || `<div class="card"><p class="body">Aucune fiche.</p></div>`;

      if (list.length > state.limit) {{
        const more = document.createElement("button");
        more.type = "button";
        more.className = "icon-btn";
        more.style.padding = "11px";
        more.textContent = `Charger plus (${{list.length - state.limit}})`;
        more.onclick = () => {{ state.limit += 60; render(); }};
        container.appendChild(more);
      }}

      container.querySelectorAll(".card").forEach((card, idx) => {{
        const item = slice[idx];
        if (!item) return;
        card.style.cursor = "pointer";
        card.onclick = (e) => {{
          if (e.target.closest("[data-a]")) return;
          openDetail(item);
        }};
      }});

      container.querySelectorAll("[data-a]").forEach((btn) => {{
        const item = slice[Number(btn.dataset.i)];
        const key = `${{item.type}}::${{item.nom}}`;
        btn.onclick = async (e) => {{
          e.stopPropagation();
          if (btn.dataset.a === "detail") {{
            openDetail(item);
          }} else if (btn.dataset.a === "punch") {{
            await navigator.clipboard?.writeText(`${{item.nom}} — ${{item.accroche}}`);
            toast("Punchline copiée");
          }} else if (btn.dataset.a === "save") {{
            if (state.saved.has(key)) state.saved.delete(key); else state.saved.add(key);
            localStorage.setItem(STORAGE_SAVED, JSON.stringify([...state.saved]));
            render();
          }} else {{
            const idx = state.duel.findIndex((d) => `${{d.type}}::${{d.nom}}` === key);
            if (idx >= 0) state.duel.splice(idx, 1);
            else state.duel = [...state.duel.slice(-1), item];
            renderDuelBar();
            render();
          }}
        }};
      }});
    }}

    function populateSources() {{
      const counts = new Map();
      for (const x of DATA) if (x.source) counts.set(x.source, (counts.get(x.source) || 0) + 1);
      const sel = $("src");
      for (const [s, c] of [...counts.entries()].sort((a, b) => b[1] - a[1]).slice(0, 80)) {{
        const o = document.createElement("option");
        o.value = s; o.textContent = `${{s}} (${{c}})`; sel.appendChild(o);
      }}
    }}

    $("toggleFilters").onclick = () => {{ $("drawer").hidden = !$("drawer").hidden; render(); }};
    $("q").oninput = (e) => {{ state.q = e.target.value; state.limit = 50; render(); }};
    $("q").onchange = (e) => {{
      const v = e.target.value.trim();
      if (v) {{ state.history = [v, ...state.history.filter((x) => x !== v)].slice(0, 12); localStorage.setItem(STORAGE_HIST, JSON.stringify(state.history)); renderHistory(); }}
    }};
    $("clearQ").onclick = () => {{ $("q").value = ""; state.q = ""; state.limit = 50; render(); }};
    $("src").onchange = (e) => {{ state.src = e.target.value; state.limit = 50; render(); }};

    document.querySelectorAll("#modeSeg button").forEach((b) => {{
      b.onclick = () => {{
        document.querySelectorAll("#modeSeg button").forEach((x) => x.classList.remove("active"));
        b.classList.add("active");
        state.mode = b.dataset.mode;
        render();
      }};
    }});
    document.querySelectorAll("#lexRow .chip").forEach((b) => {{
      b.onclick = () => {{
        document.querySelectorAll("#lexRow .chip").forEach((x) => x.classList.remove("active"));
        b.classList.add("active");
        state.lex = b.dataset.lex || "";
        state.limit = 50;
        render();
      }};
    }});
    document.querySelectorAll("#typeRow .chip").forEach((b) => {{
      b.onclick = () => {{
        document.querySelectorAll("#typeRow .chip").forEach((x) => x.classList.remove("active"));
        b.classList.add("active");
        state.type = b.dataset.type || "";
        state.limit = 50;
        render();
      }};
    }});

    $("rand").onclick = () => {{
      const pool = getFiltered();
      if (!pool.length) return toast("Rien à tirer");
      const pick = pool[Math.floor(Math.random() * pool.length)];
      $("dlgTitle").textContent = "Tirage";
      $("dlgBody").innerHTML = `<article class="card"><h2 class="card-title">${{esc(pick.nom)}}</h2><div class="sub">${{esc(pick.source)}}</div><p class="body">${{esc(pick.accroche)}}</p></article>`;
      $("dlg").showModal();
    }};
    $("openDuel").onclick = () => {{
      $("dlgTitle").textContent = "Duel";
      $("dlgBody").innerHTML = state.duel.map((d) => `<article class="card"><h2 class="card-title">${{esc(d.nom)}}</h2><div class="sub">${{esc(d.source)}}</div><p class="body">${{esc(d.accroche)}}</p></article>`).join("");
      $("dlg").showModal();
    }};
    $("clearDuel").onclick = () => {{ state.duel = []; renderDuelBar(); render(); }};
    $("openSaved").onclick = () => {{
      const items = DATA.filter((x) => state.saved.has(`${{x.type}}::${{x.nom}}`));
      $("dlgTitle").textContent = `Notes (${{items.length}})`;
      $("dlgBody").innerHTML = items.length
        ? items.map((d) => `<article class="card"><h2 class="card-title">${{esc(d.nom)}}</h2><div class="sub">${{esc(d.source)}}</div><p class="body">${{esc(d.accroche)}}</p></article>`).join("")
        : `<p class="body">Aucune fiche notée.</p>`;
      $("dlg").showModal();
    }};
    $("closeDlg").onclick = () => $("dlg").close();

    if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js").catch(() => {{}});
    populateSources();
    renderHistory();
    renderDuelBar();
    render();
  </script>
</body>
</html>
"""

out_html = DIST / "index.html"
out_html.write_text(html, encoding="utf-8")

ver = hashlib.sha256((data_json + html).encode("utf-8")).hexdigest()[:10]
sw_code = f"""const CACHE_NAME = "puits-anecdotes-{ver}";
const ASSETS = [
  "./",
  "./index.html",
  "./manifest.webmanifest",
  "./reel.json",
  "./mythes.json",
  "./fiction.json",
  "./rimes.json",
  "./rimes_families.json"
];

self.addEventListener("install", (event) => {{
  event.waitUntil(caches.open(CACHE_NAME).then((c) => c.addAll(ASSETS)).catch(() => {{}}));
  self.skipWaiting();
}});

self.addEventListener("activate", (event) => {{
  event.waitUntil(
    caches.keys().then((keys) => Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k))))
  );
  self.clients.claim();
}});

self.addEventListener("fetch", (event) => {{
  if (event.request.method !== "GET") return;
  event.respondWith(
    caches.match(event.request).then((cached) => {{
      const net = fetch(event.request).then((res) => {{
        if (res && res.ok) {{
          const copy = res.clone();
          caches.open(CACHE_NAME).then((c) => c.put(event.request, copy)).catch(() => {{}});
        }}
        return res;
      }}).catch(() => cached);
      return cached || net;
    }})
  );
}});
"""
(DIST / "sw.js").write_text(sw_code, encoding="utf-8")

manifest = {
    "name": "Puits d'Anecdotes",
    "short_name": "Puits",
    "start_url": "./",
    "display": "standalone",
    "background_color": "#0b0b10",
    "theme_color": "#0b0b10",
}
(DIST / "manifest.webmanifest").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

rf_src = ROOT / "data/rimes_families.json"
if rf_src.exists():
    shutil.copy2(rf_src, DIST / "rimes_families.json")

for f in ["index.html", "reel.json", "mythes.json", "fiction.json", "rimes.json", "rimes_families.json", "manifest.webmanifest", "sw.js"]:
    src = DIST / f
    if src.exists():
        shutil.copy2(src, ROOT / f)

print(f"OK : {len(merged)} fiches fusionnées | version SW={ver} | dist/ -> racine synchronisé")
