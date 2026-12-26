"""V4 靜態海報：用跟即時版同一個場景（待機的女孩、平靜湖面）算一張圖，給「減少動態／沒有 WebGL／低效能」時用。
python3 title4_posters.py URL OUT_DIR  → OUT_DIR/poster_m.png（1080x1920）、poster_d.png（2843x1600）"""
import sys, base64
from playwright.sync_api import sync_playwright
URL, OUT = sys.argv[1], sys.argv[2].rstrip('/') + '/'
ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist', '--enable-unsafe-swiftshader']
with sync_playwright() as p:
    b = p.chromium.launch(args=ARGS)
    for name, vw, vh, cw, ch, LWd in (('poster_m', 390, 844, 1080, 1920, 720), ('poster_d', 1366, 768, 2843, 1600, 2275)):
        pg = b.new_page(viewport={'width': vw, 'height': vh})
        pg.goto(URL); pg.wait_for_function('V4.state==="on"', timeout=180000); pg.wait_for_timeout(800)
        d = pg.evaluate(f"""(()=>{{ const g = V4.g3; g.setTier('high'); const L = V4.lay(); g.setLayout(L); g.resize({cw}, {ch}, {LWd}, 1280, 1);
            g.still(.6); return V4.canvas.toDataURL('image/png'); }})()""")
        open(OUT + name + '.png', 'wb').write(base64.b64decode(d.split(',')[1])); print(name); pg.close()
    b.close()
