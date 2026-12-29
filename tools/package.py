"""Assemble the playable game folder: dist/Operation Crucifix/Crucifix.exe and its files.

The engine program is copied under the game's name, with the game file beside it.
The settings file is only created when missing, so a rebuild never resets the
player's own settings.
"""
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist" / "Operation Crucifix"
SKIP = {"updater.exe", "uzdoom.exe"}
FIRST_SETTINGS = """[IWADSearch.Directories]
Path=$PROGDIR

[GlobalSettings]
queryiwad=false
"""


def copy_if_changed(src, dst):
    if not dst.is_file() or dst.stat().st_size != src.stat().st_size:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)


def package(dist=DIST):
    engine = Path((ROOT / "tools" / "engine_path.txt").read_text().strip())
    for src in engine.parent.rglob("*"):
        if src.is_file() and src.name not in SKIP and not src.name.endswith(".ini"):
            copy_if_changed(src, dist / src.relative_to(engine.parent))
    copy_if_changed(engine, dist / "Crucifix.exe")
    shutil.copy2(build.build(), dist / "crucifix.ipk3")
    settings = dist / "uzdoom_portable.ini"
    if not settings.exists():
        settings.write_text(FIRST_SETTINGS)
    return dist


if __name__ == "__main__":
    print(package())
