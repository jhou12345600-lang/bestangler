"""互動延遲（實驗室代理 INP，不是真實用戶 RUM）：CPU 4 倍降速下，按「一般登入」「返回」各 5 次，Event Timing 的 duration（輸入到下一次畫面）。"""
import sys, json, statistics as st
from playwright.sync_api import sync_playwright
URL = sys.argv[1]
ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist', '--enable-unsafe-swiftshader']
with sync_playwright() as p:
    b = p.chromium.launch(args=ARGS); ctx = b.new_context(viewport={'width': 390, 'height': 844}, has_touch=True); pg = ctx.new_page()
    pg.add_init_script("window.__ev=[];new PerformanceObserver(l=>{for(const e of l.getEntries())if(e.name==='click'||e.name==='pointerup')__ev.push(Math.round(e.duration))}).observe({type:'event',durationThreshold:16,buffered:true});addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');s.textContent='.firebase-emulator-warning{display:none!important}';document.head.appendChild(s)})")
    pg.goto(URL); pg.wait_for_function('V4.essReady && FB.restored!==undefined && scene===titleScene', timeout=180000); pg.wait_for_timeout(1500)
    cdp = ctx.new_cdp_session(pg); cdp.send('Emulation.setCPUThrottlingRate', {'rate': 4})
    for i in range(5):
        pg.click('#v4p [data-a="login"]:visible'); pg.wait_for_timeout(500); pg.click('#v4p [data-a="toSel"]:visible'); pg.wait_for_timeout(500)
    ev = pg.evaluate('__ev'); b.close()
print(json.dumps({'events_over_16ms': ev, 'median': st.median(ev) if ev else '<16', 'worst': max(ev) if ev else '<16', 'state': 'measured with the 3D scene running (software GL), CPU x4'}))
