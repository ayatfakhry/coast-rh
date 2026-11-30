"""Post-hoc, gauge-free refinements on the frozen 15-second results (see src/coastrh/posthoc.py).

Reads results/matched_levels.json only, so it runs without the raw data. Writes results/posthoc.json.
The frozen headline in results/summary.json is not touched.
"""
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from coastrh import posthoc as ph  # noqa: E402
from coastrh.protocol import BOOTSTRAP_REPLICATES, BOOTSTRAP_SEED, CALIBRATION_DAY  # noqa: E402

KS = (2.0, 2.5, 3.0, 3.5, 4.0, 5.0)
MAIN_K = 3.0


def build():
    rows = [r for r in json.loads((ROOT / "results/matched_levels.json").read_text()) if r["sampling_s"] == 15]
    cal = [r for r in rows if r["date"] == CALIBRATION_DAY.isoformat()]
    ev = [r for r in rows if r["date"] != CALIBRATION_DAY.isoformat()]
    offsets = ph.frequency_offsets(cal)
    ev_f = ph.with_offsets(ev, offsets)
    run = lambda z: ph.score(z, BOOTSTRAP_SEED, BOOTSTRAP_REPLICATES)  # noqa: E731
    out = dict(
        note="Post-hoc (v0.3.0), gauge-free, on the frozen 15 s arcs. Not a new held-out result.",
        frozen=run(ev),
        per_frequency_offsets=dict(offsets_m={str(f): v for f, v in offsets.items()}, **run(ev_f)),
        screening=dict(window_s=ph.SCREEN_WINDOW_S, floor_m=ph.SCREEN_FLOOR_M, main_k=MAIN_K,
                       by_k={str(k): run(ph.screen(ev, k)) for k in KS}),
        combined=dict(k=MAIN_K, **run(ph.screen(ev_f, MAIN_K))),
    )
    return out


if __name__ == "__main__":
    r = build()
    (ROOT / "results/posthoc.json").write_text(json.dumps(r, indent=2))
    for name in ("frozen", "per_frequency_offsets", "combined"):
        v = r[name]
        print(f"{name:22s} n={v['n']:5d} RMSE {v['rmse_m']:.3f} [{v['rmse_day_bootstrap_ci95_m'][0]:.3f}, "
              f"{v['rmse_day_bootstrap_ci95_m'][1]:.3f}] bias {v['bias_m']:+.3f} max {v['max_abs_error_m']:.3f}")
    for k, v in r["screening"]["by_k"].items():
        print(f"screen k={k:4s} n={v['n']:5d} RMSE {v['rmse_m']:.3f} max {v['max_abs_error_m']:.3f}")
