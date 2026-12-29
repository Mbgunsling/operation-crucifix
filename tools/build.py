"""Pack game/ into build/crucifix.ipk3 (a zip the engine reads as a standalone game)."""
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def build(src=ROOT / "game", out=ROOT / "build" / "crucifix.ipk3"):
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(src.rglob("*")):
            if f.is_file():
                z.write(f, f.relative_to(src).as_posix())
    return out


if __name__ == "__main__":
    print(build())
