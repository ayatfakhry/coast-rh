from pathlib import Path
from datetime import date, timedelta
import os, shutil, contextlib
import hatanaka

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "followup/gnssrefl_run_all_s2"
BASE.mkdir(exist_ok=True)
os.environ["REFL_CODE"] = str(BASE)
os.environ["ORBITS"] = str(BASE / "orbits")
os.environ["EXE"] = str(BASE / "exe")
for k in ["orbits", "exe"]:
    (BASE / k).mkdir(exist_ok=True)
from gnssrefl.rinex2snr import rnx2snr
from gnssrefl.gnssir_input import make_gnssir_input
from gnssrefl.gnssir_cl import gnssir


def main():
    with open(BASE / "execution.log", "w") as log, contextlib.redirect_stdout(log):
        make_gnssir_input(
            "sc02",
            lat=48.546195,
            lon=-123.00761,
            height=-15.0315,
            e1=5,
            e2=13,
            h1=3,
            h2=12,
            nr1=3,
            nr2=12,
            peak2noise=3,
            ampl=0,
            refraction=False,
            ediff=2,
            delTmax=60,
            frlist=[1, 2, 20, 5],
            azlist2=[60, 220],
            pele=[5, 13],
            polyV=2,
            gzip=False,
        )
        cfg = BASE / "input/sc02/sc02.json"
        print("configuration", cfg)
        for day in [date(2021, 1, 15)] + [date(2021, 1, 19) + timedelta(days=i) for i in range(27)]:
            stamp = day.strftime("%Y%m%d")
            doy = day.timetuple().tm_yday
            obs = BASE / f"sc02{doy:03d}0.21o"
            obs.write_bytes(hatanaka.decompress((ROOT / f"data/{stamp}.rinex.Z").read_bytes()))
            orb = BASE / f"igs{doy}.sp3"
            shutil.copyfile(ROOT / f"data/{stamp}.sp3", orb)
            folder = BASE / "2021/snr/sc02"
            folder.mkdir(parents=True, exist_ok=True)
            snr = folder / f"sc02{doy:03d}0.21.snr66"
            rnx2snr(str(obs), str(orb), str(snr), 66, 2021, day.month, day.day, 0, log)
            gnssir(
                "sc02", 2021, doy, plt=False, gzip=False, screenstats=False, midnite=False, lsp_method="scipy"
            )
            print("DONE", stamp, flush=True)
    print((BASE / "execution.log").read_text()[-3000:])


if __name__ == "__main__":
    main()
