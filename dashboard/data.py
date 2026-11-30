"""Data layer for both dashboards (static page and Streamlit). Every number is read from results/, followup/
or the code, and carries its source; nothing is typed in."""
from pathlib import Path
import json
import re
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from coastrh import __version__  # noqa: E402
from coastrh import posthoc as ph  # noqa: E402
from coastrh.protocol import CALIBRATION_DAY  # noqa: E402

REPO = "https://github.com/ayatfakhry/coast-rh"
PAGES = "https://ayatfakhry.github.io/coast-rh/"   # GitHub Pages address once Pages serves docs/
BANDS = {1: "L1", 2: "L2", 5: "L5"}


def load(name):
    return json.loads((ROOT / name).read_text())


def src(value, file, path):
    return {"value": value, "source": file, "path": path}


def version():
    return __version__


def arcs():
    """Compact arc table of the 15 s run: calibration day and evaluation days."""
    rows = [r for r in load("results/matched_levels.json") if r["sampling_s"] == 15]
    dates = sorted({r["date"] for r in rows})
    return dict(dates=dates, calibration_day=CALIBRATION_DAY.isoformat(),
                d=[dates.index(r["date"]) for r in rows], t=[r["utc_seconds"] for r in rows],
                f=[r["frequency"] for r in rows], rh=[r["RH_m"] for r in rows],
                pred=[r["pred_m"] for r in rows], truth=[r["truth_m"] for r in rows],
                source="results/matched_levels.json (sampling_s = 15)")


def headline():
    s, f = load("results/summary.json"), "results/summary.json"
    e, e30 = s["evaluation"]["15"], s["evaluation"]["30"]
    return dict(n=src(e["n"], f, "evaluation.15.n"), days=src(e["days"], f, "evaluation.15.days"),
                rmse=src(e["rmse_m"], f, "evaluation.15.rmse_m"), ci=src(e["rmse_day_bootstrap_ci95_m"], f, "evaluation.15.rmse_day_bootstrap_ci95_m"),
                mae=src(e["mae_m"], f, "evaluation.15.mae_m"), bias=src(e["bias_m"], f, "evaluation.15.bias_m"),
                corr=src(e["correlation"], f, "evaluation.15.correlation"),
                rmse30=src(e30["rmse_m"], f, "evaluation.30.rmse_m"), n30=src(e30["n"], f, "evaluation.30.n"),
                offset=src(s["calibration_offsets_m"]["15"], f, "calibration_offsets_m.15"),
                constant=src(e["constant_baseline"]["rmse_m"], f, "evaluation.15.constant_baseline.rmse_m"),
                previous=src(e["previous_day_gauge_baseline"]["rmse_m"], f, "evaluation.15.previous_day_gauge_baseline.rmse_m"),
                previous_days=src(e["previous_day_gauge_baseline"]["days"], f, "evaluation.15.previous_day_gauge_baseline.days"),
                bands=src({BANDS[int(k)]: v for k, v in e["by_frequency"].items()}, f, "evaluation.15.by_frequency"))


def days():
    s, f = load("results/summary.json"), "results/summary.json"
    out = [dict(date=x["date"], arcs=x["metrics"]["n"], rmse=x["metrics"].get("rmse_m"), bias=x["metrics"].get("bias_m"),
                gap=x["largest_gap_h"], qc=x["qc"]) for x in s["days"] if x["sampling_s"] == 15]
    return src(out, f, "days[sampling_s = 15]")


def qc_totals():
    s = load("results/summary.json")
    tot = {}
    for x in s["days"]:
        if x["sampling_s"] == 15 and x["date"] != CALIBRATION_DAY.isoformat():
            for k, v in x["qc"].items():
                tot[k] = tot.get(k, 0) + v
    return src(tot, "results/summary.json", "sum of days[sampling_s = 15, evaluation].qc")


def checks():
    s = load("results/summary.json")
    c = load("followup/comparator_summary.json")
    g = load("followup/geometry_sensitivity.json")
    p = load("results/parser_crosscheck.json")
    return dict(
        parser=src(dict(fields=p["finite_fields_compared"], max_diff=p["max_abs_difference_dbhz"],
                        missing=p["missing_value_disagreements"], version=p["version"]), "results/parser_crosscheck.json", "*"),
        spectral=src(dict(n=s["crosscheck"]["n"], max=s["crosscheck"]["max_abs_peak_difference_m"],
                          median=s["crosscheck"]["median_abs_peak_difference_m"], version=s["crosscheck"]["version"]),
                     "results/summary.json", "crosscheck"),
        native=src(dict(n=c["evaluation_arcs"], rmse=c["rmse_m"], mae=c["mae_m"], bias=c["bias_m"], corr=c["correlation"],
                        matched=c["matched_arcs"], med=c["matched_peak_abs_median_m"], p95=c["matched_peak_abs_p95_m"],
                        max=c["matched_peak_abs_max_m"], version=c["version"]), "followup/comparator_summary.json", "*"),
        geometry=src({k: dict(n=v["n"], rmse=v["rmse_m"]) for k, v in g.items()}, "followup/geometry_sensitivity.json", "*"),
    )


def posthoc():
    r = load("results/posthoc.json")
    f = "results/posthoc.json"
    return dict(frozen=src(r["frozen"], f, "frozen"), perfreq=src(r["per_frequency_offsets"], f, "per_frequency_offsets"),
                combined=src(r["combined"], f, "combined"), by_k=src(r["screening"]["by_k"], f, "screening.by_k"),
                params=dict(window=ph.SCREEN_WINDOW_S, floor=ph.SCREEN_FLOOR_M, min_neighbours=ph.SCREEN_MIN_NEIGHBOURS,
                            main_k=r["screening"]["main_k"]))


def limits():
    text = (ROOT / "README.md").read_text()
    block = text.split("## Limits", 1)[1].split("\n## ", 1)[0].strip()
    return [re.sub(r"\s+", " ", p).strip() for p in block.split("\n\n") if p.strip()]


def per_day_rmse(a):
    out = {}
    e = np.array(a["pred"]) - np.array(a["truth"])
    for i, dname in enumerate(a["dates"]):
        sel = np.array(a["d"]) == i
        out[dname] = float(np.sqrt(np.mean(e[sel] ** 2)))
    return out
