"""V4 長跑測試（10 分鐘，SwiftShader 軟體算圖）：首頁一直播放；每 45 秒切到一般登入再返回；每 2 分鐘進大廳再回首頁（3D 釋放與重建）。
每 30 秒記錄 JS heap、演出循環數、粒子數、3D 建立/釋放次數、頁面錯誤。python3 title4_soak.py URL OUT.json [minutes]"""
import sys, json, time
from playwright.sync_api import sync_playwright
URL, OUT = sys.argv[1], sys.argv[2]; MIN = float(sys.argv[3]) if len(sys.argv) > 3 else 10
ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist', '--enable-unsafe-swiftshader', '--enable-precise-memory-info']
HOOK = """window.__g3c = 1; window.__g3d = 0; const _w = setInterval(() => { if (window.TITLE3D_V4 && !TITLE3D_V4.__h) { const c = TITLE3D_V4.create; TITLE3D_V4.create = async o => { const g = await c(o); __g3c++; const d = g.dispose; g.dispose = () => { __g3d++; d(); }; return g; }; TITLE3D_V4.__h = 1; } }, 20);"""
log = []
with sync_playwright() as p:
    b = p.chromium.launch(args=ARGS); pg = b.new_page(viewport={'width': 390, 'height': 844}); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.add_init_script(HOOK)
    pg.goto(URL); pg.wait_for_function('V4.state==="on"', timeout=180000)
    pg.evaluate("V4.setTier = function(t){}")   # software GL is slow: keep the watchdog from stepping down (this run is about leaks, not speed)
    t0 = time.time(); last_login = last_lobby = t0; last_log = 0
    while time.time() - t0 < MIN * 60:
        now = time.time()
        if now - last_login > 45: pg.evaluate("AUTH.set('login')"); pg.wait_for_timeout(1500); pg.evaluate("AUTH.set('select')"); last_login = now
        if now - last_lobby > 120:
            pg.evaluate("AUTH.bindMode = true; AUTH.set('register'); go(lobbyScene)"); pg.wait_for_function('scene===lobbyScene', timeout=60000); pg.wait_for_timeout(2000)
            pg.evaluate("AUTH.bindMode = false; go(titleScene)"); pg.wait_for_function('scene===titleScene && V4.state==="on"', timeout=120000); pg.evaluate("AUTH.set('select')"); last_lobby = now
        if now - last_log >= 30:
            s = pg.evaluate("({heapMB: performance.memory ? +(performance.memory.usedJSHeapSize/1048576).toFixed(1) : null, g3c: __g3c, g3d: __g3d, st: V4.g3 ? V4.g3.state() : null, panels: document.querySelectorAll('#v4p').length})")
            s['t'] = round(now - t0); log.append(s); print(json.dumps({k: s[k] for k in ('t', 'heapMB', 'g3c', 'g3d', 'panels')}), 'cycle', s['st'] and s['st']['cycle'], 'particles', s['st'] and s['st']['particles'], flush=True); last_log = now
        pg.wait_for_timeout(1000)
    b.close()
json.dump({'log': log, 'errors': errs}, open(OUT, 'w'), indent=1); print('errors', errs[:3])
