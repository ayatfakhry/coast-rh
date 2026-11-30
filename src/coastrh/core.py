"""GPS-only coastal reflectometry; units are SI unless stated otherwise."""

from datetime import datetime, timezone, timedelta
import gzip
import numpy as np
import hatanaka
from scipy.interpolate import CubicSpline
from scipy.signal import lombscargle

WAVELENGTHS = {1: 0.19029367, 2: 0.24421021, 5: 0.25482805}
GPS_UTC_SECONDS = 18  # Valid for the declared January-February 2021 period only.


def utc_seconds(gps_seconds):
    return np.asarray(gps_seconds) - GPS_UTC_SECONDS


def parse_rinex2(payload):
    """Read RINEX 2 observation epochs, including continuation records.

    Mixed constellations are consumed but only GPS S1/S2/S5 are returned.
    Special-event epochs are skipped. This is intentionally not a general
    RINEX library; RINEX 3 is rejected rather than silently misread.
    """
    lines = hatanaka.decompress(payload).decode("ascii").splitlines()
    if not lines or float(lines[0][:9]) >= 3:
        raise ValueError("Only RINEX 2 observation files are supported")
    end = next(i for i, line in enumerate(lines) if "END OF HEADER" in line)
    types = []
    xyz = None
    interval = None
    count = None
    for line in lines[:end]:
        if "# / TYPES OF OBSERV" in line:
            if count is None:
                count = int(line[:6])
            types.extend(line[6:60].split())
        if "APPROX POSITION XYZ" in line:
            xyz = np.array([float(v) for v in line[:60].split()])
        if "INTERVAL" in line[60:]:
            interval = float(line[:10])
    if xyz is None or len(types) != count:
        raise ValueError("Missing receiver coordinates or incomplete observation types")
    if not any(s in types for s in ("S1", "S2", "S5")):
        raise ValueError("No GPS signal-strength observables")
    nlines = (len(types) + 4) // 5
    index = {s: types.index(s) for s in ("S1", "S2", "S5") if s in types}
    data = {}
    epoch_count = 0
    i = end + 1
    first_date = None
    while i < len(lines):
        line = lines[i].ljust(80)
        i += 1
        if not line.strip():
            continue
        flag = int(line[28])
        nsat = int(line[29:32])
        if flag > 1:
            i += nsat
            continue
        yy = int(line[1:3])
        year = 2000 + yy if yy < 80 else 1900 + yy
        date = datetime(year, int(line[4:6]), int(line[7:9]), tzinfo=timezone.utc)
        if first_date is None:
            first_date = date
        sod = (
            (date - first_date).total_seconds()
            + int(line[10:12]) * 3600
            + int(line[13:15]) * 60
            + float(line[15:26])
        )
        satellites = line[32:68]
        for _ in range((nsat - 1) // 12):
            satellites += lines[i].ljust(80)[32:68]
            i += 1
        satellites = [satellites[j : j + 3] for j in range(0, nsat * 3, 3)]
        epoch_count += 1
        for satellite in satellites:
            record = "".join(lines[i + j].ljust(80)[:80] for j in range(nlines))
            i += nlines
            if not satellite.startswith("G"):
                continue
            values = []
            for sig in ("S1", "S2", "S5"):
                field = record[16 * index[sig] : 16 * index[sig] + 14] if sig in index else ""
                try:
                    value = float(field.replace("D", "E"))
                except ValueError:
                    value = np.nan
                values.append(value)
            data.setdefault(satellite, []).append([sod] + values)
    if not data:
        raise ValueError("No GPS observations")
    return (
        xyz,
        {k: np.array(v) for k, v in data.items()},
        dict(interval=interval, epochs=epoch_count, types=types, date=first_date.isoformat()),
    )


def read_sp3(payload):
    """Read GPS SP3 positions, retaining actual epoch dates, not row offsets."""
    if payload[:2] == b"\x1f\x8b":
        payload = gzip.decompress(payload)
    lines = payload.decode("ascii").splitlines()
    epochs = []
    position = {}
    sec = None
    day0 = None
    for line in lines:
        if line.startswith("*"):
            p = line[1:].split()
            dt = datetime(*map(int, p[:5]), tzinfo=timezone.utc) + timedelta(seconds=float(p[5]))
            if day0 is None:
                day0 = dt.replace(hour=0, minute=0, second=0)
            sec = (dt - day0).total_seconds()
            epochs.append(sec)
        elif line.startswith("PG"):
            values = np.array([float(x) * 1000 for x in line[4:46].split()[:3]])
            if np.any(np.abs(values) >= 999999000):
                continue
            position.setdefault(line[1:4], []).append([sec, *values])
    if not epochs:
        raise ValueError("No SP3 epochs")
    return {sat: np.array(rows) for sat, rows in position.items()}, day0


def elevations_azimuths(receiver, satellites):
    x, y, z = receiver
    lon = np.arctan2(y, x)
    p = np.hypot(x, y)
    lat = np.arctan2(z, p * (1 - 0.00669437999014))
    for _ in range(8):
        N = 6378137 / np.sqrt(1 - 0.00669437999014 * np.sin(lat) ** 2)
        height = p / np.cos(lat) - N
        lat = np.arctan2(z, p * (1 - 0.00669437999014 * N / (N + height)))
    d = satellites - receiver
    east = -np.sin(lon) * d[:, 0] + np.cos(lon) * d[:, 1]
    north = -np.sin(lat) * np.cos(lon) * d[:, 0] - np.sin(lat) * np.sin(lon) * d[:, 1] + np.cos(lat) * d[:, 2]
    up = np.cos(lat) * np.cos(lon) * d[:, 0] + np.cos(lat) * np.sin(lon) * d[:, 1] + np.sin(lat) * d[:, 2]
    return np.degrees(np.arctan2(up, np.hypot(east, north))), np.degrees(np.arctan2(east, north)) % 360


def split_tracks(seconds, elevation, gap=300):
    cuts = [0]
    for i in range(1, len(seconds)):
        direction_flip = (
            i > 1 and (elevation[i] - elevation[i - 1]) * (elevation[i - 1] - elevation[i - 2]) < 0
        )
        if seconds[i] - seconds[i - 1] > gap or direction_flip:
            cuts.append(i)
    cuts.append(len(seconds))
    return list(zip(cuts[:-1], cuts[1:]))


def spectrum(elevation, snr_db, wavelength):
    x = np.sin(np.radians(elevation))
    amplitude = 10 ** (snr_db / 20)
    residual = amplitude - np.polyval(np.polyfit(x, amplitude, 2), x)
    heights = np.arange(3.0, 12.0, 0.01)
    power = lombscargle(x, residual, 4 * np.pi * heights / wavelength, normalize=True)
    peak = int(np.argmax(power))
    ratio = np.sqrt(power[peak]) / np.mean(np.sqrt(power))
    return heights[peak], ratio, residual


def retrieve(receiver, observations, orbits, decimation=15, capture=None):
    rows = []
    counts = {
        "tracks": 0,
        "too_short": 0,
        "span": 0,
        "duration": 0,
        "spectral_qc": 0,
        "accepted": 0,
        "missing_orbit": 0,
    }
    for satellite, a in observations.items():
        if satellite not in orbits:
            counts["missing_orbit"] += len(a)
            continue
        a = a[np.isclose(a[:, 0] % decimation, 0)]
        o = orbits[satellite]
        # Cubic extrapolation of the last <15 minutes is explicit. All selected
        # low-elevation arcs are checked for geometry, but this is a limitation.
        xyz = CubicSpline(o[:, 0], o[:, 1:])(a[:, 0])
        el, az = elevations_azimuths(receiver, xyz)
        for col, frequency in enumerate((1, 2, 5), 1):
            for start, stop in split_tracks(a[:, 0], el):
                counts["tracks"] += 1
                ix = np.arange(start, stop)
                mask = (
                    (el[ix] >= 5)
                    & (el[ix] <= 13)
                    & (az[ix] >= 60)
                    & (az[ix] <= 220)
                    & np.isfinite(a[ix, col])
                    & (a[ix, col] > 0)
                )
                ix = ix[mask]
                if len(ix) < 20:
                    counts["too_short"] += 1
                    continue
                if np.ptp(el[ix]) < 6:
                    counts["span"] += 1
                    continue
                if np.ptp(a[ix, 0]) > 3600:
                    counts["duration"] += 1
                    continue
                h, pnr, residual = spectrum(el[ix], a[ix, col], WAVELENGTHS[frequency])
                if pnr < 3 or h <= 3.05 or h >= 11.95:
                    counts["spectral_qc"] += 1
                    continue
                rows.append(
                    [
                        np.mean(a[ix, 0]),
                        h,
                        frequency,
                        pnr,
                        int(satellite[1:]),
                        np.mean(az[ix]),
                        len(ix),
                        np.ptp(a[ix, 0]),
                    ]
                )
                counts["accepted"] += 1
                if capture is not None:
                    capture.append((el[ix].copy(), residual.copy(), frequency, h))
    return np.array(rows).reshape(-1, 8), counts


def calibrate(raw_levels, gauge_levels):
    if len(raw_levels) == 0:
        raise ValueError("No calibration observations")
    return float(np.mean(np.asarray(gauge_levels) - np.asarray(raw_levels)))
