import functools
import hashlib
import http.server
import threading

import pytest

import download_ait as d

BODY = b"log data " * 5000


@pytest.fixture
def server(tmp_path, monkeypatch):
    root = tmp_path / "www"
    root.mkdir()
    (root / "demo_no-pcaps.zip").write_bytes(BODY)
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(root))
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    monkeypatch.setenv("no_proxy", "127.0.0.1")
    monkeypatch.setattr(d, "URL", f"http://127.0.0.1:{httpd.server_port}/{{name}}")
    monkeypatch.setattr(d, "ARCHIVES", {"demo": (0.1, hashlib.md5(BODY).hexdigest())})
    yield
    httpd.shutdown()


def test_download_checks_md5(server, tmp_path):
    assert d.download("demo", tmp_path / "out").read_bytes() == BODY
    assert not list((tmp_path / "out").glob("*.part"))


def test_partial_file_does_not_corrupt_result(server, tmp_path):
    out = tmp_path / "out"
    out.mkdir()
    (out / "demo_no-pcaps.zip.part").write_bytes(BODY[:100])
    assert d.download("demo", out).read_bytes() == BODY


def test_wrong_checksum_is_refused(server, tmp_path, monkeypatch):
    monkeypatch.setattr(d, "ARCHIVES", {"demo": (0.1, "0" * 32)})
    with pytest.raises(RuntimeError, match="checksum mismatch"):
        d.download("demo", tmp_path / "out")
    assert not list((tmp_path / "out").iterdir())


def test_table_covers_eight_scenarios():
    assert len(d.ARCHIVES) == 8
    assert all(len(md5) == 32 for _, md5 in d.ARCHIVES.values())
