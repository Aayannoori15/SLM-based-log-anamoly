"""Download the AIT Log Data Set V2.1 (archives without packet captures) and check each MD5.

Source: https://zenodo.org/records/19483937 (CC BY-NC-SA 4.0). About 6.4 GB for all scenarios.

    python scripts/download_ait.py --list
    python scripts/download_ait.py russellmitchell santos
    python scripts/download_ait.py --all
"""
from __future__ import annotations

import argparse
import hashlib
import shutil
import sys
import urllib.error
import urllib.request
from pathlib import Path

RECORD = "19483937"
URL = "https://zenodo.org/records/{record}/files/{name}?download=1"
CHUNK = 1 << 20

# scenario: (size in MB as shown on Zenodo, MD5 as shown on Zenodo)
ARCHIVES = {
    "fox": (688.6, "27b09dd2876ec08ee99a9b53e8718c92"),
    "harrison": (668.0, "4e837053ce4c5496227e0a3b65048c1c"),
    "russellmitchell": (522.1, "abb43a46c70939ad9f98669e3510d2b7"),
    "santos": (576.7, "cb484a2c55ea03c63c556f0531fe8367"),
    "shaw": (1300.0, "f890a1f52bc9f893b44254ad86118e39"),
    "wardbeck": (818.5, "14eeacd83571a83615c2cce1f6a6eacf"),
    "wheeler": (767.7, "774a146275a22707ee78bcb4574aca23"),
    "wilson": (1100.0, "98285593473dc05d0a6899f7cdefcd2d"),
}


def md5sum(path: Path) -> str:
    digest = hashlib.md5()
    with path.open("rb") as f:
        while block := f.read(CHUNK):
            digest.update(block)
    return digest.hexdigest()


def fetch(url: str, part: Path) -> None:
    """Download url to part, continuing a partial file when the server allows it."""
    start = part.stat().st_size if part.exists() else 0
    request = urllib.request.Request(url, headers={"Range": f"bytes={start}-"} if start else {})
    try:
        response = urllib.request.urlopen(request, timeout=60)
    except urllib.error.HTTPError as err:
        if err.code == 416 and start:  # nothing left to download
            return
        raise
    with response:
        resumed = start > 0 and response.status == 206
        with part.open("ab" if resumed else "wb") as out:
            shutil.copyfileobj(response, out, CHUNK)


def download(name: str, out_dir: Path) -> Path:
    size_mb, expected = ARCHIVES[name]
    filename = f"{name}_no-pcaps.zip"
    target, part = out_dir / filename, out_dir / f"{filename}.part"
    out_dir.mkdir(parents=True, exist_ok=True)
    if target.exists() and md5sum(target) == expected:
        print(f"{name}: already present, checksum correct")
        return target
    if shutil.disk_usage(out_dir).free < size_mb * 1e6 * 1.1:
        raise RuntimeError(f"{name}: not enough free disk space for {size_mb:.0f} MB")
    print(f"{name}: downloading {size_mb:.0f} MB")
    fetch(URL.format(record=RECORD, name=filename), part)
    actual = md5sum(part)
    if actual != expected:
        part.unlink()
        raise RuntimeError(f"{name}: checksum mismatch ({actual}); partial file removed, run again")
    part.replace(target)
    print(f"{name}: checksum correct")
    return target


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("scenarios", nargs="*", metavar="scenario", help=", ".join(ARCHIVES))
    parser.add_argument("--all", action="store_true", help="download all eight scenarios")
    parser.add_argument("--list", action="store_true", help="show the archives and exit")
    parser.add_argument("--out", type=Path, default=Path("data/raw"))
    args = parser.parse_args(argv)
    if args.list:
        for name, (size, digest) in ARCHIVES.items():
            print(f"{name:16} {size:7.1f} MB  {digest}")
        return 0
    names = list(ARCHIVES) if args.all else args.scenarios
    unknown = [n for n in names if n not in ARCHIVES]
    if unknown or not names:
        parser.error(f"unknown scenario: {', '.join(unknown)}" if unknown else "name a scenario or use --all")
    try:
        for name in names:
            download(name, args.out)
    except (RuntimeError, OSError) as err:
        print(f"error: {err}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
