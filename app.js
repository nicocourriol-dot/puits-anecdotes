import { renderSigilSVG } from "./sigil.js";
import { getAllCarnet, toggleCarnet, saveDraft, loadDraft, exportCarnetJSON, importCarnetJSON } from "./db.js";

const DATA_BASE = "./data/build";
const worker = new Worker(new URL("./worker.js", import.meta.url), { type: "module" });

const state = {
  tab: "search",
  mode: "fiches",
  q: "",
  axe: "",
  typeFilter: "",
  maxSyll: 0,
  sort: "punch",
  items: [],
  totalMatches: 0,
  totalCards: 0,
  carnetIds: new Set(),
  duel: [],
};

const $ = (id) => document.getElementById(id);

function toast(msg) {
  const el = $("toast");
  el.textContent = msg;
  el.classList.add("show");
  clearTimeout(toast._t);
  toast._t = setTimeout(() => el.classList.remove("show"), 1700);
}

function updateFilterUI() {
  const parts = [];
  if (state.axe) parts.push(state.axe);
  if (state.typeFilter) parts.push(state.typeFilter);
  if (state.maxSyll) parts.push(`≤ ${state.maxSyll} syll.`);
  $("filterSummary").textContent = parts.length ? parts.join(" · ") : "Tous axes";
  $("clearFilters").hidden = parts.length === 0;
}

function triggerQuery() {
  worker.postMessage({
    type: "query",
    base: DATA_BASE,
    payload: {
      q: state.q,
      mode: state.mode,
      axe: state.axe,
      typeFilter: state.typeFilter,
      maxSyll: state.maxSyll,
      sort: state.sort,
    },
  });
}

function renderCard(c) {
  const saved = state.carnetIds.has(c.id);
  const rimeSuffix = c.cle_rime ? `<span class="rime-mark">-${c.cle_rime}</span>` : "";
  const rare = (c.score_punch || 0) >= 75;
  const sigil = renderSigilSVG(c.cle_rime || c.titre, 30, rare);
  const bars = [1,2,3].map(n => `<i class="${(c.score_punch||0) >= n*25 ? "on" : ""}"></i>`).join("");
  return `
    <article class="card" data-axe="${c.axe || "histoire"}" data-id="${c.id}">
      <div class="card-top">
        <div>
          <h3 class="card-title">${c.titre} ${rimeSuffix}</h3>
          <div class="meta-line">${c.axe || "histoire"} · ${c.syllabes || "?"} syll <span class="rarity-bars">${bars}</span>${rare ? ` <span class="stamp">RARE</span>` : ""}</div>
        </div>
        ${sigil}<div class="card-actions">
          <button class="icon-btn ${saved ? "saved" : ""}" data-act="save" aria-label="Garder">${saved ? "★" : "☆"}</button>
          <button class="icon-btn" data-act="open" aria-label="Ouvrir">↗</button>
        </div>
      </div>
      <p class="resume">${c.resume || ""}</p>
    </article>
  `;
}

function renderView() {
  const view = $("view");
  $("resultCount").textContent = `${state.totalMatches} / ${state.totalCards}`;

  if (state.tab === "search") {
    view.innerHTML = `<div class="list">${state.items.map(renderCard).join("") || `<p class="sub">Aucune fiche correspondante.</p>`}</div>`;
    return;
  }

  if (state.tab === "atelier") {
    loadDraft().then((txt) => {
      view.innerHTML = `
        <textarea class="editor" id="verseEditor" placeholder="Écris ton couplet, un vers par ligne…">${txt}</textarea>
        <div class="meta-line" id="verseStats" style="margin-top:8px;"></div>
      `;
      const ed = $("verseEditor");
      const preview = document.createElement("div");
      preview.className = "verse-wrap";
      preview.style.marginTop = "12px";
      ed.insertAdjacentElement("afterend", preview);
      const countSyll = (line) => {
        const clean = line.toLowerCase().normalize("NFD").replace(/\p{Diacritic}/gu, "");
        const groups = clean.match(/[aeiouy]+/g);
        return groups ? Math.max(1, groups.length) : 0;
      };
      const updateStats = () => {
        const rawLines = ed.value.split("\n");
        const nonEmpty = rawLines.filter((l) => l.trim());
        const totalSyl = nonEmpty.reduce((acc, l) => acc + countSyll(l), 0);
        $("verseStats").textContent = `${nonEmpty.length} vers · ${totalSyl} syll · ${ed.value.trim().split(/\s+/).filter(Boolean).length} mots`;
        preview.innerHTML = nonEmpty.map((l) => {
          const words = l.trim().split(/\s+/);
          const last = words.pop() || "";
          const head = words.join(" ");
          const syl = countSyll(l);
          return `<div class="verse-row"><div class="verse-text">${head ? head + " " : ""}<span class="verse-end">${last}</span></div><div class="verse-syl">${syl} syl</div></div>`;
        }).join("");
      };
      updateStats();
      ed.addEventListener("input", () => {
        saveDraft(ed.value);
        updateStats();
      });
    });
    return;
  }

  if (state.tab === "carnet") {
    getAllCarnet().then((items) => {
      view.innerHTML = `
        <div class="card-actions" style="margin-bottom:12px;">
          <button class="btn-filter" id="expJson">Exporter JSON</button>
          <button class="btn-filter" id="impJson">Importer JSON</button>
        </div>
        <div class="list">${items.map(renderCard).join("") || `<p class="sub">Carnet vide.</p>`}</div>
      `;
      $("expJson")?.addEventListener("click", async () => {
        const raw = await exportCarnetJSON();
        await navigator.clipboard?.writeText(raw);
        toast("Carnet copié en JSON");
      });
      $("impJson")?.addEventListener("click", async () => {
        const raw = prompt("Colle le JSON du carnet :");
        if (raw) {
          await importCarnetJSON(raw);
          await refreshCarnet();
          renderView();
          toast("Carnet importé");
        }
      });
    });
    return;
  }

  if (state.tab === "explore") {
    const duelLabel = `Duel ${state.duel.length}/2` + (state.duel.length === 2 ? ` : ${state.duel[0].titre} × ${state.duel[1].titre}` : "");
    view.innerHTML = `
      <p class="sub" style="margin-bottom:12px;">${duelLabel}</p>
      <div class="grid-axes">
        ${["histoire", "mythes", "fiction"].map((axe) => `
          <button class="tile" data-axe-pick="${axe}">
            <h3>${axe}</h3>
            <p>Filtrer cet axe</p>
          </button>
        `).join("")}
      </div>
    `;
    view.querySelectorAll("[data-axe-pick]").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.axe = btn.dataset.axePick;
        state.tab = "search";
        document.querySelectorAll(".tab").forEach((t) => t.classList.toggle("active", t.dataset.tab === "search"));
        updateFilterUI();
        triggerQuery();
        renderView();
      });
    });
  }
}

