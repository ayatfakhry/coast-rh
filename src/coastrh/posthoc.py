"""Post-hoc, gauge-free refinements applied to the frozen arc-level results.

Added in v0.3.0 after the frozen evaluation had been seen. None of them uses NOAA levels to accept or reject
an arc, and none changes the frozen headline; they show what simple, standard refinements would change.

- Per-frequency offsets: one additive offset per GPS band, still estimated on the calibration day only
  (the protocol used one pooled offset for all bands).
- Robust screening: an arc is dropped when it departs from the median of the other arcs within one hour by
  more than k scaled median absolute deviations (with a 0.05 m floor). It uses only GNSS retrievals.
"""
import numpy as np

SCREEN_WINDOW_S = 3600.0
SCREEN_FLOOR_M = 0.05
SCREEN_MIN_NEIGHBOURS = 5


def frequency_offsets(calibration_rows):
    """Offset per band from calibration-day arcs: mean(truth + RH)."""
    out = {}
    for f in sorted({r["frequency"] for r in calibration_rows}):
        z = [r for r in calibration_rows if r["frequency"] == f]
        out[f] = float(np.mean([r["truth_m"] + r["RH_m"] for r in z]))
    return out


def with_offsets(rows, offsets):
    return [dict(r, pred_m=-r["RH_m"] + offsets[r["frequency"]]) for r in rows]


def screen_mask(seconds, levels, k, window=SCREEN_WINDOW_S, floor=SCREEN_FLOOR_M, min_neighbours=SCREEN_MIN_NEIGHBOURS):
    """Keep-mask for one day of arcs (any order). Gauge-free: uses only the GNSS levels."""
    t = np.asarray(seconds, float)
    p = np.asarray(levels, float)
    keep = np.ones(len(t), bool)
    for i in range(len(t)):
        m = np.abs(t - t[i]) <= window
        m[i] = False
        if m.sum() < min_neighbours:
            continue
        med = np.median(p[m])
        mad = 1.4826 * np.median(np.abs(p[m] - med))
        keep[i] = abs(p[i] - med) <= k * max(mad, floor)
    return keep


def screen(rows, k):
    out = []
    for d in sorted({r["date"] for r in rows}):
        z = [r for r in rows if r["date"] == d]
        keep = screen_mask([r["utc_seconds"] for r in z], [r["pred_m"] for r in z], k)
        out += [r for r, ok in zip(z, keep) if ok]
    return out


def score(rows, seed, replicates):
    """Arc-level metrics with the protocol's day-block bootstrap."""
    p = np.array([r["pred_m"] for r in rows])
    y = np.array([r["truth_m"] for r in rows])
    e = p - y
    labels = np.array([r["date"] for r in rows])
    days = sorted(set(labels))
    blocks = [e[labels == d] for d in days]
    rng = np.random.default_rng(seed)
    boot = [np.sqrt(np.mean(np.concatenate([blocks[i] for i in rng.integers(0, len(blocks), len(blocks))]) ** 2))
            for _ in range(replicates)]
    gaps = []
    for d in days:
        t = np.sort([r["utc_seconds"] for r in rows if r["date"] == d])
        gaps.append(float(np.max(np.diff(np.r_[0, t, 86400])) / 3600))
    return dict(n=int(len(e)), rmse_m=float(np.sqrt(np.mean(e ** 2))), mae_m=float(np.mean(np.abs(e))),
                bias_m=float(np.mean(e)), max_abs_error_m=float(np.max(np.abs(e))),
                correlation=float(np.corrcoef(p, y)[0, 1]),
                rmse_day_bootstrap_ci95_m=np.percentile(boot, [2.5, 97.5]).tolist(),
                days=len(days), min_arcs_per_day=int(min(len(b) for b in blocks)), largest_gap_h=max(gaps))
