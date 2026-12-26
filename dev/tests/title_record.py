"""即時錄影首頁 N 秒（Playwright 錄影，SwiftShader 軟體算圖，不是實機）。python3 title_record.py URL OUT.mp4 W H SECONDS [init_js]"""
import sys, os, shutil, subprocess, glob
from playwright.sync_api import sync_playwright
URL, OUT, W, H, SEC = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), float(sys.argv[5]); INIT = sys.argv[6] if len(sys.argv) > 6 else ''
ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist', '--enable-unsafe-swiftshader']
D = '/tmp/rec_' + os.path.basename(OUT); shutil.rmtree(D, ignore_errors=True)
with sync_playwright() as p:
    b = p.chromium.launch(args=ARGS)
    # warm up (assets cached), then record from the moment the title is ready
    ctx = b.new_context(viewport={'width': W, 'height': H}, record_video_dir=D, record_video_size={'width': W, 'height': H})
    pg = ctx.new_page()
    if INIT: pg.add_init_script(INIT)
    pg.goto(URL); pg.wait_for_function('typeof titleScene!=="undefined" && titleScene.ready', timeout=300000)
    t0 = pg.evaluate('performance.now()'); pg.wait_for_timeout(int(SEC * 1000) + 1500)
    lead = pg.evaluate('performance.now()') - t0
    vid = pg.video.path(); ctx.close(); b.close()
# trim: keep the last SEC seconds
dur = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', vid]).decode().strip())
subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-ss', str(max(0, dur - SEC - .2)), '-i', vid, '-t', str(SEC), '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '22', '-pix_fmt', 'yuv420p', '-an', OUT], check=True)
print('recorded', OUT)
