"""Fixed periods of PROTOCOL.md and the tide-gauge reader shared by every script."""
from datetime import date, timedelta
import json

import numpy as np

CALIBRATION_DAY = date(2021, 1, 15)
EXPLORATION_DAYS = [date(2021, 1, 15) + timedelta(days=i) for i in range(4)]  # already seen, never scored
EVALUATION_DAYS = [date(2021, 1, 19) + timedelta(days=i) for i in range(27)]
PROCESSED_DAYS = [CALIBRATION_DAY] + EVALUATION_DAYS
BOOTSTRAP_REPLICATES = 2000
BOOTSTRAP_SEED = 20261130


def gauge_levels(payload):
    """Verified, finite NOAA six-minute levels from a CO-OPS JSON response: (seconds of day UTC, metres)."""
    data = json.loads(payload)["data"]
    good = [r for r in data if r.get("q") == "v" and r.get("v", "") != ""]
    seconds = np.array([int(r["t"][11:13]) * 3600 + int(r["t"][14:16]) * 60 for r in good])
    return seconds, np.array([float(r["v"]) for r in good])
