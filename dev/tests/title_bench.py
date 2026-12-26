"""登入首頁基準量測（headless Chromium＋SwiftShader 軟體算圖；不是實機）。
python3 title_bench.py URL OUT_PREFIX [throttle]   throttle = 冷快取＋10 Mbps/RTT 100 ms＋CPU 4 倍降速
每個尺寸：開到首頁可操作的時間、LCP、CLS、傳輸量、console 錯誤、失敗請求、5 秒影格間隔、截圖。結果寫 OUT_PREFIX.json。"""
import sys, json, time
from playwright.sync_api import sync_playwright
URL, OUT = sys.argv[1], sys.argv[2]; THR = len(sys.argv) > 3 and sys.argv[3] == 'throttle'
ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist', '--enable-unsafe-swiftshader']
VPS = [('mobile_390x844', 390, 844, 2, True), ('desktop_1366x768', 1366, 768, 1, False)]
OBS = """window.__m={lcp:0,cls:0};try{new PerformanceObserver(l=>{for(const e of l.getEntries())__m.lcp=e.startTime}).observe({type:'largest-contentful-paint',buffered:true});
new PerformanceObserver(l=>{for(const e of l.getEntries())if(!e.hadRecentInput)__m.cls+=e.value}).observe({type:'layout-shift',buffered:true});}catch(e){}"""
res = {}
with sync_playwright() as p:
    b = p.chromium.launch(args=ARGS)
    for name, w, h, dsf, mob in VPS:
        ctx = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=dsf, is_mobile=mob, has_touch=mob)
        pg = ctx.new_page(); errs, bad = [], []
        pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None); pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('requestfailed', lambda r: bad.append('failed ' + r.url)); pg.on('response', lambda r: bad.append(f'{r.status} {r.url}') if r.status >= 400 else None)
        pg.add_init_script(OBS)
        pg.add_init_script("addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');s.textContent='.firebase-emulator-warning{display:none!important}';document.head.appendChild(s)})")   # test-only emulator banner (not on the site)
        cdp = ctx.new_cdp_session(pg); cdp.send('Network.enable'); cdp.send('Network.setCacheDisabled', {'cacheDisabled': True})
        if THR:
            cdp.send('Network.emulateNetworkConditions', {'offline': False, 'latency': 100, 'downloadThroughput': 10e6 / 8, 'uploadThroughput': 5e6 / 8})
            cdp.send('Emulation.setCPUThrottlingRate', {'rate': 4})
        t0 = time.time(); pg.goto(URL, wait_until='domcontentloaded')
        pg.wait_for_function('typeof scene!=="undefined" && scene===titleScene', timeout=600000); t_title = time.time() - t0
        pg.wait_for_function('(typeof V4!=="undefined" && V4.on) ? V4.essReady : titleScene.ready', timeout=600000); t_cta = time.time() - t0   # login buttons usable
        pg.wait_for_function('titleScene.ready', timeout=600000); t_ready = time.time() - t0
        pg.wait_for_timeout(3000)
        if THR: cdp.send('Emulation.setCPUThrottlingRate', {'rate': 1})
        fr = pg.evaluate("""new Promise(r=>{const T=[];let l=performance.now();function f(t){T.push(t-l);l=t;if(T.length<300&&performance.now()-T0<5000)requestAnimationFrame(f);else{T.shift();T.sort((a,b)=>a-b);r({n:T.length,fps:+(1000/(T.reduce((a,b)=>a+b,0)/T.length)).toFixed(1),med:+T[T.length>>1].toFixed(1),p95:+T[Math.floor(T.length*.95)].toFixed(1)})}}const T0=performance.now();requestAnimationFrame(f)})""")
        m = pg.evaluate("""(()=>{const rs=performance.getEntriesByType('resource');let tb=0;for(const r of rs)tb+=r.transferSize||0;const nav=performance.getEntriesByType('navigation')[0];
          const gl=document.createElement('canvas').getContext('webgl2');return {lcp_ms:Math.round(__m.lcp),cls:+__m.cls.toFixed(4),transfer_kb:Math.round((tb+(nav?nav.transferSize:0))/1024),requests:rs.length+1,webgl2:!!gl,
          title3d:(typeof V4!=='undefined'&&V4.on)?('v4:'+V4.tier+':'+V4.state):(typeof titleAnim!=='undefined'?(titleAnim.g3state||titleAnim.mode||''):'n/a')}})()""")
        pg.screenshot(path=f'{OUT}_{name}.png')
        res[name] = dict(m, t_title_s=round(t_title, 2), t_cta_s=round(t_cta, 2), t_ready_s=round(t_ready, 2), frames=fr, console_errors=errs[:8], bad_requests=bad[:8], throttled=THR)
        print(name, json.dumps(res[name], ensure_ascii=False)); ctx.close()
    b.close()
json.dump(res, open(OUT + '.json', 'w'), ensure_ascii=False, indent=1)
