from pathlib import Path
from datetime import date, timedelta
import json, numpy as np

ROOT = Path(__file__).resolve().parents[1]
import sys  # noqa: E402

sys.path.insert(0, str(ROOT / "src"))
from coastrh.protocol import gauge_levels  # noqa: E402
B = ROOT / "followup"
original = json.loads((ROOT / "results/matched_levels.json").read_text())
records = []
for day in [date(2021, 1, 15)] + [date(2021, 1, 19) + timedelta(days=i) for i in range(27)]:
    a = np.loadtxt(
        B / f"gnssrefl_run_all_s2/2021/results/sc02/{day.timetuple().tm_yday:03d}.txt", comments="%"
    ).reshape(-1, 17)
    # v0.3.0: same verified-only gauge filter as scripts/evaluate.py (v0.2.0 read every row).
    tx, y = gauge_levels((ROOT / f"data/{day:%Y%m%d}.noaa.json").read_text())
    for r in a:
        # Despite legacy UTCtime label, gnssrefl SNR uses GPS seconds; its MJD also
        # represents those GPS epoch seconds. Apply the same explicit conversion.
        t = r[4] * 3600 - 18
        if t < tx[0] or t > tx[-1]:
            continue
        records.append(
            dict(
                date=day.isoformat(),
                time_s=t,
                RH_m=r[2],
                PRN=int(r[3]),
                frequency=2 if int(r[10]) == 20 else int(r[10]),
                truth_m=float(np.interp(t, tx, y)),
            )
        )
cal = [r for r in records if r["date"] == "2021-01-15"]
offset = np.mean([r["truth_m"] + r["RH_m"] for r in cal])
ev = [r for r in records if r["date"] != "2021-01-15"]
err = np.array([-r["RH_m"] + offset - r["truth_m"] for r in ev])
p = np.array([-r["RH_m"] + offset for r in ev])
y = np.array([r["truth_m"] for r in ev])
matched = []
for day in sorted(set(r["date"] for r in ev)):
    arcs = np.loadtxt(ROOT / f'results/arcs_{day.replace("-","")}_15s.csv', delimiter=",")
    for r in [r for r in ev if r["date"] == day]:
        z = arcs[(arcs[:, 2] == r["frequency"]) & (arcs[:, 4] == r["PRN"])]
        delta = np.abs(z[:, 0] - 18 - r["time_s"])
        if len(z) and min(delta) <= 600:
            i = np.argmin(delta)
            matched.append(
                dict(
                    date=day,
                    PRN=r["PRN"],
                    frequency=r["frequency"],
                    time_difference_s=float(delta[i]),
                    RH_difference_m=float(z[i, 1] - r["RH_m"]),
                )
            )
summary = dict(
    package="gnssrefl",
    version="4.3.1",
    scope="Raw RINEX through native parser, SP3 geometry, arc selection, detrending and retrieval; software-specific QC differs; not certification",
    calibration_arcs=len(cal),
    offset_m=float(offset),
    evaluation_arcs=len(ev),
    days=len(set(r["date"] for r in ev)),
    rmse_m=float(np.sqrt(np.mean(err**2))),
    mae_m=float(np.mean(np.abs(err))),
    bias_m=float(np.mean(err)),
    correlation=float(np.corrcoef(p, y)[0, 1]),
    matched_arcs=len(matched),
    matched_peak_abs_median_m=float(np.median([abs(r["RH_difference_m"]) for r in matched])),
    matched_peak_abs_p95_m=float(np.percentile([abs(r["RH_difference_m"]) for r in matched], 95)),
    matched_peak_abs_max_m=float(max(abs(r["RH_difference_m"]) for r in matched)),
)
(B / "comparator_summary.json").write_text(json.dumps(summary, indent=2))
(B / "comparator_matched_arcs.json").write_text(json.dumps(matched, indent=2))
(B / "comparator_levels.json").write_text(json.dumps(records, indent=2))
print(json.dumps(summary, indent=2))
