"""Assemble the browser version: web/site/, ready to be served as static files
(GitHub Pages or any plain host).

Needs the UZDoom WebAssembly port built in web/port/build-wasm (see
docs/WEB.md) and the game file from tools/package.py.

GitHub Pages cannot send the two cross-origin isolation headers the engine's
threads need, so the page registers a small service worker (coi.js) that adds
them to every response, then reloads once.
"""
import hashlib
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / "web" / "port" / "build-wasm"
GAME = ROOT / "dist" / "Operation Crucifix" / "crucifix.ipk3"
SITE = ROOT / "web" / "site"

ENGINE = ["uzdoom.js", "uzdoom.wasm", "uzdoom-melt.js", "uzdoom-touch.js", "uzdoom.pk3",
          "game_support.pk3", "brightmaps.pk3", "lights.pk3", "game_widescreen_gfx.pk3"]

WORKER = """// Adds the cross-origin isolation headers a plain static host cannot send.
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (e) => e.waitUntil(self.clients.claim()));
self.addEventListener("fetch", (e) => {
  const r = e.request;
  if (r.cache === "only-if-cached" && r.mode !== "same-origin") return;
  e.respondWith(fetch(r).then((res) => {
    if (res.status === 0) return res;
    const h = new Headers(res.headers);
    h.set("Cross-Origin-Opener-Policy", "same-origin");
    h.set("Cross-Origin-Embedder-Policy", "require-corp");
    h.set("Cross-Origin-Resource-Policy", "cross-origin");
    return new Response(res.body, { status: res.status, statusText: res.statusText, headers: h });
  }));
});
"""

BOOT = """<script>
// Start Operation Crucifix directly, and make the page cross-origin isolated on hosts that send no headers.
(function () {
  var q = new URLSearchParams(location.search);
  document.documentElement.setAttribute("data-isolated", String(window.crossOriginIsolated));
  if (q.get("iwad") !== "GAMEFILE") { q.set("iwad", "GAMEFILE"); q.set("nomelt", "1"); location.replace(location.pathname + "?" + q); return; }
  if (!window.crossOriginIsolated && "serviceWorker" in navigator) {
    navigator.serviceWorker.register("coi.js").then(function (reg) {
      if (!navigator.serviceWorker.controller || reg.installing || reg.waiting) {
        navigator.serviceWorker.addEventListener("controllerchange", function () { location.reload(); });
        if (reg.active && !navigator.serviceWorker.controller) location.reload();
      }
    });
  }
})();
</script>"""

FOOT = ('<p style="position:fixed;left:8px;bottom:4px;margin:0;font:11px sans-serif;opacity:.55;color:#ccc;z-index:5">'
        'Engine: <a style="color:#ccc" href="https://github.com/abootnet/uzdoom-wasm">UZDoom WebAssembly port</a>, '
        'GPLv3, with <a style="color:#ccc" href="engine-changes.patch">our changes</a>. <a style="color:#ccc" href="LICENSE.txt">Licence</a></p>')


def main():
    if SITE.exists():
        shutil.rmtree(SITE)
    (SITE / "soundfonts").mkdir(parents=True)
    for name in ENGINE:
        shutil.copy2(BUILD / name, SITE / name)
    shutil.copy2(BUILD / "soundfonts" / "uzdoom.sf2", SITE / "soundfonts" / "uzdoom.sf2")
    # The loader keeps the game file in the browser's storage under its name, so a
    # new build needs a new name or returning players keep the old game.
    game = "crucifix-" + hashlib.sha1(GAME.read_bytes()).hexdigest()[:8] + ".ipk3"
    shutil.copy2(GAME, SITE / game)
    if (ROOT / "docs" / "web-engine.patch").exists():
        shutil.copy2(ROOT / "docs" / "web-engine.patch", SITE / "engine-changes.patch")
    shutil.copy2(ROOT / "web" / "port" / "LICENSE", SITE / "LICENSE.txt")
    (SITE / "coi.js").write_text(WORKER)
    (SITE / ".nojekyll").write_text("")

    loader = (ROOT / "web" / "port" / "web" / "uzdoom-loader.js").read_text(encoding="utf-8")
    old = "'doom.wad':  '/private/doom.wad',"
    assert old in loader
    loader = loader.replace(old, f"'{game}': '{game}',\n    " + old, 1)
    (SITE / "uzdoom-loader.js").write_text(loader, encoding="utf-8")

    page = (BUILD / "uzdoom.html").read_text(encoding="utf-8")
    assert "<head>" in page and "</body>" in page
    page = page.replace("<title>UZDoom WASM</title>", "<title>Operation Crucifix</title>")
    page = page.replace("<head>", "<head>" + BOOT.replace("GAMEFILE", game), 1).replace("</body>", FOOT + "</body>", 1)
    (SITE / "index.html").write_text(page, encoding="utf-8")
    size = sum(f.stat().st_size for f in SITE.rglob("*") if f.is_file())
    print(f"{SITE}  {size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
