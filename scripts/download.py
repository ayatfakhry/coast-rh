"""Download declared public data, retain exact bytes and source checksums."""

from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
import json, hashlib, sys, urllib.request, subprocess

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from coastrh.protocol import PROCESSED_DAYS  # noqa: E402
DATA = ROOT / "data"
DATA.mkdir(exist_ok=True)


def get(item):
    url, path = item
    try:
        if not path.exists():
            payload = urllib.request.urlopen(url, timeout=45).read()
            path.write_bytes(payload)
        payload = path.read_bytes()
        return dict(
            url=url,
            path=str(path.relative_to(ROOT)),
            size=len(payload),
            sha256=hashlib.sha256(payload).hexdigest(),
            status="ok",
            checked_at=datetime.now(timezone.utc).isoformat(),
        )
    except Exception as e:
        return dict(url=url, path=str(path.relative_to(ROOT)), status="failed", error=str(e))


def main():
    jobs = []
    for day in PROCESSED_DAYS:
        doy = day.timetuple().tm_yday
        week, dow = divmod((day - date(1980, 1, 6)).days, 7)
        stamp = day.strftime("%Y%m%d")
        jobs.extend(
            [
                (
                    f"https://garner.ucsd.edu/pub/rinex/2021/{doy:03d}/sc02{doy:03d}0.21d.Z",
                    DATA / f"{stamp}.rinex.Z",
                ),
                (
                    f"https://garner.ucsd.edu/pub/products/{week}/igs{week}{dow}.sp3.Z",
                    DATA / f"{stamp}.sp3.Z",
                ),
                (
                    f"https://api.tidesandcurrents.noaa.gov/api/prod/datagetter?product=water_level&application=coast_rh&begin_date={stamp}&end_date={stamp}&datum=MSL&station=9449880&time_zone=gmt&units=metric&format=json",
                    DATA / f"{stamp}.noaa.json",
                ),
            ]
        )
    with ThreadPoolExecutor(max_workers=4) as pool:
        records = list(pool.map(get, jobs))
    (DATA / "manifest.json").write_text(json.dumps(records, indent=2))
    print("downloads", len(records), "failed", sum(r["status"] != "ok" for r in records))
    for r in records:
        if r["status"] == "failed":
            print(r)
    for r in records:
        if r["status"] == "ok" and r["path"].endswith(".sp3.Z"):
            src = ROOT / r["path"]
            out = src.with_suffix("")
            out.write_bytes(subprocess.check_output(["gzip", "-dc", str(src)]))


if __name__ == "__main__":
    main()
