from pathlib import Path
from datetime import date, timedelta
from concurrent.futures import ThreadPoolExecutor
import sys, json, urllib.request, subprocess, hashlib, numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import coastrh.core as c
from coastrh.protocol import gauge_levels

B = ROOT / "followup"
D = ROOT / "data"
days = [date(2021, 1, 15)] + [date(2021, 1, 19) + timedelta(days=i) for i in range(27)]
needed = sorted(
    {
        d + timedelta(days=offset)
        for d in days
        for offset in [-1, 1]
        if not (D / f"{d+timedelta(days=offset):%Y%m%d}.sp3").exists()
    }
)


def fetch(day):
    week, dow = divmod((day - date(1980, 1, 6)).days, 7)
    u = f"https://garner.ucsd.edu/pub/products/{week}/igs{week}{dow}.sp3.Z"
    p = B / f"{day:%Y%m%d}.sp3.Z"
    if not p.exists():
        p.write_bytes(urllib.request.urlopen(u, timeout=30).read())
    out = p.with_suffix("")
    out.write_bytes(subprocess.check_output(["gzip", "-dc", str(p)]))
    return dict(
        date=str(day), url=u, path=str(p.relative_to(ROOT)), sha256=hashlib.sha256(p.read_bytes()).hexdigest()
    )


with ThreadPoolExecutor(max_workers=3) as pool:
    manifest = list(pool.map(fetch, needed))
(B / "orbit_padding_manifest.json").write_text(json.dumps(manifest, indent=2))


def orbit(day):
    path = D / f"{day:%Y%m%d}.sp3"
    path = path if path.exists() else B / f"{day:%Y%m%d}.sp3"
    return c.read_sp3(path.read_bytes())[0]


original_cubic = c.CubicSpline


class CorrectedInterpolator:
    def __init__(self, x, y):
        self.interpolator = original_cubic(x, y)

    def __call__(self, t):
        # Iterate light time and rotate transmission coordinates into receive frame.
        sat = self.interpolator(t - 0.07)
        tau = np.linalg.norm(sat - current_rx, axis=1) / 299792458.0
        for _ in range(2):
            sat = self.interpolator(t - tau)
            theta = -7.2921151467e-5 * tau
            xx = sat[:, 0] * np.cos(theta) - sat[:, 1] * np.sin(theta)
            yy = sat[:, 0] * np.sin(theta) + sat[:, 1] * np.cos(theta)
            sat = np.column_stack([xx, yy, sat[:, 2]])
            tau = np.linalg.norm(sat - current_rx, axis=1) / 299792458.0
        return sat


results = {}
levels = []
for variant in ["padded", "padded_lighttime_rotation"]:
    offset = None
    errors = []
    pred = []
    truths = []
    count = 0
    calcount = 0
    c.CubicSpline = CorrectedInterpolator if "lighttime" in variant else original_cubic
    for day in days:
        current_rx, obs, meta = c.parse_rinex2((D / f"{day:%Y%m%d}.rinex.Z").read_bytes())
        parts = [orbit(day + timedelta(days=k)) for k in [-1, 0, 1]]
        merged = {}
        for sat in parts[1]:
            z = []
            for k, p in zip([-1, 0, 1], parts):
                if sat not in p:
                    continue
                a = p[sat].copy()
                a[:, 0] += k * 86400
                z.extend(a)
            a = np.array(z)
            a = a[np.argsort(a[:, 0])]
            _, ix = np.unique(a[:, 0], return_index=True)
            merged[sat] = a[ix]
        arcs, qc = c.retrieve(current_rx, obs, merged, 15)
        # v0.3.0: same verified-only gauge filter as scripts/evaluate.py (v0.2.0 read every row).
        tx, y = gauge_levels((D / f"{day:%Y%m%d}.noaa.json").read_text())
        t = c.utc_seconds(arcs[:, 0])
        m = (t >= tx[0]) & (t <= tx[-1])
        arcs = arcs[m]
        t = t[m]
        truth = np.interp(t, tx, y)
        raw = -arcs[:, 1]
        if day == date(2021, 1, 15):
            offset = c.calibrate(raw, truth)
            calcount = len(arcs)
        else:
            pred.extend(raw + offset)
            truths.extend(truth)
            count += len(arcs)
            for i, r in enumerate(arcs):
                levels.append(
                    dict(
                        variant=variant,
                        date=str(day),
                        time_s=float(t[i]),
                        PRN=int(r[4]),
                        frequency=int(r[2]),
                        RH_m=float(r[1]),
                    )
                )
    e = np.array(pred) - truths
    results[variant] = dict(
        n=count,
        calibration_arcs=calcount,
        offset_m=float(offset),
        rmse_m=float(np.sqrt(np.mean(e**2))),
        mae_m=float(np.mean(np.abs(e))),
        bias_m=float(np.mean(e)),
        correlation=float(np.corrcoef(pred, truths)[0, 1]),
    )
c.CubicSpline = original_cubic
(B / "geometry_sensitivity.json").write_text(json.dumps(results, indent=2))
(B / "geometry_levels.json").write_text(json.dumps(levels, indent=2))
print(json.dumps(results, indent=2))
