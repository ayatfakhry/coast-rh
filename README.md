# Coast RH

**Coastal water levels from GPS signal reflections, checked against a measured tide gauge.**

A GPS antenna near the sea receives each satellite twice: directly, and as a weaker reflection from the water.
The two interfere, and the interference pattern depends on the height of the antenna above the water. Coast RH
turns that pattern into a water-level series and checks it, day by day, against NOAA's Friday Harbor tide gauge.

**[Open the dashboard](https://ayatfakhry.github.io/coast-rh/)** (or `docs/index.html` locally): one self-contained page, no server or login.

![Locked evaluation](docs/evaluation.png)

## Result

| Locked evaluation, 19 January to 14 February 2021 | Result |
|---|---:|
| Station | SC02, Friday Harbor, Washington |
| Days processed | 27 of 27 |
| Accepted GPS reflection arcs | 2,811 |
| RMSE against measured NOAA levels | **0.175 m** |
| 95% day-block bootstrap interval | 0.166 to 0.187 m |
| MAE | 0.133 m |
| Signed bias, GNSS-IR minus NOAA | -0.039 m |
| Correlation | 0.979 |
| Same pipeline, 30-second decimation | 0.183 m RMSE, 2,555 arcs |

**This is a calibrated relative-water-level validation, not absolute tide-gauge accuracy.** One additive vertical
offset was estimated on 15 January and then held fixed. The 15 to 18 January exploration had already been seen and
is excluded. The interval resamples whole days and is conditional on that one calibration day; it is not
uncertainty across sites or seasons.

## What was built

- A raw-data pipeline: mixed-constellation RINEX 2 parsing (GPS S1, S2 and S5 signal strength), precise-orbit
  interpolation, local elevation and azimuth, a published sea-facing mask, detrending, a Lomb-Scargle reflector-height
  spectrum and explicit quality control.
- A locked evaluation: calibration and test days fixed before the evaluation data were downloaded, a measured
  reference, sampling sensitivity, per-day coverage and a day-block bootstrap.
- Independent checks: the RINEX parser agrees with georinex on all 3,866 compared fields; the spectral step agrees
  with gnssrefl 4.3.1 on the same 104 arcs (median difference below 1e-12 m, largest 0.0064 m); and a full raw-to-result
  gnssrefl run gives 0.173 m RMSE on 2,803 arcs, with a median arc-level difference of 0.005 m
  ([hardening report](docs/HARDENING.md)).
- Tests for the retrieval, geometry, parser, protocol periods and every reported number (`pytest`).

![Diagnostics](docs/diagnostics.png)

## Post-hoc refinements (v0.3.0)

Added after the frozen evaluation had been seen, computed from the stored arcs (`scripts/posthoc.py`,
`results/posthoc.json`). Neither uses the tide gauge to accept or reject an arc, and the frozen headline stays 0.175 m.

| Variant on the same 27 days | Arcs | RMSE (m) | 95% interval | Largest error (m) |
|---|---:|---:|---:|---:|
| Frozen: one pooled offset | 2,811 | 0.175 | 0.166 to 0.187 | 2.117 |
| One offset per GPS band, still from 15 January only | 2,811 | 0.162 | 0.153 to 0.175 | 2.168 |
| Per-band offsets and robust screening (k = 3) | 2,611 | 0.142 | 0.138 to 0.147 | 0.492 |

The L1 band reads 0.121 m low relative to NOAA under the pooled offset, while L2 and L5 are within 0.025 m. The
screening drops an arc that departs from the median of the other arcs within one hour by more than three scaled
median absolute deviations. That removes 7% of the arcs and every error above 0.5 m. The threshold was not tuned on
the gauge; the dashboard shows the whole range from k = 2 to 5. These are refinements to test on a new period, not a
new result.

## Reproduce

Python 3.10 or newer, the `gzip` executable, about 100 MB of public data and an internet connection. No account or
paid service is needed.

```sh
python -m venv .venv
. .venv/bin/activate
pip install -e '.[validation]'
pytest -q
python scripts/download.py
python scripts/evaluate.py
python scripts/plots.py
python scripts/parser_crosscheck.py
python scripts/posthoc.py
python scripts/dashboard.py
python scripts/social_card.py
```

The dashboard is `docs/index.html`. To publish it, enable GitHub Pages for the `docs/` folder of the main branch;
it then lives at `https://<user>.github.io/coast-rh/` with a preview image for link sharing. For the interactive
Python version: `pip install -r requirements-dashboard.txt` and `streamlit run dashboard/app.py`.

The downloader keeps the original bytes and writes a URL, size and SHA-256 manifest. Source data stay under `data/`,
which Git ignores. A failed download is recorded, not replaced, and the evaluation stops on a missing input rather
than dropping a day. The stored results are enough to rebuild the post-hoc table, the dashboard and the tests
without downloading anything.

See [PROTOCOL.md](PROTOCOL.md), [method and limits](docs/METHOD.md), [data sources](docs/SOURCES.md),
[engineering checks](docs/VALIDATION.md) and the [post-hoc hardening report](docs/HARDENING.md).

## Limits

One station, one winter period, GPS only. No RH-rate, refraction, inter-frequency or phase-centre corrections; these
omissions are in the score. The gauge and the reflection footprint are in different places, and the water moves
during each arc. A high correlation is not by itself evidence of accuracy, since the tide dominates both series.
The largest accepted error is 2.117 m and it stays in the score. Daily RMSE ranges from 0.145 to 0.281 m, and the
largest gap between retrievals is 2.27 hours. S2 is not asserted to be L2C only. This is not a navigation product or
a flood or tide warning service.

The calibration-day mean water level is a deliberately weak sanity baseline (0.847 m RMSE). The NOAA level 24 hours
earlier gives 0.239 m RMSE over 26 days, but it uses the gauge itself and a different subset, so it is not a
like-for-like competitor and no improvement over it is claimed.

## Provenance

The project began after an inconclusive screen of five stations with generic settings. A documented SC02 coastal mask
made a free-data recovery practical. The four-day exploration is disclosed in `PROTOCOL.md`. The evaluation protocol
was committed (commit `847b9a7185485dac1deda72eadc89e6730f89956`, 22:54:26 UTC) one minute before the first evaluation
file was downloaded (22:55:28 UTC in `results/source_manifest.json`). Git timestamps record the order of work; they
are not a formal preregistration. The frozen output has not been retuned.

Original code: MIT. Third-party data and software keep their own terms. Cite the GNSS-IR method and `gnssrefl`
(Larson 2024, GPS Solutions 28, 165) when using their outputs. No new retrieval method is claimed.
