"""Keep the downloadable conversations aligned with the recorded paths."""

import runpy
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "examples" / "conversations"


def test_download_matches_examples():
    with ZipFile(ROOT / "website/public/conversations.zip") as archive:
        assert set(archive.namelist()) == {"kyoto.py", "studio.py", "pulse.py"}
        for filename in archive.namelist():
            assert archive.read(filename) == (SCRIPTS / filename).read_bytes()


def test_kyoto_train_and_rain_are_different_turns():
    plan = runpy.run_path(str(SCRIPTS / "kyoto.py"))["plan"]
    assert "Garden" in plan("Can I see Kyoto before my 2 pm train?")
    assert "Museum" in plan("What if it rains?")
