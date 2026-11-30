"""Rebuild the static results page docs/index.html from the stored results (no network needed)."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "dashboard"))
import build  # noqa: E402

if __name__ == "__main__":
    print("wrote", build.build())
