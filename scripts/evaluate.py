from pathlib import Path
import sys, json
from datetime import timedelta
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from coastrh.core import parse_rinex2, read_sp3, retrieve, utc_seconds, calibrate, WAVELENGTHS
from coastrh.protocol import CALIBRATION_DAY, PROCESSED_DAYS, BOOTSTRAP_REPLICATES, BOOTSTRAP_SEED, gauge_levels

D = ROOT / "data"
OUT = ROOT / "results"
OUT.mkdir(exist_ok=True)


def gauge(day):
    # Only verified, finite measured levels. NOAA flags retained in raw source.
    return gauge_levels((D / f"{day:%Y%m%d}.noaa.json").read_text())


def metrics(pred, truth):
    err = pred - truth
    return dict(
        n=len(err),
        rmse_m=float(np.sqrt(np.mean(err**2))),
        mae_m=float(np.mean(np.abs(err))),
        bias_m=float(np.mean(err)),
        correlation=(
            float(np.corrcoef(pred, truth)[0, 1]) if np.std(pred) > 1e-12 and np.std(truth) > 1e-12 else None
        ),
    )


def main():
    records = []
    status = []
    cross = []
    calibration = {}
    calmean = None
    for day in PROCESSED_DAYS:
        stamp = day.strftime("%Y%m%d")
        tx, y = gauge(day)
        rx, obs, meta = parse_rinex2((D / f"{stamp}.rinex.Z").read_bytes())
        orb, orbdate = read_sp3((D / f"{stamp}.sp3").read_bytes())
        if meta["date"][:10] != day.isoformat() or orbdate.date() != day:
            raise ValueError("Date mismatch")
        if meta["interval"] != 15:
            raise ValueError("Unexpected sampling rate")
        for dec in [15, 30]:
            capture = [] if dec == 15 and day == CALIBRATION_DAY else None
            arcs, qc = retrieve(rx, obs, orb, dec, capture)
            np.savetxt(
                OUT / f"arcs_{stamp}_{dec}s.csv",
                arcs,
                delimiter=",",
                header="GPS_seconds,RH_m,frequency,amplitude_peak_noise,PRN,azimuth,n,duration_s",
            )
            seconds = utc_seconds(arcs[:, 0])
            mask = (seconds >= tx[0]) & (seconds <= tx[-1])
            arcs = arcs[mask]
            seconds = seconds[mask]
            truth = np.interp(seconds, tx, y)
            raw = -arcs[:, 1]
            if day == CALIBRATION_DAY:
                calibration[dec] = calibrate(raw, truth)
                calmean = float(np.mean(y))
            pred = raw + calibration[dec]
            m = metrics(pred, truth) if len(arcs) > 2 else {"n": len(arcs)}
            status.append(
                dict(
                    date=day.isoformat(),
                    sampling_s=dec,
                    gauge_samples=len(y),
                    qc=qc,
                    metrics=m,
                    coverage_start_utc_h=float(min(seconds) / 3600),
                    coverage_end_utc_h=float(max(seconds) / 3600),
                    largest_gap_h=float(np.max(np.diff(np.r_[0, np.sort(seconds), 86400])) / 3600),
                )
            )
            prev = day - timedelta(days=1)
            prevpath = D / f"{prev:%Y%m%d}.noaa.json"
            # Day19 follows exploratory day18, not part of evaluation download.
            previous = None
            if prevpath.exists():
                pt, py = gauge(prev)
                previous = np.interp(seconds, pt, py)
            for i, r in enumerate(arcs):
                records.append(
                    dict(
                        date=day.isoformat(),
                        sampling_s=dec,
                        utc_seconds=float(seconds[i]),
                        frequency=int(r[2]),
                        RH_m=float(r[1]),
                        pred_m=float(pred[i]),
                        truth_m=float(truth[i]),
                        constant_baseline_m=calmean,
                        previous_day_baseline_m=None if previous is None else float(previous[i]),
                    )
                )
            if capture is not None:
                from gnssrefl.gps import strip_compute

                for el, res, f, h in capture:
                    rh, *_ = strip_compute(
                        el.copy(), res.copy(), WAVELENGTHS[f] / 2, 12, 0.01, 3, lsp_method="scipy"
                    )
                    cross.append(
                        dict(
                            frequency=f,
                            our_RH_m=float(h),
                            gnssrefl_RH_m=float(rh),
                            difference_m=float(h - rh),
                        )
                    )
    summary = {
        "calibration_offsets_m": calibration,
        "days": status,
        "evaluation": {},
        "crosscheck": {
            "package": "gnssrefl",
            "version": "4.3.1",
            "scope": "Identical accepted calibration-day arcs; spectral peak only, SciPy mode. Not independent end-to-end validation.",
            "n": len(cross),
            "max_abs_peak_difference_m": max(abs(r["difference_m"]) for r in cross),
            "median_abs_peak_difference_m": float(np.median([abs(r["difference_m"]) for r in cross])),
        },
    }
    rng = np.random.default_rng(BOOTSTRAP_SEED)
    for dec in [15, 30]:
        rows = [r for r in records if r["sampling_s"] == dec and r["date"] != CALIBRATION_DAY.isoformat()]
        p = np.array([r["pred_m"] for r in rows])
        y = np.array([r["truth_m"] for r in rows])
        m = metrics(p, y)
        days = sorted(set(r["date"] for r in rows))
        err = p - y
        labels = np.array([r["date"] for r in rows])
        blocks = [err[labels == d] for d in days]
        samples = []
        for _ in range(BOOTSTRAP_REPLICATES):
            e = np.concatenate([blocks[i] for i in rng.integers(0, len(blocks), len(blocks))])
            samples.append(np.sqrt(np.mean(e**2)))
        m.update(
            rmse_day_bootstrap_ci95_m=np.percentile(samples, [2.5, 97.5]).tolist(),
            days=len(days),
            constant_baseline=metrics(np.array([r["constant_baseline_m"] for r in rows]), y),
        )
        valid = [r for r in rows if r["previous_day_baseline_m"] is not None]
        m["previous_day_gauge_baseline"] = metrics(
            np.array([r["previous_day_baseline_m"] for r in valid]), np.array([r["truth_m"] for r in valid])
        )
        m["previous_day_gauge_baseline"]["days"] = len(set(r["date"] for r in valid))
        m["by_frequency"] = {
            str(f): metrics(
                np.array([r["pred_m"] for r in rows if r["frequency"] == f]),
                np.array([r["truth_m"] for r in rows if r["frequency"] == f]),
            )
            for f in [1, 2, 5]
        }
        summary["evaluation"][str(dec)] = m
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False))
    (OUT / "crosscheck.json").write_text(json.dumps(cross, indent=2))
    (OUT / "matched_levels.json").write_text(json.dumps(records, indent=2))
    print(json.dumps({k: v for k, v in summary.items() if k != "days"}, indent=2))


if __name__ == "__main__":
    main()
