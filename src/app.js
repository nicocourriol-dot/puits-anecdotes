import { renderSigilSVG, sigilColor } from "./sigil.js";
import { getAllCarnet, toggleCarnet, saveDraft, loadDraft, exportCarnetJSON, importCarnetJSON , getAllPunchlines} from "./db.js";

const DATA_BASE = "./data/build";
const worker = new Worker("./worker.js");

const state = {
  tab: "search",
  mode: "fiches",
  listView: "dossier",
  rhymeLen: 3,
  axeNoir: "",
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
  sugTarget: "atelier",
  sugItems: [],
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

function triggerQuery(target = "search", overrideQ = null) {
  worker.postMessage({
    type: "query",
    target,
    base: DATA_BASE,
    payload: {
      q: overrideQ ?? state.q,
      mode: target === "atelier" ? "rimes" : state.mode,
      axe: target === "atelier" ? "" : state.axe,
      typeFilter: target === "atelier" ? "" : state.typeFilter,
      maxSyll: target === "atelier" ? 0 : state.maxSyll,
      rhymeLen: state.rhymeLen || 3,
      axeNoir: target === "atelier" ? "" : (state.axeNoir || ""),
      sort: target === "atelier" ? "rare" : state.sort,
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
  const rRow = document.getElementById("rhymeLenRow");
  if (rRow) rRow.hidden = state.mode !== "rimes";
  $("resultCount").textContent = `${state.totalMatches} / ${state.totalCards}`;

  if (state.tab === "search") {
    const list = state.listView === "sigils"
      ? state.items.filter((x) => (x.score_punch || 0) >= 75 || x.rare)
      : state.items;
    const cls = state.listView === "compact" ? "list list-compact" : "list";
    view.innerHTML = `<div class="${cls}">${list.map(renderCard).join("") || `<p class="sub">Aucune fiche correspondante.</p>`}</div>`;
    return;
  }

  if (state.tab === "atelier") {
    loadDraft().then((txt) => {
      view.innerHTML = `
        <textarea class="editor" id="verseEditor" placeholder="Écris ton couplet, un vers par ligne…">${txt}</textarea>
        <div class="meta-line" id="verseStats" style="margin-top:8px;"></div>
      `;
      const ed = $("verseEditor");
      const bar = document.createElement("div");
      bar.className = "atelier-toolbar";
      bar.innerHTML = `<button class="btn-filter" id="sceneBtn" type="button">Mode scène</button><button class="btn-filter" id="copyMdBtn" type="button">Copier MD</button>`;
      ed.insertAdjacentElement("beforebegin", bar);

      const heat = document.createElement("div");
      heat.className = "heat-bar";
      bar.insertAdjacentElement("afterend", heat);

      const stage = document.createElement("div");
      stage.className = "rhyme-stage";
      stage.style.marginTop = "12px";
      const preview = document.createElement("div");
      preview.className = "verse-wrap";
      const arcsSvg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
      arcsSvg.setAttribute("class", "rhyme-arcs");
      stage.append(preview, arcsSvg);
      ed.insertAdjacentElement("afterend", stage);

      const sceneBox = document.createElement("div");
      sceneBox.className = "stage-overlay";
      sceneBox.hidden = true;
      stage.insertAdjacentElement("afterend", sceneBox);

      const drawer = document.createElement("section");
      drawer.className = "sug-drawer";
      drawer.innerHTML = `<div class="meta-line" id="sugTitle">Suggestions de rimes (touche un vers)</div><div class="sug-list" id="sugList"></div>`;
      sceneBox.insertAdjacentElement("afterend", drawer);
      state.activeLine = 0;

      let sceneIdx = 0;
      const countSyll = (line) => {
        const clean = line.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
        const groups = clean.match(/[aeiouy]+/g);
        return groups ? Math.max(1, groups.length) : 0;
      };
      const endKey = (line) => {
        const last = (line.trim().split(/\s+/).pop() || "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^a-z]/g, "");
        const m = last.match(/[aeiouy]+[^aeiouy]*$/);
        return m ? m[0] : last.slice(-2);
      };
      const updateStats = () => {
        const nonEmpty = ed.value.split("\n").filter((l) => l.trim());
        const totalSyl = nonEmpty.reduce((acc, l) => acc + countSyll(l), 0);
        $("verseStats").textContent = `${nonEmpty.length} vers · ${totalSyl} syll · ${ed.value.trim().split(/\s+/).filter(Boolean).length} mots`;

        const keys = nonEmpty.map(endKey);
        const freq = new Map();
        keys.forEach((k) => k && freq.set(k, (freq.get(k) || 0) + 1));

        heat.style.gridTemplateColumns = `repeat(${Math.max(1, nonEmpty.length)}, 1fr)`;
        heat.innerHTML = keys.map((k) => {
          const n = freq.get(k) || 0;
          const col = n >= 2 ? sigilColor(k) : "var(--line)";
          return `<i style="background:${col};opacity:${n >= 2 ? 0.95 : 0.35}"></i>`;
        }).join("");

        preview.innerHTML = nonEmpty.map((l, i) => {
          const words = l.trim().split(/\s+/);
          const last = words.pop() || "";
          const head = words.join(" ");
          const k = keys[i];
          const col = k ? sigilColor(k) : "var(--crimson)";
          const activeCls = state.activeLine === i ? " active" : ""; return `<div class="verse-row${activeCls}" data-line="${i}"><div class="verse-text">${head ? head + " " : ""}<span class="verse-end" style="color:${col}">${last}</span></div><div class="verse-syl">${countSyll(l)} syl</div></div>`;
        }).join("");

        const rowH = 54;
        const h = Math.max(40, nonEmpty.length * rowH);
        arcsSvg.setAttribute("viewBox", `0 0 48 ${h}`);
        arcsSvg.style.height = `${h}px`;
        let paths = "";
        for (let i = 0; i < keys.length; i++) {
          if (!keys[i]) continue;
          for (let j = i + 1; j < keys.length; j++) {
            if (keys[i] === keys[j]) {
              const y1 = i * rowH + 27;
              const y2 = j * rowH + 27;
              const cx = 46 - Math.min(36, (j - i) * 9);
              const col = sigilColor(keys[i]);
              paths += `<path d="M 2 ${y1} Q ${cx} ${(y1 + y2) / 2} 2 ${y2}" fill="none" stroke="${col}" stroke-width="2" opacity="0.85"/>`;
            }
          }
        }
        arcsSvg.innerHTML = paths;

        preview.querySelectorAll("[data-line]").forEach((row) => {
          row.onclick = () => {
            const idx = Number(row.dataset.line);
            state.activeLine = idx;
            const lastWord = (nonEmpty[idx] || "").trim().split(/\s+/).pop() || "";
            $("sugTitle").textContent = `Rimes sur « ${lastWord} »`;
            triggerQuery("atelier", lastWord);
            updateStats();
          };
        });
        if (!sceneBox.hidden && nonEmpty.length) {
          sceneIdx = sceneIdx % nonEmpty.length;
          sceneBox.textContent = nonEmpty[sceneIdx];
        }
      };
      $("sceneBtn").onclick = () => {
        const nonEmpty = ed.value.split("\n").filter((l) => l.trim());
        if (!nonEmpty.length) return toast("Écris un vers d'abord");
        if (sceneBox.hidden) {
          sceneBox.hidden = false;
          sceneIdx = 0;
          sceneBox.textContent = nonEmpty[0];
        } else {
          sceneIdx = (sceneIdx + 1) % nonEmpty.length;
          sceneBox.textContent = nonEmpty[sceneIdx];
        }
      };
      $("copyMdBtn").onclick = async () => {
        const md = ed.value.split("\n").filter((l) => l.trim()).map((l) => `- ${l} *(${countSyll(l)})*`).join("\n");
        await navigator.clipboard?.writeText(md);
        toast("Couplet copié en Markdown");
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
        <div class="card-actions" style="margin-bottom:12px;"><button class="btn-filter" id="carnetPunchBtn" type="button">Punchlines</button>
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
    const [a1, a2] = state.duel;
    const bridge = a1 && a2
      ? (a1.cle_rime === a2.cle_rime
          ? `Pont phonétique : même finale -${a1.cle_rime}`
          : `Écart syllabique : ${Math.abs((a1.syllabes || 0) - (a2.syllabes || 0))} syll · axes ${a1.axe} / ${a2.axe}`)
      : "Sélectionne 2 fiches via « Ajouter au duel »";
    view.innerHTML = `
      <canvas class="constellation" id="constCanvas" width="700" height="220"></canvas>
      <div class="draw-row">
        <button class="btn-filter" data-draw="histoire">Tirage Histoire</button>
        <button class="btn-filter" data-draw="mythes">Tirage Mythes</button>
        <button class="btn-filter" data-draw="fiction">Tirage Fiction</button>
      </div>
      <div class="duel-box">
        <div class="meta-line">Duel ${state.duel.length}/2${a1 && a2 ? ` · ${a1.titre} × ${a2.titre}` : ""}</div>
        <div>${bridge}</div>
      </div>
      <div class="grid-axes">
        ${Object.entries(AXES_NOIR).map(([key, cfg]) => `
          <button class="tile" data-axe-noir="${key}" style="--axe-color:${cfg.color};border-color:${cfg.color}55;">
            <span class="axe-stamp">${cfg.stamp}</span>
            <h3 style="margin-top:6px;">${cfg.label}</h3>
            <p>Tirage ou filtre</p>
          </button>
        `).join("")}
      </div>
    `;
    const cv = $("constCanvas");
    const ctx = cv?.getContext("2d");
    if (ctx) {
      ctx.clearRect(0, 0, cv.width, cv.height);
      const pts = state.items.slice(0, 28).map((it, i) => ({
        x: 36 + ((i * 97) % (cv.width - 72)),
        y: 28 + ((i * 53) % (cv.height - 56)),
        key: it.cle_rime || "",
        rare: (it.score_punch || 0) >= 75,
        item: it,
      }));
      ctx.strokeStyle = "rgba(236,232,225,0.14)";
      ctx.lineWidth = 1;
      for (let i = 0; i < pts.length; i++) {
        for (let j = i + 1; j < pts.length; j++) {
          if (pts[i].key && pts[i].key === pts[j].key) {
            ctx.beginPath(); ctx.moveTo(pts[i].x, pts[i].y); ctx.lineTo(pts[j].x, pts[j].y); ctx.stroke();
          }
        }
      }
      pts.forEach((p) => {
        ctx.beginPath();
        ctx.arc(p.x, p.y, p.rare ? 5.5 : 3.5, 0, Math.PI * 2);
        ctx.fillStyle = p.rare ? "#C8A15A" : "#D7262F";
        ctx.fill();
      });
      cv.onclick = (ev) => {
        const rect = cv.getBoundingClientRect();
        const x = ((ev.clientX - rect.left) / rect.width) * cv.width;
        const y = ((ev.clientY - rect.top) / rect.height) * cv.height;
        const hit = pts.find((p) => Math.hypot(p.x - x, p.y - y) < 16);
        if (hit) openDetail(hit.item);
      };
    }
    view.querySelectorAll("[data-draw]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const pool = state.items.filter((x) => x.axe === btn.dataset.draw);
        const pick = (pool.length ? pool : state.items)[Math.floor(Math.random() * (pool.length || state.items.length || 1))];
        if (pick) openDetail(pick);
      });
    });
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
    <span class="axe-stamp" style="--axe-color:${AXES_NOIR[mapAxeNoir(item.axe)]?.color || "#C8A15A"}">${AXES_NOIR[mapAxeNoir(item.axe)]?.stamp || "ARCHIVES"}</span> <p class="meta-line">/${item.phon || ""}/ · ${item.syllabes || "?"} syll · clé -${item.cle_rime || ""}</p>
    <p style="line-height:1.6;">${item.texte_complet || item.resume || ""}</p>
    <div class="card-actions" style="margin-top:12px;">
      <button class="btn-filter" id="exportPngBtn" type="button">Export PNG</button>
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


document.getElementById("viewSwitch")?.addEventListener("click", (e) => {
  const btn = e.target?.closest?.("button[data-view]");
  if (!btn) return;
  state.listView = btn.dataset.view || "dossier";
  document.querySelectorAll("#viewSwitch button").forEach((b) => b.classList.toggle("active", b === btn));
  renderView();
});
document.getElementById("rhymeLen")?.addEventListener("change", (e) => {
  state.rhymeLen = Number(e.target.value || 3);
  triggerQuery();
});
document.getElementById("axeNoirFilter")?.addEventListener("change", (e) => {
  state.axeNoir = e.target.value || "";
  const el = document.getElementById("filterSummary");
  if (el) el.textContent = state.axeNoir ? `Axe : ${e.target.selectedOptions?.[0]?.textContent || state.axeNoir}` : "Tous axes";
  triggerQuery();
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

$("openFilters").onclick = () => {
  const dlg = $("filterSheet");
  if (!dlg) return;
  try {
    if (typeof dlg.showModal === "function" && !dlg.open) dlg.showModal();
    else dlg.setAttribute("open", "");
  } catch (_) {
    dlg.setAttribute("open", "");
  }
};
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
  state.axe = state.typeFilter = state.axeNoir = "";
  state.maxSyll = 0;
  const axSel = document.getElementById("axeNoirFilter");
  if (axSel) axSel.value = "";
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


worker.onerror = (ev) => {
  const el = document.getElementById("buildInfo");
  if (el) el.textContent = `Erreur worker: ${ev.message || "chargement impossible"}`;
};

worker.onmessage = (e) => {
  if (e.data.type === "worker_error") { const el = document.getElementById("buildInfo"); if (el) el.textContent = `Erreur init: ${e.data.message}`; return; }
  if (e.data.type === "ready") {
    state.totalCards = e.data.total;
    triggerQuery();
  } else if (e.data.type === "results") {
    if (e.data.target === "atelier") {
      state.sugItems = e.data.items.slice(0, 12);
      const box = $("sugList");
      if (box) {
        box.innerHTML = state.sugItems.map((it) => `<button class="sug-chip" type="button" data-ins="${it.titre.replace(/"/g, "&quot;")}">${it.titre} <span class="rime-mark">-${it.cle_rime || ""}</span></button>`).join("") || `<span class="sub">Aucune rime trouvée.</span>`;
        box.querySelectorAll("[data-ins]").forEach((b) => {
          b.onclick = () => {
            const ed = $("verseEditor");
            if (!ed) return;
            const lines = ed.value.split("\n");
            const idx = state.activeLine ?? Math.max(0, lines.length - 1);
            lines[idx] = `${lines[idx] || ""} ${b.dataset.ins}`.trim();
            ed.value = lines.join("\n");
            ed.dispatchEvent(new Event("input"));
            toast(`Inséré : ${b.dataset.ins}`);
          };
        });
      }
      return;
    }
    state.items = e.data.items;
    state.totalMatches = e.data.totalMatches;
    const pill = $("rimePill");
    if (e.data.rimeKey) {
      pill.textContent = `-${e.data.rimeKey}`;
      pill.hidden = false;
    } else {
      pill.hidden = true;
    }
    if (e.data.debugMeta) {
      const dm = e.data.debugMeta;
      const el = document.getElementById("buildInfo");
      if (el) el.textContent = `lang:${dm.langCount} ol:${dm.olCount} m:${dm.mode} s:${dm.sort}`;
    }
    if (state.tab === "search") renderView();
  }
};

fetch(`${DATA_BASE}/build.json`).then((r) => r.json()).then((m) => {
  $("buildInfo").textContent = `v${m.version} · ${m.total_cards} fiches`;
}).catch(() => {});

worker.postMessage({ type: "init", base: DATA_BASE });
refreshCarnet().catch(() => {});
if ("serviceWorker" in navigator) navigator.serviceWorker.register("./sw.js").catch(() => {});

const settingsBar = document.createElement("div");
settingsBar.style.cssText = "position:fixed;right:12px;bottom:calc(74px + env(safe-area-inset-bottom));z-index:25;display:flex;gap:6px;";
settingsBar.innerHTML = `<button class="btn-filter" id="themeBtn" type="button">Papier</button><button class="btn-filter" id="sobreBtn" type="button">Sobre</button>`;
document.body.appendChild(settingsBar);
$("themeBtn").onclick = () => {
  document.body.classList.toggle("paper");
  toast(document.body.classList.contains("paper") ? "Thème papier" : "Thème encre");
};
$("sobreBtn").onclick = () => {
  document.body.classList.toggle("sobre");
  toast(document.body.classList.contains("sobre") ? "Mode sobre actif" : "Matière active");
};

document.addEventListener("click", (e) => {
  if (e.target?.id !== "exportPngBtn") return;
  const modal = document.getElementById("detailModal");
  const title = modal?.querySelector("h2")?.textContent?.trim() || "Atelier Noir";
  const meta = modal?.querySelector(".meta-line")?.textContent?.trim() || "";
  const line = (document.getElementById("punchInput")?.value || modal?.querySelector("p:not(.meta-line)")?.textContent || title).trim();

  const cv = document.createElement("canvas");
  cv.width = 1080;
  cv.height = 1080;
  const ctx = cv.getContext("2d");
  ctx.fillStyle = "#08080A";
  ctx.fillRect(0, 0, 1080, 1080);
  ctx.strokeStyle = "#D7262F";
  ctx.lineWidth = 4;
  ctx.strokeRect(48, 48, 984, 984);

  ctx.fillStyle = "#C8A15A";
  ctx.font = "600 28px monospace";
  ctx.fillText("ATELIER NOIR", 96, 130);

  ctx.fillStyle = "#ECE8E1";
  ctx.font = "700 68px Georgia, serif";
  ctx.fillText(title.slice(0, 28), 96, 230);

  ctx.fillStyle = "#D7262F";
  ctx.font = "italic 34px Georgia, serif";
  ctx.fillText(meta.slice(0, 56), 96, 295);

  ctx.fillStyle = "#ECE8E1";
  ctx.font = "44px Georgia, serif";
  const words = line.split(/\s+/).filter(Boolean);
  let row = "", y = 450;
  for (const w of words) {
    const test = row ? `${row} ${w}` : w;
    if (ctx.measureText(test).width > 880) {
      ctx.fillText(row, 96, y);
      row = w;
      y += 64;
      if (y > 920) break;
    } else {
      row = test;
    }
  }
  if (row && y <= 920) ctx.fillText(row, 96, y);

  const link = document.createElement("a");
  link.download = "punch-atelier-noir.png";
  link.href = cv.toDataURL("image/png");
  link.click();
  toast("PNG généré");
});


const AXES_NOIR = {
  trahisons: { label: "Trahisons et procès", stamp: "INSTRUIT", color: "#B91C1C" },
  milieu: { label: "Milieu et hors-la-loi", stamp: "RECHERCHÉ", color: "#D97706" },
  occulte: { label: "Pactes et occulte", stamp: "INTERDIT", color: "#7C3AED" },
  empires: { label: "Empires et guerre", stamp: "CAMPAGNE", color: "#94A3B8" },
  creatures: { label: "Créatures et totems", stamp: "BESTIAIRE", color: "#2DD4BF" },
  enfers: { label: "Dieux et enfers", stamp: "ABÎME", color: "#38BDF8" },
};
function mapAxeNoir(axe = "") {
  const k = String(axe).toLowerCase();
  if (k.includes("trah") || k.includes("proces") || k.includes("hist")) return "trahisons";
  if (k.includes("milieu") || k.includes("crime") || k.includes("loi")) return "milieu";
  if (k.includes("occult") || k.includes("pact") || k.includes("mag")) return "occulte";
  if (k.includes("empir") || k.includes("guerr") || k.includes("bat")) return "empires";
  if (k.includes("creat") || k.includes("best") || k.includes("anim")) return "creatures";
  return "enfers";
}
fetch("./data/build/build.json").then((r) => r.ok ? r.json() : null).then((b) => {
  if (b?.version && navigator.serviceWorker?.controller) {
    navigator.serviceWorker.controller.postMessage({ type: "BUILD_VERSION", version: b.version });
  }
}).catch(() => {});

document.addEventListener("click", (e) => {
  const btn = e.target?.closest?.("[data-axe-noir]");
  if (!btn) return;
  const key = btn.dataset.axeNoir;
  const pool = state.items.filter((x) => mapAxeNoir(x.axe) === key);
  const pick = (pool.length ? pool : state.items)[Math.floor(Math.random() * (pool.length || state.items.length || 1))];
  if (pick) {
    openDetail(pick);
  } else {
    state.tab = "search";
    document.querySelectorAll(".tab").forEach((t) => t.classList.toggle("active", t.dataset.tab === "search"));
    triggerQuery();
    renderView();
  }
});

if (!localStorage.getItem("atelier_noir_ritual_v1")) {
  const steps = [
    { tag: "I · SCEAUX", title: "Chaque son grave son propre sceau", text: "Même finale phonétique, même symbole SVG. Les rimes rares portent un liseré or." },
    { tag: "II · DOSSIERS", title: "Six axes du Cabinet Noir", text: "Trahisons, milieu, occulte, empires, créatures ou enfers : chaque pièce porte son tampon." },
    { tag: "III · SCÈNE", title: "Écris face aux arcs de rime", text: "Compte tes syllabes, relie tes rimes en direct et exporte tes punchlines en PNG." },
  ];
  let idx = 0;
  const ov = document.createElement("div");
  ov.className = "ritual-overlay";
  const renderStep = () => {
    const st = steps[idx];
    ov.innerHTML = `
      <div class="ritual-box">
        <div class="meta-line" style="color:var(--gold);">${st.tag}</div>
        ${renderSigilSVG(st.tag, 52, true)}
        <h2 style="margin:0;font-family:var(--serif);font-size:26px;">${st.title}</h2>
        <p class="sub" style="line-height:1.55;">${st.text}</p>
        <div style="display:flex;gap:8px;justify-content:center;margin-top:6px;">
          <button class="btn-filter" id="ritualSkip" type="button">Passer</button>
          <button class="btn-primary" id="ritualNext" type="button">${idx < steps.length - 1 ? "Suivant" : "Entrer"}</button>
        </div>
      </div>
    `;
    ov.querySelector("#ritualSkip").onclick = () => {
      localStorage.setItem("atelier_noir_ritual_v1", "1");
      ov.remove();
    };
    ov.querySelector("#ritualNext").onclick = () => {
      if (idx < steps.length - 1) {
        idx += 1;
        renderStep();
      } else {
        localStorage.setItem("atelier_noir_ritual_v1", "1");
        ov.remove();
      }
    };
  };
  renderStep();
  document.body.appendChild(ov);
}



let sigilPressTimer = null;
let sigilLongPress = false;

function openSigilFamily(svgEl) {
  const key = svgEl?.closest?.("[data-sigil-key]")?.dataset?.sigilKey
    || svgEl?.closest?.(".card")?.querySelector(".rime-mark")?.textContent?.replace(/^-/, "").trim()
    || "";
  if (!key || key === "—") return;
  const qInput = document.getElementById("q");
  state.q = key;
  if (qInput) qInput.value = key;
  state.mode = "rimes";
  state.listView = "dossier";
  state.tab = "search";
  document.querySelectorAll(".seg").forEach((s) => s.classList.toggle("active", s.dataset.mode === "rimes"));
  document.querySelectorAll("#viewSwitch button").forEach((s) => s.classList.toggle("active", s.dataset.view === "dossier"));
  document.querySelectorAll(".tab").forEach((t) => t.classList.toggle("active", t.dataset.tab === "search"));
  if (typeof triggerQuery === "function") triggerQuery();
  if (typeof renderView === "function") renderView();
  if (typeof toast === "function") toast(`Famille -${key}`);
}

document.addEventListener("pointerdown", (e) => {
  const svgEl = e.target?.closest?.("svg.sigil");
  if (!svgEl) return;
  sigilLongPress = false;
  clearTimeout(sigilPressTimer);
  sigilPressTimer = setTimeout(() => {
    sigilLongPress = true;
    openSigilFamily(svgEl);
  }, 450);
}, { passive: true });

document.addEventListener("pointerup", () => clearTimeout(sigilPressTimer), { passive: true });
document.addEventListener("pointercancel", () => clearTimeout(sigilPressTimer), { passive: true });
document.addEventListener("click", (e) => {
  if (!sigilLongPress) return;
  if (e.target?.closest?.("svg.sigil")) {
    e.preventDefault();
    e.stopPropagation();
  }
  sigilLongPress = false;
}, true);

(() => {
  const cv = document.createElement("canvas");
  cv.id = "smokeCanvas";
  cv.className = "smoke-canvas";
  cv.width = 480;
  cv.height = 140;
  document.body.prepend(cv);
  const ctx = cv.getContext("2d");
  if (!ctx) return;

  const puffs = Array.from({ length: 7 }, (_, i) => ({
    x: (i * 76) % cv.width,
    y: 40 + (i % 3) * 28,
    r: 36 + (i % 4) * 14,
    vx: 0.14 + (i % 3) * 0.05,
    phase: i * 1.1,
  }));

  let rafId = 0;
  let lastTick = 0;

  const canRun = () =>
    !document.hidden &&
    !document.body.classList.contains("sobre") &&
    !window.matchMedia?.("(prefers-reduced-motion: reduce)")?.matches &&
    navigator.connection?.saveData !== true;

  const step = (ts) => {
    rafId = 0;
    if (!canRun()) return;
    if (ts - lastTick >= 90) {
      lastTick = ts;
      ctx.clearRect(0, 0, cv.width, cv.height);
      for (const p of puffs) {
        p.x = (p.x + p.vx) % (cv.width + p.r * 2);
        const y = p.y + Math.sin(ts * 0.0006 + p.phase) * 7;
        const g = ctx.createRadialGradient(p.x - p.r, y, 4, p.x - p.r, y, p.r);
        g.addColorStop(0, "rgba(236, 232, 225, 0.08)");
        g.addColorStop(0.6, "rgba(215, 38, 47, 0.04)");
        g.addColorStop(1, "rgba(8, 8, 10, 0)");
        ctx.fillStyle = g;
        ctx.beginPath();
        ctx.arc(p.x - p.r, y, p.r, 0, Math.PI * 2);
        ctx.fill();
      }
    }
    rafId = requestAnimationFrame(step);
  };

  const syncLoop = () => {
    if (canRun() && !rafId) rafId = requestAnimationFrame(step);
    if (!canRun() && rafId) {
      cancelAnimationFrame(rafId);
      rafId = 0;
      ctx.clearRect(0, 0, cv.width, cv.height);
    }
  };

  document.addEventListener("visibilitychange", syncLoop);
  window.addEventListener("focus", syncLoop);
  new MutationObserver(syncLoop).observe(document.body, { attributes: true, attributeFilter: ["class"] });
  syncLoop();
})();

(() => {
  const storageKey = "atelier_noir_audio_v1";
  let enabled = localStorage.getItem(storageKey) === "1";
  let ctx = null;
  let lastScratch = 0;

  const bar = document.getElementById("sobreBtn")?.parentElement;
  if (bar && !document.getElementById("audioBtn")) {
    const btn = document.createElement("button");
    btn.className = "btn-filter";
    btn.id = "audioBtn";
    btn.type = "button";
    btn.textContent = enabled ? "Son: ON" : "Son: OFF";
    btn.onclick = () => {
      enabled = !enabled;
      localStorage.setItem(storageKey, enabled ? "1" : "0");
      btn.textContent = enabled ? "Son: ON" : "Son: OFF";
      toast(enabled ? "Sons discrets actifs" : "Sons coupés");
    };
    bar.appendChild(btn);
  }

  const canPlay = () => enabled && !document.body.classList.contains("sobre") && !document.hidden;

  const ensureCtx = () => {
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return null;
    if (!ctx) ctx = new AC();
    if (ctx.state === "suspended") ctx.resume().catch(() => {});
    return ctx;
  };

  const playTap = () => {
    if (!canPlay()) return;
    const ac = ensureCtx();
    if (!ac) return;
    const now = ac.currentTime;
    const osc = ac.createOscillator();
    const gain = ac.createGain();
    osc.type = "triangle";
    osc.frequency.setValueAtTime(190, now);
    osc.frequency.exponentialRampToValueAtTime(68, now + 0.035);
    gain.gain.setValueAtTime(0.025, now);
    gain.gain.exponentialRampToValueAtTime(0.0001, now + 0.04);
    osc.connect(gain).connect(ac.destination);
    osc.start(now);
    osc.stop(now + 0.045);
  };

  const playScratch = () => {
    if (!canPlay()) return;
    const nowMs = performance.now();
    if (nowMs - lastScratch < 75) return;
    lastScratch = nowMs;
    const ac = ensureCtx();
    if (!ac) return;
    const len = Math.floor(ac.sampleRate * 0.03);
    const buf = ac.createBuffer(1, len, ac.sampleRate);
    const data = buf.getChannelData(0);
    for (let i = 0; i < len; i++) data[i] = (Math.random() * 2 - 1) * (1 - i / len);
    const src = ac.createBufferSource();
    src.buffer = buf;
    const filter = ac.createBiquadFilter();
    filter.type = "bandpass";
    filter.frequency.value = 2600;
    filter.Q.value = 1.6;
    const gain = ac.createGain();
    gain.gain.value = 0.018;
    src.connect(filter).connect(gain).connect(ac.destination);
    src.start();
  };

  document.addEventListener("pointerdown", (e) => {
    if (e.target?.closest?.("button, .tab, .card, .sigil-tile, .sug-chip")) playTap();
  }, { passive: true });

  document.addEventListener("input", (e) => {
    if (e.target?.id === "verseEditor" || e.target?.id === "punchInput") playScratch();
  });
})();

document.addEventListener("click", async (e) => {
  if (e.target?.id !== "carnetPunchBtn") return;
  const rows = (await getAllPunchlines()).filter((r) => r.text && r.text.trim());
  const view = document.getElementById("view");
  if (!view) return;
  const renderPunchList = (list) => list.map((r) => `<article class="card"><div class="meta-line">Fiche #${r.id}</div><p style="margin:6px 0 8px;font-family:var(--serif);">${r.text}</p><div class="card-actions"><button class="btn-filter" data-copy-punch="${encodeURIComponent(r.text)}" type="button">Copier</button><button class="btn-filter" data-del-punch="${r.id}" type="button">Supprimer</button></div></article>`).join("") || `<p class="sub">Aucune punchline enregistrée.</p>`;
  view.innerHTML = `<div class="card-actions" style="margin-bottom:10px;gap:8px;flex-wrap:wrap;"><button class="btn-filter" id="backCarnetBtn" type="button">Retour carnet</button><button class="btn-filter" id="exportPunchTxtBtn" type="button">Export TXT</button><button class="btn-filter" id="exportPunchJsonBtn" type="button">Export JSON</button><span class="meta-line" id="punchCountBadge">${rows.length}</span><button class="btn-filter" id="importPunchBtn" type="button">Importer</button><input id="importPunchFile" type="file" accept=".txt,.json,text/plain,application/json" hidden /><input class="btn-filter" id="punchFilterInput" type="search" placeholder="Filtrer punchlines…" style="flex:1;min-width:160px;text-align:left;" /></div><div class="list" id="punchList">${renderPunchList(rows)}</div>`;
  const bindPunchActions = () => {
    view.querySelectorAll("[data-copy-punch]").forEach((btn) => {
      btn.onclick = async () => {
        const txt = decodeURIComponent(btn.dataset.copyPunch || "");
        try { await navigator.clipboard?.writeText(txt); } catch (_) {}
        toast("Punchline copiée");
      };
    });
    view.querySelectorAll("[data-del-punch]").forEach((btn) => {
      btn.onclick = async () => {
        await deletePunchline(btn.dataset.delPunch);
        btn.closest("article")?.remove();
        const idx = rows.findIndex((r) => String(r.id) === String(btn.dataset.delPunch));
        if (idx !== -1) rows.splice(idx, 1);
        const badge = view.querySelector("#punchCountBadge");
        if (badge) badge.textContent = String(rows.length);
        if (!rows.length) {
          const box = view.querySelector("#punchList");
          if (box) box.innerHTML = `<p class="sub">Aucune punchline enregistrée.</p>`;
        }
        toast("Punchline supprimée");
      };
    });
  };
  view.querySelector("#backCarnetBtn")?.addEventListener("click", () => renderView());
  view.querySelector("#punchFilterInput")?.addEventListener("input", (ev) => {
    const q = ev.target.value.trim().toLowerCase();
    const filtered = q ? rows.filter((r) => String(r.text || "").toLowerCase().includes(q) || String(r.id).includes(q)) : rows;
    const box = view.querySelector("#punchList");
    if (box) { box.innerHTML = renderPunchList(filtered); bindPunchActions(); }
  });
  bindPunchActions();
});

document.addEventListener("click", async (e) => {
  if (e.target?.id !== "exportPunchTxtBtn") return;
  const rows = (await getAllPunchlines()).filter((r) => r.text && r.text.trim());
  const content = rows.map((r) => `#${r.id} — ${r.text.trim()}`).join("\n\n");
  const blob = new Blob([content || "Aucune punchline."], { type: "text/plain;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const aLink = document.createElement("a");
  aLink.href = url;
  aLink.download = "cabinet-noir-punchlines.txt";
  aLink.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
  toast("Export TXT prêt");
});

document.addEventListener("click", (e) => {
  if (e.target?.id === "importPunchBtn") {
    document.getElementById("importPunchFile")?.click();
  }
});

document.addEventListener("change", async (e) => {
  if (e.target?.id !== "importPunchFile") return;
  const file = e.target.files?.[0];
  e.target.value = "";
  if (!file) return;
  const raw = await file.text();
  const entries = [];
  const trimmed = raw.trim();
  if (trimmed.startsWith("[") || trimmed.startsWith("{")) {
    try {
      const parsed = JSON.parse(trimmed);
      const list = Array.isArray(parsed) ? parsed : (parsed.punchlines || parsed.items || [parsed]);
      for (const item of list) {
        if (typeof item === "string" && item.trim()) {
          entries.push({ id: `imp_${Date.now()}_${entries.length}`, text: item.trim() });
        } else if (item && typeof item.text === "string" && item.text.trim()) {
          entries.push({ id: String(item.id || `imp_${Date.now()}_${entries.length}`), text: item.text.trim() });
        }
      }
    } catch (_) {}
  }
  if (!entries.length) {
    const blocks = trimmed.split(/\r?\n\s*\r?\n/).map((b) => b.trim()).filter(Boolean);
    blocks.forEach((b, idx) => {
      const m = b.match(/^#([^\s—-]+)\s*[—-]\s*([\s\S]+)$/);
      if (m) {
        entries.push({ id: m[1].trim(), text: m[2].trim() });
      } else {
        entries.push({ id: `imp_${Date.now()}_${idx}`, text: b });
      }
    });
  }
  if (!entries.length) {
    toast("Aucune punchline détectée");
    return;
  }
  for (const row of entries) {
    await savePunchline(row.id, row.text);
  }
  toast(`${entries.length} punchline(s) importée(s)`);
  document.getElementById("carnetPunchBtn")?.click();
});

document.addEventListener("click", async (e) => {
  if (e.target?.id !== "exportPunchJsonBtn") return;
  const rows = (await getAllPunchlines()).filter((r) => r.text && r.text.trim());
  const payload = JSON.stringify({ exported_at: new Date().toISOString(), punchlines: rows }, null, 2);
  const blob = new Blob([payload], { type: "application/json;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const aLink = document.createElement("a");
  aLink.href = url;
  aLink.download = "cabinet-noir-punchlines.json";
  aLink.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
  toast("Export JSON prêt");
});

/* fix-sheet-close-v17 */
(function () {
  function closeAllSheets() {
    document.querySelectorAll(".sheet, .drawer, #filtersSheet, #settingsSheet, .modal-sheet").forEach((el) => {
      el.classList.remove("open", "is-open", "active");
      el.setAttribute("hidden", "");
      el.setAttribute("aria-hidden", "true");
    });
  }
  document.addEventListener("click", (e) => {
    const t = e.target;
    if (!(t instanceof Element)) return;
    if (t.matches("#closeFilters, .close-filters, [data-close], .sheet-close, .drawer-close") || t.closest("#closeFilters, [data-close], .sheet-close, .drawer-close")) {
      e.preventDefault();
      closeAllSheets();
      return;
    }
    if (t.matches("#applyFilters, [data-apply-filters]") || t.closest("#applyFilters, [data-apply-filters]")) {
      setTimeout(closeAllSheets, 0);
      return;
    }
    if (t.matches(".sheet, .drawer, #filtersSheet, #settingsSheet, .modal-sheet")) {
      closeAllSheets();
    }
  }, true);
  window.__closeSheets = closeAllSheets;
})();

/* v3-fix-v18 */
(function () {
  function nukeOverlays() {
    document.querySelectorAll(
      '[id*="filter" i][class*="sheet" i], [id*="filter" i][class*="drawer" i], [id*="filter" i][class*="modal" i], .sheet, .drawer, .modal-backdrop, .backdrop'
    ).forEach((el) => {
      if (el.id === "settingsSheet") return;
      el.classList.remove("open", "is-open", "active", "visible", "show");
      el.setAttribute("hidden", "");
      el.setAttribute("aria-hidden", "true");
      el.style.display = "none";
    });
  }
  document.addEventListener("click", (e) => {
    const t = e.target instanceof Element ? e.target : null;
    if (!t) return;
    const txt = (t.textContent || "").trim();
    if (txt === "×" || txt === "✕" || txt === "Fermer" || t.closest('[id*="close" i], [class*="close" i]')) {
      if (t.closest('#settingsSheet')) return;
      nukeOverlays();
    }
    if (txt === "Appliquer" || t.closest('[id*="apply" i], [data-apply]')) {
      setTimeout(nukeOverlays, 30);
    }
  }, true);
  window.__nukeOverlays = nukeOverlays;
})();

/* v19-dialog-fix */
(function () {
  function closeFilterDialog() {
    const d = document.getElementById("filterSheet");
    if (!d) return;
    if (typeof d.close === "function" && d.open) {
      try { d.close(); } catch (_) {}
    }
    d.removeAttribute("open");
    d.setAttribute("hidden", "");
    d.style.display = "none";
  }
  function openFilterDialog() {
    const d = document.getElementById("filterSheet");
    if (!d) return;
    d.removeAttribute("hidden");
    d.style.display = "";
    if (typeof d.showModal === "function" && !d.open) {
      try { d.showModal(); } catch (_) { d.setAttribute("open", ""); }
    } else {
      d.setAttribute("open", "");
    }
  }
  document.addEventListener("click", (e) => {
    const t = e.target instanceof Element ? e.target : null;
    if (!t) return;
    if (t.closest("#closeFilters, #applyFilters")) {
      setTimeout(closeFilterDialog, 10);
      return;
    }
    if (t.closest("#openFilters, [data-open-filters]") || (t.tagName === "BUTTON" && t.textContent.trim() === "Filtres")) {
      openFilterDialog();
    }
  }, true);
  // Nettoie au boot si resté ouvert
  closeFilterDialog();
})();

/* v20-phonetic-filter */
(function () {
  function norm(s) {
    return (s || "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").trim();
  }
  window.__matchPhonetic = function (item, query, mode) {
    const q = norm(query);
    if (!q) return true;
    const t = norm(item.titre || item.nom || "");
    if (mode === "rimes") {
      return Boolean(item.cle && (item.cle === q || (item.phon || "").endsWith(q)));
    }
    if (mode === "assonance") {
      return Boolean(item.voy_fin && item.voy_fin === q.slice(-1));
    }
    if (mode === "allit") {
      return t.startsWith(q[0]);
    }
    return t.includes(q) || norm(item.resume_court || "").includes(q);
  };
})();


// === v44: Navigation catégories SVG & fiabilisation tactile iOS ===
(function initV44UI() {
  const AXE_CATALOG = [
    { key: "trahisons", tag: "INSTRUIT", name: "Trahisons & Procès", sub: "Rois, complots, affaires, parjures", color: "#E0405A", svg: '<svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="1.8"><path d="M12 3v18M5 7h14M6 7l-3 6h6l-3-6zm12 0l-3 6h6l-3-6z"/></svg>' },
    { key: "milieu", tag: "RECHERCHÉ", name: "Milieu & Hors-la-loi", sub: "Bandits, casseurs, bas-fonds", color: "#F0A030", svg: '<svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="1.8"><circle cx="12" cy="10" r="6"/><path d="M9 16v3h6v-3M10 10h.01M14 10h.01"/></svg>' },
    { key: "occulte", tag: "INTERDIT", name: "Pactes & Occulte", sub: "Grimoires, sociétés secrètes, rituels", color: "#C04DFF", svg: '<svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="1.8"><path d="M12 3L2 20h20L12 3z"/><circle cx="12" cy="14" r="2.5"/></svg>' },
    { key: "empires", tag: "CAMPAGNE", name: "Empires & Guerre", sub: "Conquêtes, sièges, stratèges", color: "#7FA3D9", svg: '<svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="1.8"><path d="M14.5 17.5L3 6V3h3l11.5 11.5M13 19l6-6M16 16l4 4"/></svg>' },
    { key: "creatures", tag: "BESTIAIRE", name: "Créatures & Totems", sub: "Monstres, bêtes mythiques, chimères", color: "#3ECF8E", svg: '<svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="1.8"><path d="M6 19c2-6 4-10 12-14-1 5-3 9-7 14M10 19c2-4 5-7 10-9"/></svg>' },
    { key: "enfers", tag: "ABÎME", name: "Dieux & Enfers", sub: "Divinités sombres, malédictions, au-delà", color: "#4F6BFF", svg: '<svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="1.8"><path d="M12 2c2 4 6 6 6 11a6 6 0 1 1-12 0c0-3 2-5 3-7 0 2 1 3 3 3 0-3 0-5 0-7z"/></svg>' },
  ];

  function selectAxeNoir(key) {
    state.axeNoir = key || "";
    document.querySelectorAll("#axeStrip .axe-pill-card").forEach((b) => {
      b.classList.toggle("active", (b.dataset.axeKey || "") === state.axeNoir);
    });
    const found = AXE_CATALOG.find((x) => x.key === state.axeNoir);
    const sum = document.getElementById("filterSummary");
    if (sum) sum.textContent = found ? found.name : "Tous axes";
    const clr = document.getElementById("clearFilters");
    if (clr) clr.hidden = !state.axeNoir && !state.axe && !state.typeFilter && !state.maxSyll;
    triggerQuery();
  }

  document.getElementById("axeStrip")?.addEventListener("click", (e) => {
    const btn = e.target?.closest?.(".axe-pill-card");
    if (!btn) return;
    selectAxeNoir(btn.dataset.axeKey || "");
  });

  // Fiabilisation de la feuille Filtres sur Safari iOS
  const openBtn = document.getElementById("openFilters");
  const closeBtn = document.getElementById("closeFilters");
  const sheet = document.getElementById("filterSheet");
  if (openBtn && sheet) {
    openBtn.onclick = () => {
      try {
        if (typeof sheet.showModal === "function" && !sheet.open) sheet.showModal();
        else sheet.setAttribute("open", "");
      } catch (_) {
        sheet.setAttribute("open", "");
      }
    };
  }
  if (closeBtn && sheet) {
    closeBtn.onclick = () => {
      try { if (typeof sheet.close === "function") sheet.close(); } catch (_) {}
      sheet.removeAttribute("open");
    };
  }
  document.getElementById("clearFilters")?.addEventListener("click", () => {
    selectAxeNoir("");
  });

  // Injecter les 6 grandes cartes d'axes dans l'onglet Explorer
  const view = document.getElementById("view");
  if (view) {
    const obs = new MutationObserver(() => {
      if (state.tab !== "explore" || view.querySelector(".axe-grid-full")) return;
      const box = document.createElement("section");
      box.className = "axe-grid-full";
      box.innerHTML = AXE_CATALOG.map((a) => `
        <button type="button" class="axe-big-card" data-jump-axe="${a.key}" style="--axe-c:${a.color}">
          <span class="axe-thumb">${a.svg}</span>
          <span class="axe-big-meta">
            <span class="axe-pill-tag" style="color:${a.color}">${a.tag}</span>
            <h3 class="axe-big-title">${a.name}</h3>
            <p class="axe-big-sub">${a.sub}</p>
          </span>
          <span class="axe-chev">›</span>
        </button>
      `).join("");
      box.addEventListener("click", (e) => {
        const card = e.target?.closest?.("[data-jump-axe]");
        if (!card) return;
        state.tab = "search";
        document.querySelectorAll(".dock .tab").forEach((t) => t.classList.toggle("active", t.dataset.tab === "search"));
        selectAxeNoir(card.dataset.jumpAxe || "");
        renderView();
      });
      view.prepend(box);
    });
    obs.observe(view, { childList: true });
  }
})();
