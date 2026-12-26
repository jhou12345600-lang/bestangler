"""V4 時間軸逐格錄影（固定時鐘、固定 seed；SwiftShader 軟體算圖）。python3 title4_timeline.py URL OUT.mp4 W H [seconds]
同時記錄每一格的女孩注視權重、魚的位置、粒子數，寫到 OUT.json（檢查事件順序、出水/入水同步、10 次循環不累積）。"""
import sys, json, os, shutil, subprocess
from playwright.sync_api import sync_playwright
URL, OUT, W, H = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); SEC = float(sys.argv[5]) if len(sys.argv) > 5 else 14
ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist', '--enable-unsafe-swiftshader']
D = '/tmp/tl_' + os.path.basename(OUT); shutil.rmtree(D, ignore_errors=True); os.makedirs(D)
log = []
with sync_playwright() as p:
    b = p.chromium.launch(args=ARGS); pg = b.new_page(viewport={'width': W, 'height': H}); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.add_init_script("addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');s.textContent='.firebase-emulator-warning{display:none!important}';document.head.appendChild(s)})")   # test-only emulator banner
    pg.goto(URL + ('&' if '?' in URL else '?') + 'v4test=1'); pg.wait_for_function('V4.state==="on"', timeout=180000); pg.wait_for_timeout(800)
    pg.evaluate("V4.freeze = true; V4.setTier('high'); V4.g3.seek(0)")
    n = int(SEC * 24)
    for i in range(n):
        st = pg.evaluate("(()=>{ V4.g3.frame(1/24); return V4.g3.state(); })()")
        pg.wait_for_timeout(15); pg.screenshot(path=f'{D}/{i:04d}.jpg', type='jpeg', quality=88); log.append(st)
    print('errors', errs); b.close()
subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-framerate', '24', '-i', f'{D}/%04d.jpg', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', OUT], check=True)
json.dump(log, open(OUT.rsplit('.', 1)[0] + '.json', 'w')); print('frames', len(log))