function openDetail(item) {
  const modal = $("detailModal");
  $("detailContent").innerHTML = `
    <div class="sheet-head">
      <h2 style="margin:0;font-family:var(--serif);">${item.titre}</h2>
      <button class="icon-btn" id="closeDetail">✕</button>
    </div>
    <p class="meta-line">/${item.phon || ""}/ · ${item.syllabes || "?"} syll · clé -${item.cle_rime || ""}</p>
    <p style="line-height:1.6;">${item.texte_complet || item.resume || ""}</p>
    <div class="card-actions" style="margin-top:12px;">
      <button class="btn-filter" id="duelPick">Ajouter au duel</button>
      ${item.url_wikipedia ? `<a class="btn-filter" href="${item.url_wikipedia}" target="_blank" rel="noopener">Wikipédia</a>` : ""}
    </div>
  `;
  $("closeDetail").onclick = () => modal.close();
  $("duelPick").onclick = () => {
    state.duel = [...state.duel.slice(-1), item];
    toast(`Duel : ${state.duel.map((d) => d.titre).join(" × ")}`);
    modal.close();
  };
  modal.showModal();
}

async function refreshCarnet() {
  const items = await getAllCarnet();
  state.carnetIds = new Set(items.map((x) => x.id));
}

let debounceTimer;
$("q").addEventListener("input", (e) => {
  state.q = e.target.value;
  clearTimeout(debounceTimer);
  debounceTimer = setTimeout(triggerQuery, 120);
});

document.querySelectorAll(".seg").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".seg").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    state.mode = btn.dataset.mode;
    triggerQuery();
  });
});

document.querySelectorAll(".tab").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".tab").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    state.tab = btn.dataset.tab;
    renderView();
  });
});

$("openFilters").onclick = () => $("filterSheet").showModal();
$("closeFilters").onclick = () => $("filterSheet").close();
$("applyFilters").onclick = () => {
  state.axe = $("fAxe").value;
  state.typeFilter = $("fType").value;
  state.maxSyll = Number($("fSyll").value || 0);
  state.sort = $("fSort").value;
  updateFilterUI();
  $("filterSheet").close();
  triggerQuery();
};
$("clearFilters").onclick = () => {
  state.axe = state.typeFilter = "";
  state.maxSyll = 0;
  $("fAxe").value = $("fType").value = $("fSyll").value = "";
  updateFilterUI();
  triggerQuery();
};

$("view").addEventListener("click", async (e) => {
  const cardEl = e.target.closest(".card");
  if (!cardEl) return;
  const item = state.items.find((x) => x.id === cardEl.dataset.id);
  if (!item) return;

  const act = e.target.closest("[data-act]")?.dataset.act;
  if (act === "save") {
    const added = await toggleCarnet(item);
    await refreshCarnet();
    toast(added ? "Gardé dans le carnet" : "Retiré du carnet");
    renderView();
  } else {
    openDetail(item);
  }
});

worker.onmessage = (e) => {
  if (e.data.type === "ready") {
    state.totalCards = e.data.total;
    triggerQuery();
  } else if (e.data.type === "results") {
    state.items = e.data.items;
    state.totalMatches = e.data.totalMatches;
    const pill = $("rimePill");
    if (e.data.rimeKey) {
      pill.textContent = `-${e.data.rimeKey}`;
      pill.hidden = false;
    } else {
      pill.hidden = true;
    }
    if (state.tab === "search") renderView();
  }
};

fetch(`${DATA_BASE}/build.json`).then((r) => r.json()).then((m) => {
  $("buildInfo").textContent = `v${m.version} · ${m.total_cards} fiches`;
}).catch(() => {});

await refreshCarnet();
worker.postMessage({ type: "init", base: DATA_BASE });
if ("serviceWorker" in navigator) navigator.serviceWorker.register("./sw.js").catch(() => {});
