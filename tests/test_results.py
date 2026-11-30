"""Every number the README reports must come from the stored results, and the frozen files must be untouched."""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
README = (ROOT / "README.md").read_text()
S = json.loads((ROOT / "results/summary.json").read_text())
ROWS = json.loads((ROOT / "results/matched_levels.json").read_text())


def m(v, d=3):
    return f"{v:.{d}f}"


def test_frozen_files_match_the_recorded_hashes():
    rec = json.loads((ROOT / "followup/frozen_output_integrity.json").read_text())
    for path, v in rec.items():
        assert hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == v["v0_1_commit_sha256"], path


def test_headline_recomputes_from_the_matched_arcs():
    from coastrh.protocol import BOOTSTRAP_REPLICATES, BOOTSTRAP_SEED
    rng = np.random.default_rng(BOOTSTRAP_SEED)
    for dec in ("15", "30"):
        z = [r for r in ROWS if r["sampling_s"] == int(dec) and r["date"] != "2021-01-15"]
        e = np.array([r["pred_m"] - r["truth_m"] for r in z])
        ev = S["evaluation"][dec]
        assert len(z) == ev["n"] and abs(np.sqrt(np.mean(e ** 2)) - ev["rmse_m"]) < 1e-12
        labels = np.array([r["date"] for r in z])
        blocks = [e[labels == d] for d in sorted(set(labels))]
        boot = [np.sqrt(np.mean(np.concatenate([blocks[i] for i in rng.integers(0, len(blocks), len(blocks))]) ** 2))
                for _ in range(BOOTSTRAP_REPLICATES)]
        assert np.allclose(np.percentile(boot, [2.5, 97.5]), ev["rmse_day_bootstrap_ci95_m"], atol=1e-12)


def test_readme_result_table():
    e, e30 = S["evaluation"]["15"], S["evaluation"]["30"]
    lo, hi = e["rmse_day_bootstrap_ci95_m"]
    for s in (f"| Days processed | {e['days']} of 27 |", f"| Accepted GPS reflection arcs | {e['n']:,} |",
              f"**{m(e['rmse_m'])} m**", f"| {m(lo)} to {m(hi)} m |", f"| MAE | {m(e['mae_m'])} m |",
              f"| {m(e['bias_m'])} m |", f"| Correlation | {m(e['correlation'])} |",
              f"| {m(e30['rmse_m'])} m RMSE, {e30['n']:,} arcs |",
              f"({m(e['constant_baseline']['rmse_m'])} m RMSE)",
              f"gives {m(e['previous_day_gauge_baseline']['rmse_m'])} m RMSE over {e['previous_day_gauge_baseline']['days']} days"):
        assert s in README, s


def test_readme_limits_and_failure_case():
    ev = [r for r in ROWS if r["sampling_s"] == 15 and r["date"] != "2021-01-15"]
    err = np.array([r["pred_m"] - r["truth_m"] for r in ev])
    assert f"largest accepted error is {m(np.abs(err).max())} m" in README
    daily = {}
    for r in ev:
        daily.setdefault(r["date"], []).append(r["pred_m"] - r["truth_m"])
    d = [np.sqrt(np.mean(np.square(v))) for v in daily.values()]
    assert f"Daily RMSE ranges from {m(min(d))} to {m(max(d))} m" in README
    gap = max(x["largest_gap_h"] for x in S["days"] if x["sampling_s"] == 15 and x["date"] != "2021-01-15")
    assert f"largest gap between retrievals is {gap:.2f} hours" in README


def test_readme_crosschecks():
    c = json.loads((ROOT / "followup/comparator_summary.json").read_text())
    p = json.loads((ROOT / "results/parser_crosscheck.json").read_text())
    x = S["crosscheck"]
    assert f"all {p['finite_fields_compared']:,} compared fields" in README and p["missing_value_disagreements"] == 0
    assert f"same {x['n']} arcs" in README and f"largest {x['max_abs_peak_difference_m']:.4f} m" in README
    assert x["median_abs_peak_difference_m"] < 1e-12
    assert f"gives {m(c['rmse_m'])} m RMSE on {c['evaluation_arcs']:,} arcs" in README
    assert f"median arc-level difference of {m(c['matched_peak_abs_median_m'])} m" in README


def test_posthoc_is_reproducible_and_matches_readme():
    import posthoc
    fresh = posthoc.build()
    stored = json.loads((ROOT / "results/posthoc.json").read_text())
    assert json.loads(json.dumps(fresh)) == stored
    assert stored["frozen"]["rmse_m"] == S["evaluation"]["15"]["rmse_m"]
    for label, v in (("Frozen: one pooled offset", stored["frozen"]),
                     ("One offset per GPS band, still from 15 January only", stored["per_frequency_offsets"]),
                     ("Per-band offsets and robust screening (k = 3)", stored["combined"])):
        lo, hi = v["rmse_day_bootstrap_ci95_m"]
        row = f"| {label} | {v['n']:,} | {m(v['rmse_m'])} | {m(lo)} to {m(hi)} | {m(v['max_abs_error_m'])} |"
        assert row in README, row
    removed = 1 - stored["combined"]["n"] / stored["frozen"]["n"]
    assert f"removes {round(100 * removed)}% of the arcs" in README and stored["combined"]["max_abs_error_m"] < 0.5
    b = S["evaluation"]["15"]["by_frequency"]
    assert f"L1 band reads {m(-b['1']['bias_m'])} m low" in README
    assert max(abs(b["2"]["bias_m"]), abs(b["5"]["bias_m"])) < 0.025


def test_provenance_times():
    man = json.loads((ROOT / "results/source_manifest.json").read_text())
    first = min(r["checked_at"] for r in man)
    assert first.startswith("2026-11-30T22:55:28") and "22:55:28 UTC" in README
    assert all(r["status"] == "ok" for r in man) and len(man) == 84
