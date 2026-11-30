# Coastal GNSS-IR validation protocol v1

Recorded 2026-11-30 before downloading or processing the evaluation period. This is a prospective analysis of an unseen historical period, not a preregistered scientific trial. The preceding January 15-18 exploratory results are disclosed, not part of the evaluation score.

## Objective
Reproduce relative coastal water-level retrievals from GPS signal strength at SC02 (Friday Harbor), validate against measured NOAA gauge 9449880 and quantify failure modes. No novelty, receiver-positioning or operational tide-warning claims.

## Locked periods and settings
- Calibration: January 15, 2021 only. One pooled additive vertical offset for all accepted GPS frequencies. No fitted time shift, scale or frequency corrections.
- Exploration already seen: January 15-18, 2021.
- Evaluation: January 19-February 14, 2021 inclusive (27 days). All available days, no choosing best dates. Report failures and coverage.
- Raw station SC02 15-second RINEX via SOPAC, IGS final GPS SP3 orbits via SOPAC; NOAA verified six-minute measured water levels, MSL, UTC, meters. GPS observation times converted to UTC by 18 seconds.
- Published mask: elevation 5-13 degrees, azimuth 60-220 degrees. Reflector height search 3-12m, grid 0.01m. L1/S1, L2/S2 and L5/S5 when present. S2 is not claimed L2C-only.
- Linear SNR amplitude = 10^(dB-Hz/20). Quadratic direct-signal detrend within selected arc, standard Lomb-Scargle. Amplitude peak divided by mean amplitude over searched heights >=3. At least 20 samples, 6 degrees elevation span, duration <=3600s, gap <=300s. Reject peaks within 0.05m of search edge. No tide-gauge-based outlier removal.
- Matched raw-data 30-second decimation sensitivity, same settings, separate day-one offset. No changes in response to its outcome.

## Endpoints
Primary: arc-level RMSE on evaluation days after the fixed calibration offset. Also MAE, signed bias, correlation, per-day metrics, accepted arcs/day, temporal gaps and frequency counts. Arc estimates are not independent; uncertainty uses resampling whole UTC days, 2000 replicates, seed 20261130, conditional on the day-one calibration. Report 95% percentile intervals. Do not treat these as uncertainty across sites/seasons or calibration uncertainty.
Baselines: constant calibration-day mean water level; and NOAA level from 24 hours earlier (gauge-informed diagnostic, not an available GNSS-only method).
Sensitivity: 30s sampling and each frequency separately with the SAME pooled calibration offset, not frequency-wise retuning.

## Software validation
Synthetic known reflector height, coordinates/elevation checks, RINEX parser fixtures, time conversion, data flag handling, gap splitting and calibration leakage tests. Compare identical detrended arc spectra to established gnssrefl strip_compute (SciPy mode), report peak-height differences. This isolates the spectral step only, not full independent end-to-end validation. Version and source attribution required.

## Limits fixed before run
No RH-rate, refraction, interfrequency bias, phase-center or changing-tide-during-arc corrections. GNSS and NOAA sample different footprints. Mid-arc instantaneous comparisons incur moving-water error. One site/season; absolute datum requires calibration. This is a validation project, not a tide-warning service.
