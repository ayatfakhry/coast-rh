# Method and limits

## Pipeline
1. Read station coordinates, observation types and time epochs from mixed RINEX 2, skipping special-event records. Return GPS S1/S2/S5 signal strengths only.
2. Read actual SP3 epochs and interpolate each satellite's ECEF coordinates with a cubic spline. Convert satellite-receiver vectors to local elevation/azimuth using WGS84.
3. Split rising and setting tracks at direction changes or gaps longer than 300 seconds. Select the published SC02 sea-facing sector: elevation 5-13 degrees, azimuth 60-220 degrees.
4. Convert SNR dB-Hz to linear amplitude, detrend a quadratic against sine elevation, and compute a Lomb-Scargle spectrum on a 3-12m height grid at 0.01m spacing. The interference phase is approximately `4*pi*H*sin(elevation)/wavelength`.
5. Accept arcs only with >=20 samples, >=6 degree elevation span, <=60 minute duration, amplitude peak/mean spectrum >=3, and a peak more than 0.05m from either search edge. No rejection uses NOAA values.
6. Assign each arc its mean observation time. Increasing reflector height means falling sea level, so the raw relative level is `-H`. Subtract 18 seconds to convert the declared 2021 GPS epochs to UTC. Interpolate NOAA's six-minute observations only within their supported time range.
7. Estimate a pooled additive offset from calibration-day arcs only. Apply it unchanged to all evaluation arcs/frequencies. Score every accepted matched arc.

## Evaluation discipline
The protocol precedes downloads of the evaluation period. Exploration dates are excluded. Settings follow the documented site mask, not an optimization against this evaluation. Day-block bootstrap resamples all arcs from each selected day together, with 2,000 replicates and seed 20261130. It is conditional on the single calibration day. Arcs from different GPS frequencies can share tracks; do not use an independent-arc confidence interval.

## Known implementation limits
- Daily orbit files end at 23:45; cubic extrapolation covers observations during the remaining <15 minutes. This is explicit rather than a false claim of orbit padding. Future work should use adjacent-day padding and compare the affected arcs. No atmospheric light-time or Earth-rotation correction is applied to the geometric look direction.
- Arcs are processed per day, so midnight-crossing arcs can be truncated. Counts and gaps are reported. The method does not fill missing water levels.
- GPS frequencies use nominal wavelengths. S2 from mixed RINEX is not independently verified as L2C-only.
- Quality control is intentionally simple. No RH-rate correction means tidal change within an arc can bias a static-height spectrum. No refraction, frequency-bias or antenna phase-center correction is applied.
- Only one station and season were evaluated. There is no demonstrated transfer to another station or storm regime.
- Calibration ties the vertical datum to NOAA. The results cannot be called independent absolute sea level.

## Sampling sensitivity
The 30-second series is a controlled decimation of the same 15-second observations, not an independent receiver or archive. Its accepted-arc set differs; aggregate scores are sensitivity results, not a paired significance test. Thirty-second viability at SC02 does not imply viability for a higher antenna elsewhere.
