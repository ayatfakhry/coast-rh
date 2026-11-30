# Changelog

## 0.3.0, public release candidate
- Dashboard rebuilt: `docs/index.html` (single self-contained page, offline and GitHub Pages ready, with a social
  preview card) and `dashboard/app.py` (Streamlit). Every number is read from the result files; tests check that
  nothing is typed in, that the page is in sync, and that the in-browser refinement code matches Python.
- Post-hoc, gauge-free refinements on the stored arcs (`scripts/posthoc.py`, `results/posthoc.json`): one offset per
  GPS band (still from 15 January only) and robust screening. Reported separately; the frozen headline is unchanged.
- Tests for every number in the README, the frozen-file hashes, the bootstrap and the provenance times.
- `src/coastrh/protocol.py`: the fixed periods, bootstrap settings and NOAA reader in one place, used by every script.
  The follow-up scripts now use the same verified-only gauge filter as the evaluation (they read every row before;
  with all 2021 values verified this changes nothing, but they were not re-run here).
- Code formatted (black; the syntax tree of every file was checked to be unchanged before other edits) and unused
  imports removed. A text-matching test was replaced by behavioural ones.
- CI on Python 3.10 to 3.12 with Node for the dashboard check.

## 0.2.0, private hardening review
- Post-hoc raw-to-result gnssrefl comparison on the full declared period.
- Adjacent-day orbit padding and transmit-time/Earth-rotation sensitivity.
- Preserved frozen protocol and evaluation outputs, checked against original commit hashes.
- Updated explorer and technical report with comparison scope and remaining limits.

## 0.1.0, private review candidate
- Raw-data GPS reflectometry pipeline with documented coastal mask.
- Locked 27-day validation, calibration separated from exploration/evaluation.
- Sampling sensitivity, daily coverage and conditional day-block intervals.
- Synthetic/unit tests, independent RINEX parser comparison and scoped gnssrefl spectral check.
- Offline interactive results explorer, diagnostics and reproducible downloads.

Known limitations remain explicit; no production-service or novelty claim.
