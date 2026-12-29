"""Run the game for a few seconds on a separate, invisible Windows desktop with
the test probe loaded, and print what the probe logged. Nothing appears on the
user's screen and focus is never taken.

Usage: python tools/playprobe.py [map name, default TEST01]
"""
import sys
from pathlib import Path

import build
import hidden

ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / "build" / "probe.log"
TIMEOUT = 75


def main():
    build.build()
    engine = (ROOT / "tools" / "engine_path.txt").read_text().strip()
    text, done = hidden.run([
        engine, "-iwad", str(ROOT / "build" / "crucifix.ipk3"), "-file", str(ROOT / "tools" / "probe"),
        "-config", str(ROOT / "build" / "probe.ini"), "-nosound", "-noautoload", "-stdout", "-savedir", str(ROOT / "build" / "probesave"),
        "+vid_fullscreen", "0", "+i_pauseinbackground", "0",
        "+set", "cx_probe_mode", sys.argv[2] if len(sys.argv) > 2 else "0",
        "+map", sys.argv[1] if len(sys.argv) > 1 else "TEST01",
    ], LOG, Path(engine).parent, TIMEOUT, until=lambda so_far: "PROBE done" in so_far)
    done = done and "PROBE done" in text
    lines = [l for l in text.splitlines() if "PROBE" in l or "rror" in l]
    print("\n".join(lines) if lines else text[-1500:] or "no log was written")
    print("PROBE FINISHED" if done else "PROBE TIMED OUT")


if __name__ == "__main__":
    main()
