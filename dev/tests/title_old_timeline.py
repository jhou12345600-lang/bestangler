"""原版首頁（精靈表）逐格錄影，固定時鐘，與 title4_timeline.py 同長度同視窗對照。python3 title_old_timeline.py URL OUT.mp4 W H [seconds]"""
import sys, os, shutil, subprocess
from playwright.sync_api import sync_playwright
URL, OUT, W, H = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); SEC = float(sys.argv[5]) if len(sys.argv) > 5 else 14
ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist', '--enable-unsafe-swiftshader']
D = '/tmp/tlo_' + os.path.basename(OUT); shutil.rmtree(D, ignore_errors=True); os.makedirs(D)
with sync_playwright() as p:
    b = p.chromium.launch(args=ARGS); pg = b.new_page(viewport={'width': W, 'height': H})
    pg.goto(URL); pg.wait_for_function('typeof titleScene!=="undefined" && titleScene.ready && titleAnim.ready()', timeout=180000); pg.wait_for_timeout(800)
    pg.evaluate("window.__u = titleAnim.update.bind(titleAnim); titleAnim.update = () => {}; titleAnim.fade = 1; titleAnim.gx = titleAnim.X0 + 40; titleAnim.gdir = 1; titleAnim.fs = 0; titleAnim.ft = 0")
    for i in range(int(SEC * 24)):
        pg.evaluate("__u(1/24)"); pg.wait_for_timeout(15); pg.screenshot(path=f'{D}/{i:04d}.jpg', type='jpeg', quality=88)
    b.close()
subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-framerate', '24', '-i', f'{D}/%04d.jpg', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', OUT], check=True); print('ok', OUT)
