from pathlib import Path
import json, numpy as np, matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
O = ROOT / "results"
D = ROOT / "docs"
D.mkdir(exist_ok=True)
s = json.loads((O / "summary.json").read_text())
r = json.loads((O / "matched_levels.json").read_text())
rows = [v for v in r if v["date"] != "2021-01-15" and v["sampling_s"] == 15]
p = np.array([v["pred_m"] for v in rows])
y = np.array([v["truth_m"] for v in rows])
dates = sorted(set(v["date"] for v in rows))
plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.labelcolor": "#251f21",
        "text.color": "#251f21",
        "xtick.color": "#585254",
        "ytick.color": "#585254",
    }
)
fig, axes = plt.subplots(2, 1, figsize=(12, 7), gridspec_kw={"height_ratios": [2, 1]})
fig.subplots_adjust(hspace=0.5, bottom=0.12, top=0.86, left=0.08, right=0.98)
fig.suptitle(
    "Coast RH | GNSS signal reflections to coastal water levels",
    x=0.08,
    ha="left",
    fontsize=20,
    fontweight="bold",
)
fig.text(
    0.08,
    0.895,
    "SC02, Friday Harbor | 19 Jan-14 Feb 2021 | Offset fixed from 15 Jan only",
    fontsize=11,
    color="#585254",
)
for j, day in enumerate(dates):
    z = [v for v in rows if v["date"] == day]
    t = np.array([v["utc_seconds"] / 86400 + j for v in z])
    level = np.array([v["pred_m"] for v in z])
    truth = np.array([v["truth_m"] for v in z])
    order = np.argsort(t)
    axes[0].plot(
        t[order], truth[order], color="#251f21", lw=1.1, label="NOAA measured level" if j == 0 else None
    )
    axes[0].scatter(t, level, s=5, color="#4d8676", alpha=0.6, label="GPS reflectometry" if j == 0 else None)
axes[0].set(ylabel="Water level (m, MSL aligned)", xlim=(0, 27))
axes[0].legend(ncol=2, fontsize=9, loc="upper right")
axes[0].set_xticks([0, 7, 14, 21, 26], ["19 Jan", "26 Jan", "2 Feb", "9 Feb", "14 Feb"])
rm = []
counts = []
for day in dates:
    z = [v for v in rows if v["date"] == day]
    err = np.array([v["pred_m"] - v["truth_m"] for v in z])
    rm.append(np.sqrt(np.mean(err**2)))
    counts.append(len(z))
axes[1].bar(np.arange(27), rm, color="#73a89a")
axes[1].axhline(s["evaluation"]["15"]["rmse_m"], ls="--", color="#251f21", lw=1)
axes[1].set(ylabel="Daily RMSE (m)", xlabel="Evaluation day, no failed days omitted", xlim=(-0.6, 26.6))
axes[1].set_xticks([0, 7, 14, 21, 26], ["19 Jan", "26 Jan", "2 Feb", "9 Feb", "14 Feb"])
fig.text(
    0.08,
    0.025,
    "27 days | 2,811 accepted arcs | RMSE 0.175 m [0.166, 0.187] | One site/season, calibrated relative levels",
    fontsize=11,
)
fig.savefig(D / "evaluation.png", dpi=160)
plt.close(fig)
fig, ax = plt.subplots(1, 2, figsize=(11, 4.5))
fig.subplots_adjust(wspace=0.35, bottom=0.2, top=0.83)
fig.suptitle("Validation diagnostics | locked evaluation", fontsize=18)
ax[0].scatter(y, p, s=6, color="#4d8676", alpha=0.4)
ax[0].plot([-2.5, 2], [-2.5, 2], color="#251f21", lw=1)
ax[0].set(xlabel="NOAA level (m)", ylabel="GNSS-IR level (m)", title="One offset, no fitted scale")
ax[0].set_aspect("equal")
ax[1].hist(
    p - y,
    bins=np.arange(np.floor(np.min(p - y) * 10) / 10 - 0.05, np.ceil(np.max(p - y) * 10) / 10 + 0.1, 0.04),
    color="#73a89a",
)
ax[1].axvline(0, color="#251f21", lw=1)
ax[1].set(xlabel="GNSS-IR minus NOAA (m)", ylabel="Accepted arcs", title="Residuals include frequency biases")
fig.text(
    0.08,
    0.045,
    "MAE 0.133 m | Bias -0.039 m | Correlation 0.979 | No gauge-based outlier removal",
    fontsize=11,
)
fig.savefig(D / "diagnostics.png", dpi=160)
plt.close(fig)
