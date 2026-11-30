"""Build docs/index.html: one self-contained page (works offline and on GitHub Pages) from the result files.

Usage: python dashboard/build.py [output.html]     (scripts/dashboard.py calls this)
"""
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import data  # noqa: E402


def payload():
    return dict(version=data.version(), arcs=data.arcs(), headline=data.headline(), days=data.days(), qc=data.qc_totals(),
                checks=data.checks(), posthoc=data.posthoc(), limits=data.limits())


def safe(text):
    return text.replace("</", "<\\/")


def build(out=None):
    out = Path(out) if out else data.ROOT / "docs" / "index.html"
    html = (HERE / "template.html").read_text()
    for key, value in (("__CSS__", (HERE / "style.css").read_text()), ("__SCREEN__", safe((HERE / "screen.js").read_text())),
                       ("__APP__", safe((HERE / "app.js").read_text())), ("__DATA__", safe(json.dumps(payload(), separators=(",", ":"), allow_nan=False))),
                       ("__REPO__", data.REPO), ("__PAGES__", data.PAGES), ("__VERSION__", data.version())):
        html = html.replace(key, value)
    out.write_text(html)
    return out


if __name__ == "__main__":
    p = build(sys.argv[1] if len(sys.argv) > 1 else None)
    print(f"wrote {p} ({p.stat().st_size // 1024} KiB)")
