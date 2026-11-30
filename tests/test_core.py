import sys
from pathlib import Path
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from coastrh.core import *


@pytest.mark.parametrize("height,frequency", [(h, f) for h in [3.5, 5.0, 7.0, 10.0] for f in [1, 2, 5]])
def test_known_reflector(height, frequency):
    el = np.linspace(5, 13, 100)
    x = np.sin(np.radians(el))
    amplitude = 50 + 20 * x + 10 * x * x + 5 * np.cos(4 * np.pi * height * x / WAVELENGTHS[frequency] + 0.3)
    recovered, ratio, _ = spectrum(el, 20 * np.log10(amplitude), WAVELENGTHS[frequency])
    assert abs(recovered - height) < 0.06
    assert ratio > 3


def test_time_conversion():
    np.testing.assert_equal(utc_seconds(np.array([0, 18, 3600])), [-18, 0, 3582])


def test_split_gap():
    assert split_tracks(np.array([0, 15, 30, 600, 615]), np.arange(5)) == [(0, 3), (3, 5)]


def test_split_rising_setting():
    assert split_tracks(np.arange(5) * 15, np.array([1, 2, 3, 2, 1])) == [(0, 3), (3, 5)]


def test_calibration_additive_only():
    assert calibrate([1, 2, 3], [6, 7, 8]) == 5
    np.testing.assert_allclose(np.array([10, 20]) + calibrate([1, 2], [6, 7]), [15, 25])


def test_empty_calibration_rejected():
    with pytest.raises(ValueError):
        calibrate([], [])


def test_enu_zenith_and_east():
    rx = np.array([6378137.0, 0, 0])
    sat = np.array([[26378137.0, 0, 0], [6378137.0, 20000000.0, 0]])
    el, az = elevations_azimuths(rx, sat)
    np.testing.assert_allclose(el, [90, 0], atol=1e-7)
    assert az[1] == 90


def test_enu_north():
    el, az = elevations_azimuths(np.array([6378137.0, 0, 0]), np.array([[6378137.0, 0, 20000000.0]]))
    np.testing.assert_allclose(el, [0], atol=1e-7)
    np.testing.assert_allclose(az, [0], atol=1e-7)


def header(value, label):
    return value.ljust(60) + label


def fixture_rinex(event=False):
    hdr = [
        header("     2.11           OBSERVATION DATA    G", "RINEX VERSION / TYPE"),
        header("  6378137.0       0.0       0.0", "APPROX POSITION XYZ"),
        header("     6    C1    L1    S1    S2    S5    C2", "# / TYPES OF OBSERV"),
        header("    15.000", "INTERVAL"),
        header("", "END OF HEADER"),
    ]
    epoch = " 21  1 15  0  0  0.0000000  0  1G01"
    if event:
        hdr += [" 21  1 15  0  0  0.0000000  4  1", "Special event metadata"]
    obs = "".join(f"{v:14.3f}  " for v in [100, 200, 40, 41, 42, 300])
    return ("\n".join(hdr + [epoch, obs[:80], obs[80:]]) + "\n").encode()


def test_parser_values():
    xyz, obs, meta = parse_rinex2(fixture_rinex())
    np.testing.assert_equal(xyz, [6378137, 0, 0])
    np.testing.assert_equal(obs["G01"], [[0, 40, 41, 42]])
    assert meta["interval"] == 15 and meta["epochs"] == 1


def test_parser_special_event():
    xyz, obs, meta = parse_rinex2(fixture_rinex(True))
    assert meta["epochs"] == 1
    assert obs["G01"][0, 1] == 40


def test_reject_rinex3():
    with pytest.raises(ValueError):
        parse_rinex2(b"     3.04           OBSERVATION DATA\n")


def test_missing_snr_rejected():
    payload = fixture_rinex().replace(b"S1", b"C3").replace(b"S2", b"C4").replace(b"S5", b"C5")
    with pytest.raises(ValueError):
        parse_rinex2(payload)


def test_sp3_epoch_alignment():
    raw = b"#cP2021\n*  2021  1 15  0  0  0.00000000\nPG01  10000.000000  20000.000000  30000.000000\n*  2021  1 15  0 15  0.00000000\nPG01  11000.000000  21000.000000  31000.000000\n"
    orb, day = read_sp3(raw)
    assert day.date().isoformat() == "2021-01-15"
    np.testing.assert_equal(orb["G01"][:, 0], [0, 900])
    assert orb["G01"][1, 1] == 11000000


def test_evaluation_period_excludes_exploration():
    from coastrh.protocol import CALIBRATION_DAY, EVALUATION_DAYS, EXPLORATION_DAYS, PROCESSED_DAYS

    protocol = (Path(__file__).resolve().parents[1] / "PROTOCOL.md").read_text()
    assert "January 19-February 14" in protocol
    assert len(EVALUATION_DAYS) == 27 and EVALUATION_DAYS[0].isoformat() == "2021-01-19"
    assert EVALUATION_DAYS[-1].isoformat() == "2021-02-14"
    assert not set(EXPLORATION_DAYS) & set(EVALUATION_DAYS) and CALIBRATION_DAY in EXPLORATION_DAYS
    assert PROCESSED_DAYS == [CALIBRATION_DAY] + EVALUATION_DAYS
    code = (Path(__file__).resolve().parents[1] / "scripts/evaluate.py").read_text()
    assert "if day == CALIBRATION_DAY:" in code and "calibration[dec] = calibrate(raw, truth)" in code


def test_gauge_reader_keeps_verified_values_only():
    import json
    from coastrh.protocol import gauge_levels

    payload = json.dumps({"data": [{"t": "2021-01-19 00:00", "v": "1.000", "q": "v"},
                                   {"t": "2021-01-19 00:06", "v": "", "q": "v"},
                                   {"t": "2021-01-19 00:12", "v": "1.200", "q": "p"},
                                   {"t": "2021-01-19 01:18", "v": "0.900", "q": "v"}]})
    t, y = gauge_levels(payload)
    np.testing.assert_equal(t, [0, 4680])
    np.testing.assert_allclose(y, [1.0, 0.9])
