"""Count attack labels per scenario, log file and label, reading the archives without unpacking them.

A label file holds one JSON object per labelled line: {"line": int, "labels": [...], "rules": {...}}.
A line can carry several labels, so label counts can add up to more than the labelled lines.

    python scripts/label_inventory.py data/raw/*_no-pcaps.zip --out results/label_inventory.csv
"""
from __future__ import annotations

import argparse
import csv
import json
import zipfile
from collections import Counter
from pathlib import Path

FIELDS = ["scenario", "file", "label", "lines"]
ANY = "(any label)"


def label_path(member: str) -> str | None:
    """Path below labels/, or None when the member is not a label file."""
    parts = member.split("/")
    if member.endswith("/") or "labels" not in parts[:2]:
        return None
    return "/".join(parts[parts.index("labels") + 1:])


def count_labels(archive: Path) -> dict[str, Counter]:
    counts: dict[str, Counter] = {}
    with zipfile.ZipFile(archive) as z:
        for member in z.namelist():
            path = label_path(member)
            if path is None:
                continue
            seen: Counter = Counter()
            with z.open(member) as f:
                for number, raw in enumerate(f, 1):
                    if not raw.strip():
                        continue
                    try:
                        labels = set(json.loads(raw)["labels"])
                    except (ValueError, KeyError, TypeError) as err:
                        raise ValueError(f"{archive.name}:{member}:{number}: not a label record") from err
                    if labels:
                        seen[ANY] += 1
                        seen.update(labels)
            if seen:
                counts[path] = seen
    return counts


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("archives", nargs="+", type=Path)
    parser.add_argument("--out", type=Path, default=Path("results/label_inventory.csv"))
    args = parser.parse_args(argv)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(FIELDS)
        for archive in sorted(args.archives):
            scenario = archive.stem.removesuffix("_no-pcaps")
            total: Counter = Counter()
            for path, seen in sorted(count_labels(archive).items()):
                total.update(seen)
                writer.writerows([scenario, path, label, n] for label, n in sorted(seen.items()))
            print(f"{scenario}: {total.pop(ANY, 0)} labelled lines; " +
                  ", ".join(f"{k}={v}" for k, v in total.most_common()))
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
