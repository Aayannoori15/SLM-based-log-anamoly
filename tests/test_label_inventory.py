import csv
import json
import zipfile

import pytest

import label_inventory as li


@pytest.mark.parametrize("prefix", ["", "demo/"])
def test_counts_and_csv(tmp_path, prefix):
    archive = tmp_path / "demo_no-pcaps.zip"
    rows = [{"line": 3, "labels": ["escalate", "attacker"], "rules": {}}, {"line": 9, "labels": ["escalate"], "rules": {}}]
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr(f"{prefix}labels/web/logs/auth.log", "\n".join(map(json.dumps, rows)) + "\n")
        z.writestr(f"{prefix}gather/web/logs/auth.log", "not json\n")
    out = tmp_path / "inv.csv"
    assert li.main([str(archive), "--out", str(out)]) == 0
    with out.open() as f:
        got = {(r["scenario"], r["file"], r["label"]): int(r["lines"]) for r in csv.DictReader(f)}
    assert got == {("demo", "web/logs/auth.log", li.ANY): 2,
                   ("demo", "web/logs/auth.log", "escalate"): 2,
                   ("demo", "web/logs/auth.log", "attacker"): 1}


def test_bad_record_names_the_line(tmp_path):
    archive = tmp_path / "bad.zip"
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr("labels/web/logs/auth.log", '{"line": 1}\n')
    with pytest.raises(ValueError, match="auth.log:1"):
        li.count_labels(archive)
