# Post-hoc technical hardening

These checks were added after seeing the frozen v0.1 evaluation. They do not replace its results, and no settings were selected to improve that headline.

## Raw-to-result comparison with gnssrefl 4.3.1

Both implementations start from the same original SC02 RINEX observations and IGS SP3 products. The comparator uses gnssrefl's own RINEX parser, orbit interpolation, transmit-time/Earth-rotation geometry, SNR conversion, track selection, detrending, spectral retrieval and QC. It does not consume this project's preprocessed arcs. The same station elevation/azimuth/height ranges and quadratic detrend are specified. Refraction and midnight borrowing are disabled to keep the scope comparable. gnssrefl uses its own coverage/QC semantics and 0.005m spectral grid, versus this project's 0.01m grid. No acceptance thresholds were tuned against NOAA.

An initial comparator call requested frequencies [1,2,5]. Inspection showed gnssrefl's arc extractor separates the RINEX S2 column into legacy L2 code 2 and modern L2C code 20 by satellite deployment. That first run omitted the modern subset, so it is not the finalized comparison. The completed run explicitly requests [1,2,20,5], then maps 2 and 20 back to the generic S2 band for comparisons. This is a semantic correction, not tuning to a score. It does not establish that each input S2 observable is verified L2C.

| Quantity | Frozen Coast RH | Native gnssrefl |
|---|---:|---:|
| Calibration-day arcs | 104 | 104 |
| Evaluation days | 27 | 27 |
| Accepted evaluation arcs | 2,811 | 2,803 |
| RMSE (m) | 0.17477 | 0.17304 |
| MAE (m) | 0.13306 | 0.13255 |
| Bias (m) | -0.03903 | -0.03715 |
| Correlation | 0.97946 | 0.97961 |

Each implementation uses its own additive offset calculated from 15 January only. The comparator's offset is 5.33765m. The historical gnssrefl output header labels time UTC, but its SNR/epoch times are GPS; the comparison explicitly subtracts 18s for this 2021 period, as for Coast RH.

Matched by day, GPS satellite, band and nearest arc midpoint within 10 minutes: 2,798 comparator arcs match a Coast RH arc. Median absolute reflector-height difference is 0.005m, 95th percentile 0.015m and maximum 0.125m. Different accepted sets and slightly different midpoints mean aggregate RMSE differences are not a paired significance result. They are evidence of broadly consistent implementations, not proof that either gives true absolute water level.

## Orbit and geometry sensitivity

Previous and next day's SP3 products were downloaded to cover the edges without extrapolation. Each variant kept the published mask and calibration day fixed; each offset is re-estimated only on that calibration day. All changes are follow-up analysis.

| Variant | Evaluation arcs | RMSE (m) |
|---|---:|---:|
| Frozen daily orbits / receive-time geometry | 2,811 | 0.17476741 |
| Adjacent-day padded orbits | 2,811 | 0.17476712 |
| Padded, iterated transmit-time and Earth rotation | 2,810 | 0.17469030 |

At this site/period, the aggregate score is insensitive to the tested orbit-edge and geometry refinements. It does not imply that these refinements are unimportant in other geometries or higher-accuracy work.

## Remaining boundary

This is now a raw-to-result cross-implementation check, plus an orbit/geometry sensitivity, rather than only a spectral-step comparison. It still is not an independent site survey, absolute-datum validation, multi-site validation, certification or operational monitoring. Neither implementation has had refraction, moving-water or phase-center corrections enabled here. Shared source data, shared method assumptions and similar algorithms can share errors.

The largest 2.117m accepted error and 2.27h maximum observation gap remain part of the frozen package. The hardening does not erase those failure modes.

## Repeat

After running the main download/evaluation:

```sh
python followup/comparator.py
python followup/summarize_comparator.py
python followup/sensitivity.py
python followup/finalize.py
```

Native comparator input config and 28 raw daily result files are included under `followup/native_results/`; bulky intermediate RINEX/SNR files are regenerated rather than bundled. Original output hashes are recorded before and after these checks in `followup/frozen_output_integrity.json`.
