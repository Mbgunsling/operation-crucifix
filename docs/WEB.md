# Browser version

The game runs unchanged in the UZDoom WebAssembly port (github.com/abootnet/uzdoom-wasm, GPLv3, engine 4.14.3).

## Build (everything lives in `web/`, which is not in this repository)
1. `git clone --depth 1 https://github.com/abootnet/uzdoom-wasm web/port`
2. `git clone --depth 1 https://github.com/emscripten-core/emsdk web/emsdk`, then in it `emsdk install 3.1.70` and `emsdk activate 3.1.70` (the version the port's Dockerfile pins).
3. `python -m venv web/venv` and `web/venv/Scripts/python -m pip install cmake ninja`.
4. In Git Bash, from `web/port`: set `EMSDK` to `web/emsdk`, `EMSDK_NODE` to its `node.exe`, `NINJA` to `web/venv/Scripts/ninja.exe`, put `web/venv/Scripts` on `PATH`, run `./build-wasm.sh`. About ten minutes.
5. `python tools/package.py`, then `python tools/make_site.py` writes `web/site/` (about 31 MB of static files).

## Hosting
- The engine's threads need the page to be cross-origin isolated. `web/port/web/serve.py` sends the headers for local play.
- GitHub Pages cannot send them, so `make_site.py` adds `coi.js`, a service worker that adds the headers and reloads the page once. Checked in headless Edge against a plain server: the page reports isolated.
- The in-app browser pane refuses service workers, so test that path in a real browser.

## Known state (2026-12-30)
Title, E1M1 briefing, HUD, firing and movement seen working. Sound, music, saves across reloads, the other maps and performance are untested.

## Engine changes (docs/web-engine.patch, applied to web/port)
- Camera matrices, vec4 settings, vertex colour and normal, and texture parameters are sent only when they change. In a browser every graphics call is costly and the port re-sent them on every draw.
- Memory is fixed at 512 MB (`INITIAL_MEM=512 ./build-wasm.sh`), which removes a per-call heap check.
- Steps between two floors thinner than 0.02 units are not drawn.
- `--profiling-funcs` is on.
The page links the patch, as the GPL requires for a modified engine.

## Frame rates (windowless Edge, 1280x800, Intel UHD, `tools/webbench.py`)
| Map | Before | After (2026-12-30) |
|---|---|---|
| TEST01 | 165 | 165 (display cap) |
| E1M2 | 120 to 160 | 162 to 165 |
| E1M3 | not measured | 159 to 165 |
| E1M1 | 12 to 15 | 81 to 111 |

## What was wrong with E1M1
1. **The lean code set `VPSF_ALLOWOUTOFBOUNDS` on the player's view.** In this engine that flag turns off all occlusion: one-sided walls stop hiding what is behind them, so the whole map was drawn every frame (about 11,600 draws against 1,200 without it). Never set that flag on the player.
2. The ground was cut into 4,476 separate 64-unit tiles. It is now one continuous mesh: heights on a 256-unit grid, each square cut into two triangles, each triangle one plane through its corners (`TERRAIN_BLOCK` in make_e1m1.py; cut cells are `Level.split` in levelkit.py).

## Testing notes
- The pane inside the desktop app is throttled when hidden and cannot be used to measure.
- The loader keeps the game file in the browser's storage under its file name. Tests must start from an empty browser profile, and `make_site.py` names the game file by its hash so players get new builds.
- `webbench.py <scratch folder> "<query>,<query>" [edge flags]` runs each query for 36 s and prints 5-second windows.
