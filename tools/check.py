"""Build the game, start the engine with -norun on an invisible desktop, fail on script errors."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402
import hidden  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
BAD = re.compile(r"script error|error\(s\)|errors? during|could not continue|fatal", re.I)


def main():
    engine = (ROOT / "tools" / "engine_path.txt").read_text().strip()
    game = build.build()
    log = ROOT / "build" / "check.log"
    # The engine runs on an invisible desktop: its start-up window, and the
    # error window it waits in after a script error, never reach the owner's
    # screen or take focus.
    text, finished = hidden.run(
        [
            engine, "-norun", "-stdout", "-noautoload", "-nosound",
            "-config", str(ROOT / "build" / "check.ini"),
            "-iwad", str(game),
        ],
        log, Path(engine).parent, 20,
    )
    stalled = not finished
    print(text)
    # The engine's built-in Doom menu names graphics this game does not have.
    # Our menudef.txt replaces that menu, so complaints about the engine's own
    # files are not ours to fix; only problems in our files count.
    bad = [
        line for line in text.splitlines()
        if BAD.search(line) and '"uzdoom.pk3:' not in line
    ]
    if not text.strip():
        print("CHECK FAILED: the engine printed nothing, so nothing was checked")
        return 1
    if stalled:
        print("CHECK FAILED: the engine stopped on an error and was shut down")
        return 1
    if bad:
        print(f"CHECK FAILED: {len(bad)} problem line(s)")
        return 1
    print("CHECK PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
