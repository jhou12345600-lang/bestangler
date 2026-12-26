"""V4 靜態海報：用跟即時版同一個場景（待機的女孩、平靜湖面）算圖，給「沒有 WebGL／3D 載入失敗」時與 HTML 首屏用。
海報涵蓋整個可能看得到的範圍（安全區、高手機下方的湖面、寬螢幕右邊的對岸）：
  poster_m／poster_ms：舞台邏輯 x 0..720、y -150..1700（900 x 2312）；poster_d：x -160..3110、y -120..1360（3270 x 1480）
python3 title4_posters.py URL OUT_DIR   （URL 要帶 ?v4test=1，保留 WebGL 畫面）"""
import sys, base64
from playwright.sync_api import sync_playwright
URL, OUT = sys.argv[1], sys.argv[2].rstrip('/') + '/'
ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist', '--enable-unsafe-swiftshader']
JOBS = (('poster_m', 390, 844, 900, 2312, (0, -150, 720, 1850)), ('poster_ms', 375, 667, 900, 2312, (0, -150, 720, 1850)),
        ('poster_d', 1366, 768, 3270, 1480, (-160, -120, 3270, 1480)))
with sync_playwright() as p:
    b = p.chromium.launch(args=ARGS)
    for name, vw, vh, cw, ch, V in JOBS:
        pg = b.new_page(viewport={'width': vw, 'height': vh})
        pg.goto(URL); pg.wait_for_function('V4.state==="on"', timeout=180000); pg.wait_for_timeout(800)
        d = pg.evaluate(f"""(()=>{{ V4.freeze = true; const g = V4.g3; g.setTier('high'); const L = V4.lay(); g.setLayout(L, A.tex['img:' + L.bgKey]);
            g.resize({cw}, {ch}, LW, 1280, 1, {{ x: {V[0]}, y: {V[1]}, w: {V[2]}, h: {V[3]} }}); g.still(.6); return [L.kind, L.short, LW, V4.canvas.toDataURL('image/png')]; }})()""")
        open(OUT + name + '.png', 'wb').write(base64.b64decode(d[3].split(',')[1])); print(name, d[:3]); pg.close()
    b.close()
