# before / after: pond load time, JS heap, and frame time (median / p95 of the game's own frame work, measured by
# timing the loop's work inside requestAnimationFrame) — same machine, same steps: idle 3 s, walk, cast, wait.
# python3 perf.py URL CHAR
import sys, json, time
from playwright.sync_api import sync_playwright
ARGS=['--use-gl=angle','--use-angle=swiftshader','--enable-webgl','--ignore-gpu-blocklist','--enable-unsafe-swiftshader']
URL, CH = sys.argv[1], sys.argv[2]
with sync_playwright() as p:
    b = p.chromium.launch(args=ARGS + ['--enable-precise-memory-info']); pg = b.new_page(viewport={'width': 1280, 'height': 720}); ev = pg.evaluate
    pg.goto(URL); pg.wait_for_function('typeof titleScene !== "undefined" && titleScene.ready', timeout=180000)
    ev(f"S.char = '{CH}'; S.charPicked = true")
    t0 = time.time(); ev("enterPond(PONDS.find(q=>q.id===1), true)"); pg.wait_for_function('scene === pond && fade === 0', timeout=180000); load = time.time() - t0
    ev('modals.length = 0')
    # time each animation frame's callbacks: a high-priority rAF marks the start, a late one the end
    ev("""window.__ft = []; (function mark() { requestAnimationFrame(t0 => { const s = performance.now(); requestAnimationFrame(mark);
         setTimeout(() => {}, 0); queueMicrotask(() => {}); window.__s = s; }); })();
         const _r = window.requestAnimationFrame; """)
    # measure: wrap the scene's draw for the pond
    ev("""(() => { const d = pond.draw.bind(pond), u = pond.update.bind(pond); pond.draw = (...a) => { const s = performance.now(); const r = d(...a); window.__ft.push(performance.now() - s + (window.__ut || 0)); return r; };
         pond.update = (...a) => { const s = performance.now(); const r = u(...a); window.__ut = performance.now() - s; return r; }; })()""")
    pg.wait_for_timeout(3000); pg.keyboard.down('ArrowRight'); pg.wait_for_timeout(1500); pg.keyboard.up('ArrowRight'); pg.wait_for_timeout(800)
    ev("pond.tackleOk = () => null; pond.startCast(.6)"); pg.wait_for_timeout(4000)
    ft = ev('window.__ft'); mem = ev('performance.memory ? performance.memory.usedJSHeapSize : 0')
    ft = sorted(ft); med = ft[len(ft) // 2] if ft else 0; p95 = ft[int(len(ft) * .95)] if ft else 0
    print(json.dumps({'url': URL, 'char': CH, 'load_s': round(load, 2), 'frames': len(ft), 'frame_ms_median': round(med, 2), 'frame_ms_p95': round(p95, 2), 'heap_mb': round(mem / 1e6, 1)}))
    b.close()
