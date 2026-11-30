"""Offline integrity and frozen-output checks, no source retrieval."""

from pathlib import Path
import json, hashlib, numpy as np

R = Path(__file__).resolve().parents[1]
manifest = json.loads((R / "data/manifest.json").read_text())
assert len(manifest) == 84
for row in manifest:
    p = R / row["path"]
    assert p.exists() and hashlib.sha256(p.read_bytes()).hexdigest() == row["sha256"]
s = json.loads((R / "results/summary.json").read_text())
rows = json.loads((R / "results/matched_levels.json").read_text())
for dec in [15, 30]:
    z = [r for r in rows if r["sampling_s"] == dec and r["date"] != "2021-01-15"]
    err = np.array([r["pred_m"] - r["truth_m"] for r in z])
    assert len(set(r["date"] for r in z)) == 27
    assert abs(np.sqrt(np.mean(err**2)) - s["evaluation"][str(dec)]["rmse_m"]) < 1e-12
    assert all("2021-01-19" <= r["date"] <= "2021-02-14" for r in z)
    assert all(abs(r["pred_m"] - (-r["RH_m"] + s["calibration_offsets_m"][str(dec)])) < 1e-12 for r in z)
print("PASS: 84 source checksums; 27 dates; sample counts; RMSE recomputation; fixed calibration offsets")
