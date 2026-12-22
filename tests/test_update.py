"""Updates and the sister app, without a network. The last test guards the zip that is really shipped."""

import io
import json
import pathlib
import zipfile

import pytest

from glowy import update

ROOT = pathlib.Path(__file__).parent.parent
ZIP = (ROOT / "download/GlowyLegion.zip").read_bytes()
VERSION = json.loads((ROOT / "package.json").read_text())["version"]


def server(version=VERSION, data=ZIP):
    return lambda app, path: json.dumps({"version": version}).encode() if path == "package.json" else data


def rebuilt(change):
    """The real zip with `change(name, bytes)` applied; None drops a file."""
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(ZIP)) as old, zipfile.ZipFile(out, "w") as new:
        for n in old.namelist():
            r = change(n, old.read(n))
            if r is not None:
                new.writestr(*r)
    return out.getvalue()


def sister(name, data):
    return name.replace("Glowy Legion", "Steamy Legion"), data.replace(b"Glowy Legion", b"Steamy Legion") if name.endswith("plugin.json") else data


def test_versions():
    assert update.newer("1.10.0", "1.9.9") and not update.newer("1.3.0", "1.3.0")
    assert not update.newer("1.4.0-beta", "1.3.0") and not update.newer(None, "1.3.0") and not update.newer("2.0.0", "?")


def test_good_update(tmp_path):
    r = update.download(str(tmp_path), "0.9.0", fetch=server())
    assert r["version"] == VERSION and r["name"] == "Glowy Legion" and open(r["path"], "rb").read() == ZIP


def test_the_sister_app(tmp_path):
    good = rebuilt(sister)
    r = update.download(str(tmp_path), None, update.SISTER, server(data=good))
    assert r["name"] == "Steamy Legion" and open(r["path"], "rb").read() == good
    with pytest.raises(update.UpdateError, match="bad_file"):
        update.download(str(tmp_path), None, update.SISTER, server())        # that is us, not the sister


@pytest.mark.parametrize("code,current,fetch", [
    ("up_to_date", VERSION, server()),
    ("too_soon", "0.9.0", server(version="99.0.0")),
    ("bad_file", "0.9.0", server(data=ZIP[:5000])),
    ("bad_file", "0.9.0", server(data=b"<html>")),
    ("bad_file", "0.9.0", server(version="latest")),
    ("bad_file", "0.9.0", server(data=rebuilt(lambda n, b: None if n.endswith("index.js") else (n, b)))),
    ("bad_file", "0.9.0", server(data=rebuilt(lambda n, b: (n.replace("main.py", "../main.py"), b)))),
])
def test_bad_updates_never_reach_decky(tmp_path, code, current, fetch):
    with pytest.raises(update.UpdateError, match=code):
        update.download(str(tmp_path), current, fetch=fetch)
    assert not list(tmp_path.iterdir())


def test_the_shipped_zip_matches_the_source():
    """Fails when somebody forgets `pnpm run package`."""
    update.check_zip(ZIP, VERSION)
    with zipfile.ZipFile(io.BytesIO(ZIP)) as z:
        files = [f for pattern in ("py_modules/glowy/*.py", "movies/*.webm") for f in ROOT.glob(pattern)]
        assert len(files) > 10
        for f in (*(ROOT / n for n in ("main.py", "plugin.json", "package.json")), *files):
            assert z.read(f"Glowy Legion/{f.relative_to(ROOT)}") == f.read_bytes(), f
