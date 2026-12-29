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
