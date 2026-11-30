"""Dashboards: numbers from the result files, nothing hard-coded, static page in sync, browser screening = Python."""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "dashboard"))
sys.path.insert(0, str(ROOT / "src"))
import build  # noqa: E402
import data  # noqa: E402

from coastrh import posthoc as ph  # noqa: E402

SOURCES = [ROOT / "dashboard" / f for f in ("app.py", "data.py", "build.py", "app.js", "screen.js", "template.html")]


def test_values_come_from_the_files():
    s = json.loads((ROOT / "results/summary.json").read_text())
    h = data.headline()
    assert h["rmse"]["value"] == s["evaluation"]["15"]["rmse_m"] and h["n"]["value"] == s["evaluation"]["15"]["n"]
    assert h["ci"]["value"] == s["evaluation"]["15"]["rmse_day_bootstrap_ci95_m"]
    a = data.arcs()
    rows = [r for r in json.loads((ROOT / "results/matched_levels.json").read_text()) if r["sampling_s"] == 15]
    assert a["pred"] == [r["pred_m"] for r in rows] and a["truth"] == [r["truth_m"] for r in rows]
    c = json.loads((ROOT / "followup/comparator_summary.json").read_text())
    assert data.checks()["native"]["value"]["rmse"] == c["rmse_m"]
    p = json.loads((ROOT / "results/posthoc.json").read_text())
    assert data.posthoc()["by_k"]["value"] == p["screening"]["by_k"]
    q = data.qc_totals()["value"]
    assert q["accepted"] == s["evaluation"]["15"]["n"]
    assert q["tracks"] - q["too_short"] - q["span"] - q["duration"] - q["spectral_qc"] == q["accepted"]


def test_no_result_numbers_hard_coded():
    s = json.loads((ROOT / "results/summary.json").read_text())
    p = json.loads((ROOT / "results/posthoc.json").read_text())
    c = json.loads((ROOT / "followup/comparator_summary.json").read_text())
    vals = []
    for e in s["evaluation"].values():
        vals += [e["rmse_m"], e["mae_m"], e["bias_m"], e["correlation"], *e["rmse_day_bootstrap_ci95_m"]]
        vals += [v["rmse_m"] for v in e["by_frequency"].values()] + [v["bias_m"] for v in e["by_frequency"].values()]
    for v in [p["per_frequency_offsets"], p["combined"], *p["screening"]["by_k"].values()]:
        vals += [v["rmse_m"], v["max_abs_error_m"], v["bias_m"]]
    vals += [c["rmse_m"], c["mae_m"]]
    nums = {f"{v:.3f}" for v in vals} | {f"{abs(v):.3f}" for v in vals}
    nums |= {f"{s['evaluation']['15']['n']:,}", str(s["evaluation"]["15"]["n"]), f"{c['evaluation_arcs']:,}", str(c["evaluation_arcs"])}
    for path in SOURCES:
        text = path.read_text()
        found = [n for n in nums if re.search(rf"(?<![\d.,]){re.escape(n)}(?![\d])", text)]
        assert not found, f"{path.name} contains result numbers {found}"


def test_static_page_in_sync(tmp_path):
    assert build.build(tmp_path / "i.html").read_text() == (ROOT / "docs/index.html").read_text(), \
        "docs/index.html is stale: run python scripts/dashboard.py"


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_browser_refinements_match_python(tmp_path):
    a, P = data.arcs(), data.posthoc()["params"]
    rows = [r for r in json.loads((ROOT / "results/matched_levels.json").read_text()) if r["sampling_s"] == 15]
    cal = [r for r in rows if r["date"] == a["calibration_day"]]
    ev = [r for r in rows if r["date"] != a["calibration_day"]]
    ev_f = ph.with_offsets(ev, ph.frequency_offsets(cal))
    cases = [(False, None), (False, 3.0), (True, None), (True, 3.0), (False, 2.0), (True, 4.5)]
    script = tmp_path / "s.js"
    (tmp_path / "a.json").write_text(json.dumps(a))
    script.write_text(f"const S = require({json.dumps(str(ROOT / 'dashboard/screen.js'))});\n"
                      f"const A = require({json.dumps(str(tmp_path / 'a.json'))});\n"
                      f"const P = {json.dumps(P)};\n"
                      f"console.log(JSON.stringify({{offs: S.frequencyOffsets(A), runs: {json.dumps(cases)}.map(c => {{"
                      f"const r = S.evaluate(A, {{perBand: c[0], k: c[1]}}, P); return [r.n, r.rmse, r.max]; }})}}));")
    js = json.loads(subprocess.check_output(["node", str(script)]))
    for f, v in ph.frequency_offsets(cal).items():
        assert js["offs"][str(f)] == pytest.approx(v, abs=1e-12)
    for (per, k), (n, rmse, mx) in zip(cases, js["runs"]):
        z = ev_f if per else ev
        z = ph.screen(z, k) if k is not None else z
        sc = ph.score(z, 0, 1)
        assert n == sc["n"] and rmse == pytest.approx(sc["rmse_m"], abs=1e-12) and mx == pytest.approx(sc["max_abs_error_m"], abs=1e-12), (per, k)


def test_streamlit_app_runs():
    t = pytest.importorskip("streamlit.testing.v1")
    at = t.AppTest.from_file(str(ROOT / "dashboard/app.py"), default_timeout=300).run()
    assert not at.exception
    s = json.loads((ROOT / "results/summary.json").read_text())
    assert at.metric[0].value == f"{s['evaluation']['15']['rmse_m']:.3f} m"
    p = json.loads((ROOT / "results/posthoc.json").read_text())["combined"]
    at.checkbox[0].check().run()
    at.checkbox[1].check().run()
    assert at.metric[4].value == f"{p['rmse_m']:.3f} m" and at.metric[5].value.startswith(f"{p['n']:,} of")
