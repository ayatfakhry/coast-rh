"""Independent RINEX field/time check against georinex, not positioning."""

from pathlib import Path
import sys, json, numpy as np, hatanaka, georinex as gr

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from coastrh.core import parse_rinex2

payload = (ROOT / "data/20210115.rinex.Z").read_bytes()
path = ROOT / "data/calibration_uncompressed.21o"
path.write_bytes(hatanaka.decompress(payload))
rx, obs, meta = parse_rinex2(payload)
g = gr.load(path, use="G", meas=["S1", "S2", "S5"], fast=True)
comparisons = 0
maxdiff = 0
missing = 0
for sat, rows in obs.items():
    for row in rows[::37]:
        t = np.datetime64("2021-01-15T00:00:00") + np.timedelta64(int(row[0]), "s")
        for col, sig in enumerate(["S1", "S2", "S5"], 1):
            v = float(g[sig].sel(time=t, sv=sat))
            ours = row[col]
            if np.isfinite(v) and np.isfinite(ours):
                maxdiff = max(maxdiff, abs(v - ours))
                comparisons += 1
            elif np.isnan(v) != np.isnan(ours):
                missing += 1
result = dict(
    comparator="georinex",
    version=gr.__version__,
    scope="GPS S1/S2/S5 values and exact epoch lookup; deterministic every 37th sample for each satellite on calibration day",
    finite_fields_compared=comparisons,
    max_abs_difference_dbhz=maxdiff,
    missing_value_disagreements=missing,
    receiver_xyz_difference_m=(rx - np.array(g.position)).tolist(),
)
(ROOT / "results/parser_crosscheck.json").write_text(json.dumps(result, indent=2))
print(json.dumps(result, indent=2))
assert maxdiff < 1e-9 and missing == 0
