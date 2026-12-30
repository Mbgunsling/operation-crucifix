import subprocess, sys, time, re, os
from pathlib import Path
PORT = Path("C:/Users/Valki/constructs/crucifix/web/port")
BW = PORT / "build-wasm"
S = Path(sys.argv[1]); extra = sys.argv[3:]
runs = sys.argv[2].split(",")
JS = """<script>(function(){
const rep=(o)=>fetch('/report?'+new URLSearchParams(o)).catch(()=>{});
let n=0,last=performance.now(),worst=0,w0=last,win=0;
function fire(){const c=document.querySelector('canvas');if(!c)return;const r=c.getBoundingClientRect();
 for(const t of ['mousedown','mouseup'])c.dispatchEvent(new MouseEvent(t,{bubbles:true,clientX:r.left+r.width/2,clientY:r.top+r.height/2,button:0,buttons:t==='mousedown'?1:0}));}
function f(t){n++;worst=Math.max(worst,t-last);last=t;
 if(t-w0>=5000){rep({win:win++,fps:(n/((t-w0)/1000)).toFixed(1),worst:worst.toFixed(0),title:document.title});n=0;worst=0;w0=t;if(win===3||win===4)fire();}
 requestAnimationFrame(f);}
requestAnimationFrame(f);
setTimeout(()=>{const c=document.createElement('canvas');const gl=c.getContext('webgl2');const e=gl&&gl.getExtension('WEBGL_debug_renderer_info');rep({gpu:e?gl.getParameter(e.UNMASKED_RENDERER_WEBGL):'none',iso:crossOriginIsolated});},500);
})();</script>"""
page = (BW / "uzdoom.html").read_text(encoding="utf-8")
(BW / "bench.html").write_text(page.replace("<head>", "<head>" + JS, 1), encoding="utf-8")
log = open(S / "server.log", "w")
srv = subprocess.Popen([sys.executable, str(PORT / "web" / "serve.py"), "8141"], stdout=log, stderr=subprocess.STDOUT)
time.sleep(2)
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
try:
    import shutil
    for i, q in enumerate(runs):
        shutil.rmtree(S / ("prof%d" % i), ignore_errors=True)
        log.write(f"\n==== RUN {q}\n"); log.flush()
        e = subprocess.Popen([EDGE, "--headless=new", "--no-first-run", "--window-size=1280,800", "--remote-debugging-port=9337",
                              f"--user-data-dir={S / ('prof%d' % i)}", *extra,
                              f"http://localhost:8141/bench.html?nomelt=1&{q}"],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(36)
        subprocess.run(["taskkill", "/PID", str(e.pid), "/T", "/F"], capture_output=True)
        time.sleep(2)
finally:
    srv.terminate(); log.close(); (BW / "bench.html").unlink()
for l in (S / "server.log").read_text(errors="replace").splitlines():
    if l.startswith("===="): print(l)
    m = re.search(r"/report\?(\S+)", l)
    if m: print("  ", m.group(1).replace("&", "  ").replace("+", " ").replace("%28", "(").replace("%29", ")").replace("%2C", ","))
