from pathlib import Path
import json, numpy as np, matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

R = Path(__file__).resolve().parents[1]
B = R / "followup"
s = json.loads((B / "comparator_summary.json").read_text())
g = json.loads((B / "geometry_sensitivity.json").read_text())
f = json.loads((R / "results/summary.json").read_text())["evaluation"]["15"]
fig, ax = plt.subplots(figsize=(10, 4.8))
fig.subplots_adjust(top=0.77, bottom=0.23, left=0.12, right=0.96)
labels = [
    "Frozen v0.1",
    "Padded orbits",
    "Padded + transmit\ntime / Earth rotation",
    "gnssrefl native\nfull pipeline",
]
values = [f["rmse_m"], g["padded"]["rmse_m"], g["padded_lighttime_rotation"]["rmse_m"], s["rmse_m"]]
ax.bar(np.arange(4), values, color=["#73a89a", "#a4bdb5", "#a4bdb5", "#585254"], width=0.6)
ax.set_ylim(0, 0.23)
ax.set_ylabel("RMSE against NOAA (m)")
ax.set_xticks(range(4), labels, fontsize=10)
for i, v in enumerate(values):
    ax.text(i, v + 0.008, f"{v:.5f}", ha="center", fontsize=12, fontweight="bold")
for name in ["top", "right"]:
    ax.spines[name].set_visible(False)
fig.suptitle("Coast RH | Post-hoc technical cross-checks", x=0.12, ha="left", fontsize=20, fontweight="bold")
fig.text(
    0.12,
    0.82,
    "Same 27 dates and day-one calibration; accepted-arc sets are not identical.",
    fontsize=11,
    color="#585254",
)
fig.text(
    0.12,
    0.055,
    "Software agreement and geometry sensitivity, not a new held-out result or certification.",
    fontsize=10,
    color="#585254",
)
fig.savefig(R / "docs/hardening.png", dpi=160)
print("Native frequency rows", len(json.loads((B / "comparator_levels.json").read_text())))
