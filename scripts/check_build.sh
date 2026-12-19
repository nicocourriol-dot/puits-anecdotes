#!/usr/bin/env bash
set -euo pipefail
node --check src/sigil.js src/app.js src/db.js src/worker.js src/sw.js
git status -s
du -sh data/build dist
for f in index.html styles.css app.js sigil.js db.js worker.js manifest.json sw.js; do
  cmp -s "src/$f" "$f" || echo "DIFF root vs src: $f"
  cmp -s "src/$f" "dist/$f" || echo "DIFF dist vs src: $f"
done
