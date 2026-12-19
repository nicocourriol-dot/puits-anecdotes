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

data_json = json.dumps(merged, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

html = f"""<!doctype html>
<html lang="fr">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
  <meta name="theme-color" content="#0b0b10">
  <link rel="manifest" href="manifest.webmanifest">
  <title>Puits d'Anecdotes — Atelier</title>
  <style>
    :root {{
      --bg: #0b0b10;
      --panel: #13131b;
      --panel-2: #1a1a25;
      --line: #29293a;
      --txt: #f3f3f8;
      --muted: #9b9bb0;
      --accent: #7c6cff;
      --accent-2: #22c55e;
      --warn: #f59e0b;
      --radius: 14px;
    }}
    * {{ box-sizing: border-box; }}
    html, body {{ margin: 0; padding: 0; background: var(--bg); color: var(--txt); font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; -webkit-font-smoothing: antialiased; }}
    .wrap {{ max-width: 920px; margin: 0 auto; padding: 14px 14px calc(88px + env(safe-area-inset-bottom)); }}
    header {{ position: sticky; top: 0; z-index: 20; backdrop-filter: blur(14px); background: rgba(11,11,16,.86); border-bottom: 1px solid var(--line); padding: 12px 14px; }}
    .head-row {{ max-width: 920px; margin: 0 auto; display: flex; align-items: center; justify-content: space-between; gap: 10px; }}
    h1 {{ margin: 0; font-size: 1.15rem; letter-spacing: .2px; }}
    .meta {{ display: flex; gap: 8px; align-items: center; font-size: .82rem; color: var(--muted); }}
    .pill {{ background: var(--panel-2); border: 1px solid var(--line); border-radius: 999px; padding: 4px 10px; color: var(--txt); font-variant-numeric: tabular-nums; }}
    .controls {{ display: grid; gap: 10px; margin-top: 12px; }}
    .search-box {{ position: relative; display: flex; gap: 8px; }}
    input[type="search"], select {{
      width: 100%; background: var(--panel); color: var(--txt); border: 1px solid var(--line);
      border-radius: 12px; padding: 11px 13px; font-size: .96rem; outline: none;
    }}
    input[type="search"]:focus, select:focus {{ border-color: var(--accent); }}
    .btn {{
      background: var(--panel-2); color: var(--txt); border: 1px solid var(--line);
      border-radius: 11px; padding: 9px 12px; font-size: .86rem; cursor: pointer; white-space: nowrap;
    }}
    .btn:hover {{ border-color: #464663; }}
    .btn.active, .btn.primary {{ background: var(--accent); border-color: var(--accent); color: #fff; font-weight: 600; }}
    .row {{ display: flex; flex-wrap: wrap; gap: 7px; align-items: center; }}
    .grid-2 {{ display: grid; grid-template-columns: 1fr auto; gap: 8px; }}
    .history {{ display: flex; gap: 6px; overflow-x: auto; padding-bottom: 2px; }}
    .chip {{ font-size: .78rem; padding: 5px 10px; border-radius: 999px; background: var(--panel); border: 1px solid var(--line); color: var(--muted); cursor: pointer; white-space: nowrap; }}
    .chip:hover {{ color: var(--txt); border-color: var(--accent); }}
    .cards {{ display: grid; gap: 10px; margin-top: 14px; }}
    .card {{
      background: var(--panel); border: 1px solid var(--line); border-radius: var(--radius);
      padding: 14px; display: grid; gap: 8px;
    }}
    .card-top {{ display: flex; justify-content: space-between; gap: 10px; align-items: flex-start; }}
    .title {{ margin: 0; font-size: 1.02rem; line-height: 1.3; }}
    .badges {{ display: flex; gap: 5px; flex-shrink: 0; }}
    .badge {{ font-size: .7rem; font-weight: 700; padding: 3px 7px; border-radius: 6px; border: 1px solid var(--line); background: var(--panel-2); color: var(--muted); }}
    .badge.REEL {{ color: #4ade80; border-color: rgba(74,222,128,.35); }}
    .badge.MYTHES {{ color: #c084fc; border-color: rgba(192,132,252,.35); }}
    .badge.FICTION {{ color: #38bdf8; border-color: rgba(56,189,248,.35); }}
    .badge.RIME {{ color: #fbbf24; border-color: rgba(251,191,36,.35); }}
    .source {{ font-size: .8rem; color: var(--muted); }}
    .accroche {{ margin: 0; font-size: .92rem; line-height: 1.5; color: #dcdce8; }}
    .card-actions {{ display: flex; flex-wrap: wrap; gap: 7px; padding-top: 4px; }}
    mark {{ background: rgba(124,108,255,.28); color: #fff; border-radius: 4px; padding: 0 2px; }}
    .duel-bar {{
      position: fixed; left: 0; right: 0; bottom: 0; z-index: 30;
      background: rgba(19,19,27,.95); border-top: 1px solid var(--line); backdrop-filter: blur(12px);
      padding: 10px 14px calc(10px + env(safe-area-inset-bottom));
    }}
    .duel-inner {{ max-width: 920px; margin: 0 auto; display: flex; align-items: center; justify-content: space-between; gap: 10px; }}
    dialog {{
      width: min(860px, 94vw); background: var(--panel); color: var(--txt);
      border: 1px solid var(--line); border-radius: 16px; padding: 16px;
    }}
    dialog::backdrop {{ background: rgba(0,0,0,.7); }}
    .duel-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 12px; margin-top: 12px; }}
    .toast {{
      position: fixed; left: 50%; bottom: 76px; transform: translateX(-50%); z-index: 50;
      background: #1f2937; color: #fff; border: 1px solid #374151; padding: 8px 14px;
      border-radius: 999px; font-size: .84rem; opacity: 0; pointer-events: none; transition: opacity .2s;
    }}
    .toast.show {{ opacity: 1; }}
  </style>
</head>
<body>
  <header>
    <div class="head-row">
      <h1>Puits d'Anecdotes</h1>
      <div class="meta">
        <span class="pill" id="count">0 fiche</span>
        <button class="btn" id="openSaved" type="button">Épinglés (<span id="savedCount">0</span>)</button>
      </div>
    </div>
  </header>

  <main class="wrap">
    <section class="controls">
      <div class="search-box">
        <input type="search" id="q" placeholder="Rechercher un mot, un nom, un thème…" autocomplete="off">
        <button class="btn" id="clearQ" type="button" title="Effacer">✕</button>
      </div>

      <div class="grid-2">
        <select id="searchMode">
          <option value="mot">Mode : Mot entier (nom + accroche)</option>
          <option value="rime">Mode : Rime (sur le nom)</option>
          <option value="assonance">Mode : Assonance (voyelle + finale)</option>
          <option value="alliteration">Mode : Allitération (attaque)</option>
          <option value="dico_rime">Mode : Dico Rimes (silo séparé)</option>
        </select>
        <button class="btn primary" id="rand" type="button">Hasard</button>
      </div>

      <div class="row" id="lexRow">
        <button class="btn active" data-lex="" type="button">Tout</button>
        <button class="btn" data-lex="entite" type="button">Personnes / Œuvres</button>
        <button class="btn" data-lex="affaire" type="button">Affaires / Faits</button>
        <button class="btn" data-lex="mot" type="button">Mots</button>
      </div>

      <div class="row" id="typeRow">
        <button class="btn active" data-type="" type="button">Tous</button>
        <button class="btn" data-type="REEL" type="button">Réel</button>
        <button class="btn" data-type="FICTION" type="button">Fiction</button>
        <button class="btn" data-type="MYTHES" type="button">Mythes</button>
        <button class="btn" data-type="RIME" type="button">Rimes</button>
        <select id="src" style="max-width:260px"><option value="">Toutes les sources</option></select>
      </div>

      <div class="history" id="historyRow"></div>
    </section>

    <section id="rhymeBox" style="margin-top:14px" hidden></section>
    <section class="cards" id="list"></section>
  </main>

  <div class="duel-bar" id="duelBar" hidden>
    <div class="duel-inner">
      <span id="duelStatus" class="source">Duel : 0/2 sélectionnées</span>
      <div class="row">
        <button class="btn primary" id="openDuel" type="button">Comparer</button>
        <button class="btn" id="clearDuel" type="button">Vider</button>
      </div>
    </div>
  </div>

  <dialog id="dlg">
    <div style="display:flex;justify-content:space-between;align-items:center;gap:10px">
      <strong id="dlgTitle">Atelier</strong>
      <button class="btn" id="closeDlg" type="button">Fermer</button>
    </div>
    <div class="duel-grid" id="dlgBody"></div>
  </dialog>

  <div class="toast" id="toast"></div>

  <script>
    const DATA = {data_json};
    const STORAGE_SAVED = "puits_saved_v1";
    const STORAGE_HIST = "puits_hist_v1";

    let state = {{
      q: "",
      mode: "mot",
      lex: "",
      type: "",
      src: "",
      limit: 60,
      saved: new Set(JSON.parse(localStorage.getItem(STORAGE_SAVED) || "[]")),
      history: JSON.parse(localStorage.getItem(STORAGE_HIST) || "[]"),
      duel: []
    }};

    const $ = (id) => document.getElementById(id);
    const norm = (s) => String(s || "").normalize("NFD").replace(/[\\u0300-\\u036f]/g, "").toLowerCase().replace(/’/g, "'").trim();
    const esc = (s) => String(s || "").replace(/[&<>"']/g, (c) => ({{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}}[c]));

    function toast(msg) {{
      const t = $("toast");
      t.textContent = msg;
      t.classList.add("show");
      clearTimeout(toast._id);
      toast._id = setTimeout(() => t.classList.remove("show"), 1600);
    }}

    function classifyLex(item) {{
      const s = String(item.source || "").toLowerCase();
      const n = String(item.nom || "").trim();
      const nNorm = norm(n);
      if (item.type === "RIME" || /(locution|lexique|termes|dico|expression|proverbe)/.test(s)) return "mot";
      if (!n.includes(" ") && n.length <= 18 && s.startsWith("wiktionnaire:")) return "mot";
      if (/^(affaire|disparition|meurtre|assassinat|attentat|emeute|guerre|bataille|bombe|attaque|coup d'etat|scandale|proces|massacre|crash|naufrage|vol|braquage)\b/.test(nNorm)) return "affaire";
      if (/^(categorie:|liste de|chronologie de)/.test(nNorm)) return "affaire";
      return "entite";
    }}

    function phoneticTail(s, len = 3) {{
      const clean = norm(s).replace(/[^a-z]/g, "");
      return clean.slice(-len);
    }}

    function vowelSig(s) {{
      const v = norm(s).match(/[aeiouy]/g) || [];
      return v.slice(-2).join("");
    }}

    
    let RHYME_FAMILIES = null;
    fetch("rimes_families.json").then((r) => (r.ok ? r.json() : null)).then((d) => {{
      RHYME_FAMILIES = d;
      if (state.q && (state.mode === "rime" || state.mode === "dico_rime")) render();
    }}).catch(() => {{}});

    function rimeKey(word) {{
      const last = norm(word).split(/\\s+/).pop() || "";
      const w = last.replace(/[^a-z]/g, "");
      if (w.length < 2) return "";
      const rules = [
        [/(eres|ere|aire|aires|erre|erres|air|airs|ert|erts|ers|est)$/, "RIME_ER"],
        [/(ons|ont|om)$/, "RIME_ON"],
        [/(eur|eurs|eure|eures)$/, "RIME_EUR"],
        [/(age|ages)$/, "RIME_AGE"],
        [/(isme|ismes)$/, "RIME_ISME"],
        [/(tion|tions|sion|sions)$/, "RIME_TION"],
        [/(ment|ments|ant|ants|ent|ents|and|ands|ang|angs)$/, "RIME_AN"],
        [/(eau|eaux|ot|ots|os|au|aux)$/, "RIME_O"],
        [/(in|ins|ain|ains|ein|eins|ien|iens)$/, "RIME_IN"],
        [/(ou|ous|out|outs|oup|oups)$/, "RIME_OU"],
        [/(ie|ies|is|it|its|ix)$/, "RIME_I"],
        [/(ee|ees|er|ez|ai|ais|ait|aient)$/, "RIME_E"]
      ];
      for (const [re, tag] of rules) {{
        if (re.test(w)) return tag;
      }}
      return w.slice(-3);
    }}

    function renderRhymeBox() {{
      const box = $("rhymeBox");
      if (!box) return;
      const qN = norm(state.q);
      if (!qN || (state.mode !== "rime" && state.mode !== "dico_rime") || !RHYME_FAMILIES) {{
        box.hidden = true;
        box.innerHTML = "";
        return;
      }}
      const key = rimeKey(qN);
      const all = RHYME_FAMILIES[key] || [];
      const words = all.filter((w) => state.lex === "nom" ? w.includes(" ") : state.lex === "mot" ? !w.includes(" ") : true);
      if (!words.length) {{
        box.hidden = true;
        box.innerHTML = "";
        return;
      }}
      box.hidden = false;
      const sample = words.slice(0, 120);
      box.innerHTML = `
        <div class="card">
          <div class="card-top">
            <strong class="title">Dico rimes (${{words.length}} mots/titres en ${{esc(key)}})</strong>
            <span class="source">Tap = copier</span>
          </div>
          <div class="row" style="max-height:190px;overflow:auto">
            ${{sample.map((w) => `<button type="button" class="chip" data-rword="${{esc(w)}}">${{esc(w)}}</button>`).join("")}}
          </div>
        </div>`;
      box.querySelectorAll("button[data-rword]").forEach((b) => {{
        b.onclick = async () => {{
          await navigator.clipboard?.writeText(b.dataset.rword);
          toast(`Copié : ${{b.dataset.rword}}`);
        }};
      }});
    }}

    function matchQuery(item, qNorm, mode) {{
      if (!qNorm) return true;
      if (mode === "dico_rime" && item.type !== "RIME") return false;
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
      if (!terms.length || state.mode === "rime" || state.mode === "assonance") return safe;
      const re = new RegExp("(" + terms.map((t) => t.replace(/[.*+?^${{}}()|[\\]\\\\]/g, "\\\\$&")).join("|") + ")", "gi");
      return safe.replace(re, "<mark>$1</mark>");
    }}

    function populateSources() {{
      const counts = new Map();
      for (const x of DATA) {{
        if (!x.source) continue;
        counts.set(x.source, (counts.get(x.source) || 0) + 1);
      }}
      const top = [...counts.entries()].sort((a, b) => b[1] - a[1]).slice(0, 80);
      const sel = $("src");
      for (const [s, c] of top) {{
        const opt = document.createElement("option");
        opt.value = s;
        opt.textContent = `${{s}} (${{c}})`;
        sel.appendChild(opt);
      }}
    }}

    function getFiltered() {{
      const qN = norm(state.q);
      return DATA.filter((x) => {{
        if (state.type && x.type !== state.type) return false;
        if (state.src && x.source !== state.src) return false;
        if (state.lex && classifyLex(x) !== state.lex) return false;
        return matchQuery(x, qN, state.mode);
      }}).sort((a, b) => (state.lex === "" && state.type === "") ? String(a.nom || "").localeCompare(String(b.nom || ""), "fr", {{ sensitivity: "base" }}) : 0);
    }}

    function renderHistory() {{
      const row = $("historyRow");
      row.innerHTML = "";
      for (const h of state.history.slice(0, 8)) {{
        const b = document.createElement("button");
        b.type = "button";
        b.className = "chip";
        b.textContent = h;
        b.onclick = () => {{ $("q").value = h; state.q = h; state.limit = 60; render(); }};
        row.appendChild(b);
      }}
    }}

    function renderDuelBar() {{
      const bar = $("duelBar");
      bar.hidden = state.duel.length === 0;
      $("duelStatus").textContent = `Duel : ${{state.duel.length}}/2 sélectionnées`;
    }}

    function cardHTML(x, idx) {{
      const key = `${{x.type}}::${{x.nom}}`;
      const isSaved = state.saved.has(key);
      const inDuel = state.duel.some((d) => `${{d.type}}::${{d.nom}}` === key);
      const lexTag = classifyLex(x).toUpperCase();
      return `
        <article class="card">
          <div class="card-top">
            <h2 class="title">${{highlight(x.nom, state.q)}}</h2>
            <div class="badges">
              <span class="badge">${{lexTag}}</span>
              <span class="badge ${{esc(x.type)}}">${{esc(x.type)}}</span>
            </div>
          </div>
          ${{x.source ? `<div class="source">${{highlight(x.source, state.q)}}</div>` : ""}}
          ${{x.accroche ? `<p class="accroche">${{highlight(x.accroche, state.q)}}</p>` : ""}}
          <div class="card-actions">
            <button class="btn" type="button" data-act="copy" data-i="${{idx}}">Copier</button>
            <button class="btn" type="button" data-act="punch" data-i="${{idx}}">Punchline</button>
            <button class="btn ${{isSaved ? "active" : ""}}" type="button" data-act="save" data-i="${{idx}}">${{isSaved ? "Épinglé" : "Épingler"}}</button>
            <button class="btn ${{inDuel ? "active" : ""}}" type="button" data-act="duel" data-i="${{idx}}">${{inDuel ? "En duel" : "Duel"}}</button>
          </div>
        </article>`;
    }}

    function render() {{
      renderRhymeBox();
      const list = getFiltered();
      $("count").textContent = `${{list.length}} / ${{DATA.length}} fiches`;
      $("savedCount").textContent = state.saved.size;
      const slice = list.slice(0, state.limit);
      const container = $("list");
      container.innerHTML = slice.map((x, i) => cardHTML(x, i)).join("") || `<div class="card"><p class="accroche">Aucune fiche ne correspond aux filtres actifs.</p></div>`;

      if (list.length > state.limit) {{
        const more = document.createElement("button");
        more.type = "button";
        more.className = "btn";
        more.style.width = "100%";
        more.textContent = `Afficher plus (${{list.length - state.limit}} restantes)`;
        more.onclick = () => {{ state.limit += 80; render(); }};
        container.appendChild(more);
      }}

      container.querySelectorAll("button[data-act]").forEach((btn) => {{
        const item = slice[Number(btn.dataset.i)];
        const act = btn.dataset.act;
        const key = `${{item.type}}::${{item.nom}}`;
        btn.onclick = async () => {{
          if (act === "copy") {{
            await navigator.clipboard?.writeText(`${{item.nom}} — ${{item.accroche}}`);
            toast("Fiche copiée");
          }} else if (act === "punch") {{
            await navigator.clipboard?.writeText(`[${{item.type}}] ${{item.nom}} (${{item.source || "Archive"}}) : ${{item.accroche}}`);
            toast("Format punchline copié");
          }} else if (act === "save") {{
            if (state.saved.has(key)) state.saved.delete(key); else state.saved.add(key);
            localStorage.setItem(STORAGE_SAVED, JSON.stringify([...state.saved]));
            render();
          }} else if (act === "duel") {{
            const exists = state.duel.findIndex((d) => `${{d.type}}::${{d.nom}}` === key);
            if (exists >= 0) state.duel.splice(exists, 1);
            else state.duel = [...state.duel.slice(-1), item];
            renderDuelBar();
            render();
          }}
        }};
      }});
    }}

    $("q").addEventListener("input", (e) => {{ state.q = e.target.value; state.limit = 60; render(); }});
    $("q").addEventListener("change", (e) => {{
      const v = e.target.value.trim();
      if (v) {{
        state.history = [v, ...state.history.filter((x) => x !== v)].slice(0, 12);
        localStorage.setItem(STORAGE_HIST, JSON.stringify(state.history));
        renderHistory();
      }}
    }});
    $("clearQ").onclick = () => {{ $("q").value = ""; state.q = ""; state.limit = 60; render(); }};
    $("searchMode").onchange = (e) => {{ state.mode = e.target.value; render(); }};
    $("src").onchange = (e) => {{ state.src = e.target.value; state.limit = 60; render(); }};

    document.querySelectorAll("#lexRow .btn").forEach((b) => {{
      b.onclick = () => {{
        document.querySelectorAll("#lexRow .btn").forEach((x) => x.classList.remove("active"));
        b.classList.add("active");
        state.lex = b.dataset.lex || "";
        state.limit = 60;
        render();
      }};
    }});

    document.querySelectorAll("#typeRow .btn").forEach((b) => {{
      b.onclick = () => {{
        document.querySelectorAll("#typeRow .btn").forEach((x) => x.classList.remove("active"));
        b.classList.add("active");
        state.type = b.dataset.type || "";
        state.limit = 60;
        render();
      }};
    }});

    $("rand").onclick = () => {{
      const pool = getFiltered();
      if (!pool.length) return toast("Aucune fiche à tirer");
      const pick = pool[Math.floor(Math.random() * pool.length)];
      $("dlgTitle").textContent = "Tirage aléatoire";
      $("dlgBody").innerHTML = `<article class="card"><div class="card-top"><h2 class="title">${{esc(pick.nom)}}</h2><span class="badge ${{esc(pick.type)}}">${{esc(pick.type)}}</span></div><div class="source">${{esc(pick.source)}}</div><p class="accroche">${{esc(pick.accroche)}}</p></article>`;
      $("dlg").showModal();
    }};

    $("openDuel").onclick = () => {{
      $("dlgTitle").textContent = "Comparaison côte à côte";
      $("dlgBody").innerHTML = state.duel.map((d) => `<article class="card"><div class="card-top"><h2 class="title">${{esc(d.nom)}}</h2><span class="badge ${{esc(d.type)}}">${{esc(d.type)}}</span></div><div class="source">${{esc(d.source)}}</div><p class="accroche">${{esc(d.accroche)}}</p></article>`).join("");
      $("dlg").showModal();
    }};

    $("clearDuel").onclick = () => {{ state.duel = []; renderDuelBar(); render(); }};

    $("openSaved").onclick = () => {{
      const items = DATA.filter((x) => state.saved.has(`${{x.type}}::${{x.nom}}`));
      $("dlgTitle").textContent = `Fiches épinglées (${{items.length}})`;
      $("dlgBody").innerHTML = items.length
        ? items.map((d) => `<article class="card"><div class="card-top"><h2 class="title">${{esc(d.nom)}}</h2><span class="badge ${{esc(d.type)}}">${{esc(d.type)}}</span></div><div class="source">${{esc(d.source)}}</div><p class="accroche">${{esc(d.accroche)}}</p></article>`).join("")
        : `<p class="accroche">Aucune fiche épinglée pour l'instant.</p>`;
      $("dlg").showModal();
    }};

    $("closeDlg").onclick = () => $("dlg").close();

    if ("serviceWorker" in navigator) {{
      navigator.serviceWorker.register("sw.js").catch(() => {{}});
    }}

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
