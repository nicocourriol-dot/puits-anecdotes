const PALETTE = [
  "#D7262F", "#C8A15A", "#7C6FF7", "#2DD4BF", "#F59E0B", "#FB7185",
  "#38BDF8", "#A78BFA", "#4ADE80", "#F97316", "#E879F9", "#94A3B8",
];

function hashKey(key = "") {
  let h = 2166136261;
  for (let i = 0; i < key.length; i++) {
    h ^= key.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return h >>> 0;
}

export function sigilColor(key = "") {
  return PALETTE[hashKey(key || "x") % PALETTE.length];
}

export function renderSigilSVG(key = "", size = 28, rare = false) {
  const h = hashKey(key || "default");
  const color = PALETTE[h % PALETTE.length];
  const r = 18;
  const cx = 24;
  const cy = 24;
  const spokes = 3 + (h % 5);
  const angle0 = (h % 360) * (Math.PI / 180);

  let lines = "";
  for (let i = 0; i < spokes; i++) {
    const a = angle0 + (i * Math.PI * 2) / spokes;
    const x2 = (cx + Math.cos(a) * (r - 3)).toFixed(1);
    const y2 = (cy + Math.sin(a) * (r - 3)).toFixed(1);
    if (i % 3 === 0) {
      lines += `<circle cx="${cx}" cy="${cy}" r="${(6 + (i * 2)).toFixed(1)}" fill="none" stroke="${color}" stroke-width="1.6"/>`;
    } else if (i % 3 === 1) {
      lines += `<line x1="${cx}" y1="${cy}" x2="${x2}" y2="${y2}" stroke="${color}" stroke-width="1.8" stroke-linecap="round"/>`;
    } else {
      const mx = (cx + Math.cos(a + 0.4) * 11).toFixed(1);
      const my = (cy + Math.sin(a + 0.4) * 11).toFixed(1);
      lines += `<path d="M${cx},${cy} Q${mx},${my} ${x2},${y2}" fill="none" stroke="${color}" stroke-width="1.6"/>`;
    }
  }

  const ringStroke = rare ? "#C8A15A" : "rgba(236,232,225,0.28)";
  return `<svg class="sigil" width="${size}" height="${size}" viewBox="0 0 48 48" aria-hidden="true"><circle cx="${cx}" cy="${cy}" r="${r + 3}" fill="none" stroke="${ringStroke}" stroke-width="${rare ? 2.2 : 1.2}"/>${lines}</svg>`;
}
