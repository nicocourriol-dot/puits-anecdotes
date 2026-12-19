from pathlib import Path
import re

p = Path("scripts/build_web.py")
src = p.read_text(encoding="utf-8")

# 1) Remplace le bloc <style>...</style> par la DA Noire/Crimson complète
noir_css = """  <style>
    :root {{
      --bg: #110b0d;
      --surface: #1a1114;
      --surface-2: #24161b;
      --ink: #f6f1f1;
      --muted: #b39ea3;
      --line: rgba(246, 241, 241, 0.12);
      --crimson: #d92638;
      --crimson-soft: rgba(217, 38, 56, 0.18);
      --gold: #e0b15a;
      --serif: "Fraunces", "Iowan Old Style", Georgia, serif;
      --mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      --sans: ui-sans-serif, system-ui, -apple-system, "Inter", sans-serif;
    }}
    * {{ box-sizing: border-box; }}
    html, body {{
      margin: 0; min-height: 100%;
      background:
        radial-gradient(950px 440px at 15% -90px, rgba(217, 38, 56, 0.24), transparent 62%),
        radial-gradient(700px 360px at 90% 10%, rgba(224, 177, 90, 0.08), transparent 60%),
        var(--bg);
      color: var(--ink); font-family: var(--sans); -webkit-font-smoothing: antialiased;
    }}
    .topbar {{
      position: sticky; top: 0; z-index: 30;
      background: rgba(17, 11, 13, 0.88); backdrop-filter: blur(18px);
      border-bottom: 1px solid var(--line); padding: 14px 16px 12px;
    }}
    .brand-row {{
      display: flex; align-items: flex-end; justify-content: space-between; gap: 12px; margin-bottom: 10px;
    }}
    .brand-title {{
      margin: 0; font-family: var(--serif); font-size: 28px; line-height: 0.98;
      letter-spacing: -0.03em; font-weight: 700;
    }}
    .brand-title span {{ color: var(--crimson); display: block; }}
    .brand-sub {{ font-family: var(--mono); font-size: 11px; color: var(--muted); margin-top: 4px; }}
    .count-pill {{
      font-family: var(--mono); font-size: 12px; padding: 6px 10px; border-radius: 999px;
      border: 1px solid var(--line); background: var(--surface); color: var(--ink);
    }}
    .search-wrap {{ position: relative; display: flex; align-items: center; }}
    .search-line input {{
      width: 100%; background: var(--surface); border: 1px solid var(--line); border-radius: 14px;
      color: var(--ink); font-family: var(--serif); font-size: 18px; padding: 12px 74px 12px 14px;
    }}
    .search-line input:focus {{ outline: none; border-color: var(--crimson); box-shadow: 0 0 0 3px var(--crimson-soft); }}
    .rime-badge {{
      position: absolute; right: 10px; font-family: var(--mono); font-size: 11px; font-weight: 700;
      padding: 4px 8px; border-radius: 8px; background: var(--crimson); color: #fff;
    }}
    .seg, .chips {{ display: flex; gap: 7px; overflow-x: auto; scrollbar-width: none; margin-top: 8px; }}
    .seg::-webkit-scrollbar, .chips::-webkit-scrollbar {{ display: none; }}
    .chip, .seg button {{
      flex: 0 0 auto; border-radius: 999px; border: 1px solid var(--line);
      background: var(--surface); color: var(--muted); font-size: 12px; font-weight: 600; padding: 7px 12px;
    }}
    .chip.active, .seg button.active {{ background: var(--crimson); border-color: var(--crimson); color: #fff; }}
    .main {{ max-width: 780px; margin: 0 auto; padding: 14px 14px 104px; }}
    .list {{ display: grid; gap: 12px; }}
    .card {{
      background: linear-gradient(180deg, var(--surface-2) 0%, var(--surface) 100%);
      border: 1px solid var(--line); border-left: 3px solid var(--crimson);
      border-radius: 16px; padding: 16px; display: grid; gap: 9px;
    }}
    .card-head {{ display: flex; justify-content: space-between; align-items: flex-start; gap: 10px; }}
    .card-title {{ margin: 0; font-family: var(--serif); font-size: 22px; line-height: 1.15; }}
    .card-title mark {{ background: transparent; color: var(--crimson); }}
    .sub {{ font-family: var(--mono); font-size: 11px; color: var(--muted); }}
    .card .body {{
      margin: 0; font-size: 14px; line-height: 1.52; color: rgba(246, 241, 241, 0.9);
      display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden;
    }}
    .meta-row {{ display: flex; flex-wrap: wrap; gap: 6px; }}
    .tag {{
      font-family: var(--mono); font-size: 10px; padding: 3px 8px; border-radius: 999px;
      border: 1px solid var(--line); background: rgba(255,255,255,0.03); color: var(--muted);
    }}
    .tag.hot {{ border-color: rgba(217, 38, 56, 0.5); background: var(--crimson-soft); color: #ff9ca6; }}
    .punchline {{
      margin: 2px 0 0; padding-top: 10px; border-top: 1px solid var(--line);
      font-family: var(--serif); font-style: italic; font-size: 14px; color: #f0dfe2;
    }}
    .actions {{ display: flex; flex-wrap: wrap; gap: 6px; }}
    .act {{
      background: rgba(255,255,255,0.03); border: 1px solid var(--line); color: var(--ink);
      border-radius: 10px; padding: 6px 10px; font-size: 12px; font-weight: 600;
    }}
    .act.on {{ background: var(--crimson-soft); border-color: var(--crimson); }}
    .dock {{
      position: fixed; left: 50%; bottom: 14px; transform: translateX(-50%); z-index: 40;
      display: flex; gap: 4px; padding: 6px; border-radius: 999px;
      background: rgba(26, 17, 20, 0.92); backdrop-filter: blur(18px);
      border: 1px solid var(--line); box-shadow: 0 12px 32px rgba(0,0,0,0.45);
    }}
    .dock button {{
      border: 0; background: transparent; color: var(--muted); font-size: 11px; font-weight: 600;
      padding: 8px 14px; border-radius: 999px;
    }}
    .dock button.active {{ background: var(--crimson-soft); color: var(--ink); }}
  </style>"""

src, n = re.subn(r"  <style>[\s\S]*?  </style>", noir_css, src, count=1)
assert n == 1, "Bloc <style> non trouvé"

# 2) Injecte le rendu punchline + badge finale sans toucher à DATA ni au SW
if "punchline" not in src:
    src = src.replace(
        '<div class="actions">',
        '${{x.accroche ? `<p class="punchline">« ${{esc(x.accroche.split(".")[0].slice(0, 110))}} »</p>` : ""}}<div class="actions">',
        1,
    )

p.write_text(src, encoding="utf-8")
print("OK : patch_masterclass appliqué")
