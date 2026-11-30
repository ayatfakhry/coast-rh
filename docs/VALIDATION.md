# Engineering checks

## Automated tests
`pytest -q` checks every number reported in the README against the result files, the frozen-file hashes, the day-block bootstrap, the provenance times, the dashboards (values from files, page in sync, browser code equal to Python) and synthetic reflector heights at 4 heights and 3 GPS frequencies, UTC conversion, rising/setting split, gap split, calibration behavior, empty-calibration rejection, local-frame geometry, RINEX field extraction across continuation records, special-event skipping, unsupported-version rejection, missing-SNR rejection and SP3 actual-epoch alignment.

## Established-code spectral comparison
`gnssrefl` 4.3.1 `strip_compute` is called on the same 104 accepted calibration-day detrended arcs. SciPy mode matches the spectral backend. Its frequency grid differs slightly from the explicit 0.01m grid. Median absolute peak-height difference is below 1e-12m; largest is 0.00637m. Results are stored per arc in `results/crosscheck.json`.

This isolates the spectrum-to-height calculation. Both paths share input arcs and preprocessing. It does not validate RINEX parsing, precise-orbit interpolation, local geometry, quality-control selection, atmospheric corrections or the whole pipeline independently. A later raw-to-result comparison is now documented separately in HARDENING.md; that post-hoc check does not change this initial spectral check.

## Data and coverage
Every download is listed with its source URL, byte count and checksum. Every successful evaluation day records gauge sample count, accepted/rejected arc counts, first/last match and largest temporal gap. No evaluation days were dropped. Gauge data outside the available interpolation window are not extrapolated.

## Review status
Private review candidate. The evaluation supports a useful calibrated single-site demonstration. A production-quality multi-site tide service would require broader validation, atmospheric and moving-water corrections, absolute-datum control, monitoring and operational failure handling.

## Independent parser check
`python scripts/parser_crosscheck.py` compares the calibration raw file against georinex 1.16.2, taking every 37th observation for every GPS satellite at exact epochs. All 3,866 finite S1/S2/S5 fields agree exactly, no missing-value disagreements, and receiver coordinates agree exactly. This validates those fields/epochs in this fixture, not every RINEX variant.

## Browser review
The results page (`docs/index.html`, rebuilt in v0.3.0) was checked at 390 and 1280 pixels with no script errors and no horizontal page overflow; wide charts scroll sideways on phones. The scatter plot clips the vertical axis at -2.8 m, so the single 2.117 m outlier is drawn at the edge; the histogram and tables show it in full.

## Retained failure case
The largest accepted evaluation error is 2.117 m (29 January, GPS S2). It remains in the headline score and the full residual histogram. The simple spectral quality-control rule can accept an incorrect reflector peak; it is not a safety-grade validator. Daily RMSE ranges from 0.145 m to 0.281 m; accepted arcs/day range from 98 to 111, and the largest observation gap is 2.27 hours. There is no continuous all-weather coverage claim.
