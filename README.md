# Operation Crucifix

A standalone Doom-engine shooter set in the Alliance Navy setting: the invasion of Graznovia. Work in progress; episode one has three maps.

**Play in a browser:** https://mbgunsling.github.io/operation-crucifix/

Click the page to capture the mouse. WASD to move, mouse to aim and fire, R reload, Q and E lean, Shift sprint (double tap to dash), Space jump (again in the air for the booster), C melee, F wrist shotgun or use, G grenade, T grapple.

## Building
- `python tools/gen_assets.py`, `python tools/make_e1m1.py` (and `make_e1m2.py`, `make_e1m3.py`), then `python tools/package.py` build the desktop game against UZDoom 5.0.5.
- The browser version uses the [UZDoom WebAssembly port](https://github.com/abootnet/uzdoom-wasm) (GPLv3); see [docs/WEB.md](docs/WEB.md).

The game's own scripts, maps and art are by Mbgunsling. The engine is UZDoom, licensed under the GPL version 3.
