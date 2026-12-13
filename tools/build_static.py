"""Build the static GitHub Pages site: the frontend plus the Python engine, run in the browser by Pyodide.

    python -m tools.build_static [OUT_DIR]      (default: dist/)

The output is plain files: index.html (static mode switched on), web.py and contact/*.py.
Serve it from any static host, e.g.  python -m http.server -d dist
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def build(out: Path) -> list[str]:
    files = ["web.py"] + sorted(f"contact/{p.name}" for p in (ROOT / "contact").glob("*.py"))
    if out.exists():
        for p in out.iterdir():  # keep a .git directory if the output is a checkout
            if p.name != ".git":
                shutil.rmtree(p) if p.is_dir() else p.unlink()
    (out / "contact").mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256()
    for f in files:
        data = (ROOT / f).read_bytes()
        digest.update(f.encode() + data)
        (out / f).write_bytes(data)
    html = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
    swaps = {"/*FC_STATIC*/false": "true", "/*FC_FILES*/[]": json.dumps(files),
             '/*FC_VER*/"dev"': json.dumps(digest.hexdigest()[:10])}
    for marker, value in swaps.items():
        if html.count(marker) != 1:
            raise SystemExit(f"marker {marker} not found exactly once in static/index.html")
        html = html.replace(marker, value)
    (out / "index.html").write_text(html, encoding="utf-8")
    (out / ".nojekyll").write_text("")
    return files


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "dist"
    files = build(out)
    print(f"built {out}: index.html + {len(files)} Python files")
