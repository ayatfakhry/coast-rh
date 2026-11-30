# Post-hoc hardening plan

Written after the frozen v0.1 evaluation. Keep original outputs unchanged.

1. Repeat the whole evaluation with next/previous-day orbit padding, then with transmit-time and Earth-rotation geometry. Settings/calibration period unchanged; recalibrate each implementation variant on day 15 only. Report score and accepted-count differences as post-hoc sensitivity, not a new held-out claim.
2. Run gnssrefl 4.3.1 from raw RINEX via its own parser, geometry, masking and retrieval, using the same declared station/date mask and frequencies where semantics permit. Disable refraction, preserve software-specific QC and disclose differences. Calibrate on day15 only, evaluate same 27 dates. Match arc time/PRN/frequency where possible; compare differences and coverage. This is software agreement, not certification.
