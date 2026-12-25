# catch screen for each girl at 960x540, 1280x720 and 390x844, small and big fish, after t seconds of the performance
# python3 catch_layout.py URL OUT.jpg [chars] [times]
import sys, json
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw
ARGS=['--use-gl=angle','--use-angle=swiftshader','--enable-webgl','--ignore-gpu-blocklist','--enable-unsafe-swiftshader']
URL, OUT = sys.argv[1], sys.argv[2]
CH = (sys.argv[3] if len(sys.argv) > 3 else 'giloria,ruolan,kaori,g').split(',')
VPS = [(960, 540), (1280, 720), (390, 844)]
FISH = [('carp', 30), ('giantgrouper', 160)]
rows = []
with sync_playwright() as p:
    b = p.chromium.launch(args=ARGS)
    for vw, vh in VPS:
        pg = b.new_page(viewport={'width': vw, 'height': vh}); ev = pg.evaluate; errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(URL); pg.wait_for_function('typeof titleScene !== "undefined" && titleScene.ready', timeout=180000)
        row = []
        for c in CH:
            for sp, ln in FISH:
                ev(f"S.char = '{c}'; S.charPicked = true")
                ev(f"(async () => {{ await ensure(catchAssets(S.char).concat(['anim:hang-{sp}', 'anim:catchwater', 'anim:fireworks', 'img:catch-BG-sky', 'img:catch-BG-water', 'img:catch-BG-shore', 'img:catch-BG-boat', 'img:catch-UI-right-board', 'img:catch-UI-down-board', 'img:win-lightwheel', 'img:catch-win'])); }})()")
                pg.wait_for_timeout(1500)
                ev(f"go(catchScene, {{ sp: '{sp}', len: {ln}, kg: fishKg('{sp}', {ln}), stars: 4, silver: 10, gold: 0, ep: 20, golden: false, record: {ln}, newRecord: true, pond: 1, secs: 9 }})")
                pg.wait_for_function('scene === catchScene && fade === 0', timeout=30000); pg.wait_for_timeout(2600)
                pg.screenshot(path='/tmp/cl.jpg', type='jpeg', quality=85)
                im = Image.open('/tmp/cl.jpg'); im.thumbnail((360, 300)); ImageDraw.Draw(im).text((3, 3), f'{c} {sp} {vw}x{vh}', fill='yellow'); row.append(im)
        print(vw, vh, 'errors', errs[:3]); pg.close(); rows.append(row)
    b.close()
W = sum(i.width for i in rows[0]) ; Hh = sum(max(i.height for i in r) for r in rows)
o = Image.new('RGB', (max(sum(i.width for i in r) for r in rows), Hh)); y = 0
for r in rows:
    x = 0
    for i in r: o.paste(i, (x, y)); x += i.width
    y += max(i.height for i in r)
o.save(OUT, quality=85)
