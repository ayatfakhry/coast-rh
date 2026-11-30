"""Draw docs/social-card.png (1200 x 627), the preview image LinkedIn and other sites show for the dashboard link.
Every number on it is read from results/."""
from pathlib import Path
import json

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
INK, DEPTH, SHOAL, MAGENTA, PAPER = "#1c2a35", "#2c6e96", "#d3e6ee", "#a8336f", "#f6f8f7"


def main(out=ROOT / "docs/social-card.png"):
    s = json.loads((ROOT / "results/summary.json").read_text())["evaluation"]["15"]
    rows = [r for r in json.loads((ROOT / "results/matched_levels.json").read_text()) if r["sampling_s"] == 15 and r["date"] != "2021-01-15"]
    days = sorted({r["date"] for r in rows})[:7]
    fig = plt.figure(figsize=(12, 6.27), dpi=100, facecolor=PAPER)
    fig.text(0.05, 0.86, "Reading the tide from reflected GPS signals", fontsize=30, fontweight="bold", color=INK, family="DejaVu Serif")
    lo, hi = s["rmse_day_bootstrap_ci95_m"]
    fig.text(0.05, 0.78, f"Friday Harbor, 27 days, {s['n']:,} reflection arcs: {s['rmse_m']:.3f} m RMSE against NOAA's tide gauge "
             f"(95%: {lo:.3f} to {hi:.3f} m)", fontsize=15, color="#4b5a66")
    ax = fig.add_axes([0.05, 0.12, 0.9, 0.58], facecolor="white")
    for j, d in enumerate(days):
        z = sorted([r for r in rows if r["date"] == d], key=lambda r: r["utc_seconds"])
        t = np.array([r["utc_seconds"] / 86400 + j for r in z])
        ax.fill_between(t, -2.6, [r["truth_m"] for r in z], color=SHOAL, lw=0)
        ax.plot(t, [r["truth_m"] for r in z], color=INK, lw=1)
        e = np.array([r["pred_m"] - r["truth_m"] for r in z])
        p = np.array([r["pred_m"] for r in z])
        ax.scatter(t[np.abs(e) <= 0.5], p[np.abs(e) <= 0.5], s=9, color=DEPTH, zorder=3)
        ax.scatter(t[np.abs(e) > 0.5], p[np.abs(e) > 0.5], s=30, facecolors="none", edgecolors=MAGENTA, zorder=3)
    ax.set(xlim=(0, len(days)), ylim=(-2.6, 2.0))
    ax.set_xticks([j + 0.5 for j in range(len(days))], [d[5:] for d in days], color="#6c7a85")
    ax.tick_params(colors="#6c7a85", length=0)
    ax.set_ylabel("water level (m)", color="#6c7a85")
    for side in ax.spines.values():
        side.set_color("#dce4e8")
    fig.text(0.05, 0.035, "Shaded: NOAA measured level. Dots: one GPS reflection arc each (first week shown). Open-source, reproducible.",
             fontsize=11, color="#6c7a85")
    fig.savefig(out, facecolor=PAPER)
    return out


if __name__ == "__main__":
    print("wrote", main())
