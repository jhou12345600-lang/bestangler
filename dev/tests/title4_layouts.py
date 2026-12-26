"""V4 版面矩陣（Chromium 模擬尺寸，不是實機）：每個尺寸截圖並檢查
標誌／女孩／魚（最高點）／登入面板不互相重疊、標誌完整在畫面內、按鈕至少 44 CSS px 且整顆可見、文字至少 14 CSS px。
python3 title4_layouts.py URL OUT_DIR"""
import sys, json, io
from PIL import Image
from playwright.sync_api import sync_playwright
URL, OUT = sys.argv[1], sys.argv[2].rstrip('/') + '/'
ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist', '--enable-unsafe-swiftshader']
SIZES = [(320, 568, True), (360, 640, True), (375, 667, True), (390, 844, True), (412, 915, True), (430, 932, True), (360, 800, True),
         (768, 1024, True), (820, 1180, True), (1024, 768, True), (1280, 800, False), (1366, 768, False), (1920, 1080, False), (2560, 1080, False),
         (844, 390, True), (667, 375, True)]
R = []
def inter(a, b): return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])
with sync_playwright() as p:
    b = p.chromium.launch(args=ARGS)
    for w, h, mob in SIZES:
        ctx = b.new_context(viewport={'width': w, 'height': h}, is_mobile=mob and w < 800, has_touch=mob)
        pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.add_init_script("addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');s.textContent='.firebase-emulator-warning{display:none!important}';document.head.appendChild(s)})")
        pg.goto(URL); pg.wait_for_function('typeof V4!=="undefined" && scene===titleScene && V4.panel && FB.restored!==undefined && V4.essReady', timeout=180000)
        try: pg.wait_for_function('V4.state==="on"', timeout=60000)
        except Exception: pass
        pg.wait_for_timeout(1200)
        m = pg.evaluate("""(()=>{
          const L = V4.lay(), sr = stage.getBoundingClientRect(), k = sr.width / LW, lm = A.man.img['title4-logo'];
          const lh = L.logo.h, lw = lh * lm.w / lm.h, lx = L.logo.cx !== undefined ? L.logo.cx - lw / 2 : L.logo.x;
          const logo = [lx, L.logo.y, lx + lw, L.logo.y + lh];
          const girl = [L.feet[0] - L.girlH * .2, L.feet[1] - L.girlH * 1.02, L.feet[0] + L.girlH * .2, L.feet[1]];
          const toL = r => [(r.left - sr.left) / k, (r.top - sr.top) / k, (r.right - sr.left) / k, (r.bottom - sr.top) / k];
          const pr = V4.panel.getBoundingClientRect(), panel = toL(pr);
          const T = V4.g3 ? V4.g3.timeline() : null; let fish = null;
          if (V4.g3) { const bs = []; for (let t = T.breach; t < T.breach + T.air; t += .05) { const q = V4.g3.fishBoxAt(t); if (q) bs.push(q); } fish = [Math.min(...bs.map(b=>b[0])), Math.min(...bs.map(b=>b[1])), Math.max(...bs.map(b=>b[2])), Math.max(...bs.map(b=>b[3]))]; }
          const btns = [...document.querySelectorAll('#v4p button, #v4f button')].filter(b => b.offsetParent).map(b => { const r = b.getBoundingClientRect(); return { a: b.dataset.a, h: Math.round(r.height), vis: r.top >= 0 && r.bottom <= innerHeight + .5 && r.left >= 0 && r.right <= innerWidth + .5 }; });
          const fonts = [...document.querySelectorAll('#v4p button, #v4p p, #v4f span')].filter(e => e.offsetParent).map(e => parseFloat(getComputedStyle(e).fontSize));
          return { kind: L.kind, LW, stage: [Math.round(sr.width), Math.round(sr.height)], logo, girl, panel, fish, btns, minFont: Math.min(...fonts), tier: V4.tier, state: V4.state,
            logoInside: logo[0] >= 0 && logo[2] <= LW && logo[1] >= 0, panelScroll: V4.panel.scrollHeight > V4.panel.clientHeight + 1,
            g3cover: (() => { const r = V4.cv.getBoundingClientRect(); return r.left <= 0 && r.top <= 0 && r.right >= innerWidth - .5 && r.bottom >= innerHeight - .5; })() };
        })()""")
        o = []
        if m['g3cover'] is False: o.append('canvas does not cover the window')
        if inter(m['logo'], m['panel']): o.append('logo×panel')
        if inter(m['girl'], m['logo']): o.append('girl×logo')
        if m['fish']:
            if inter(m['fish'], m['logo']): o.append('fish×logo')
            if inter(m['fish'], m['panel']): o.append('fish×panel')
            if inter(m['fish'], m['girl']): o.append('fish×girl')
        if m['girl'][3] > m['panel'][1] + 6 and inter(m['girl'], m['panel']): o.append('girl×panel')
        small = [b for b in m['btns'] if b['h'] < 44 and b['a'] != 'motion']; hidden = [b['a'] for b in m['btns'] if not b['vis']]
        ok = not o and not small and not hidden and m['logoInside'] and m['minFont'] >= 14 and not errs
        name = f'{w}x{h}'; png = pg.screenshot(path=OUT + f'layout_{name}.png')
        # the picture must fill the whole window: no page background, no flat letterbox band at any edge
        im = Image.open(io.BytesIO(png)).convert('RGB'); W, H = im.size
        edge = [im.getpixel((int(x * (W - 1)), int(y * (H - 1)))) for x, y in [(0, 0), (.5, 0), (1, 0), (0, .5), (1, .5), (0, 1), (1, 1), (.02, .3), (.98, .3), (.5, .02)]]
        field = [px for px in edge if px[0] < 40 and px[1] < 70 and px[2] < 70]
        def flat(box):
            c = im.crop(box).convert('L').resize((40, 4)); v = list(c.getdata()); return max(v) - min(v) < 3
        bands = [n for n, bx in [('top', (0, 0, W, max(2, H // 40))), ('left', (0, 0, max(2, W // 40), H)), ('right', (W - max(2, W // 40), 0, W, H))] if flat(bx)]
        if field: o.append('page background visible')
        if bands: o.append('flat band ' + '/'.join(bands))
        ok = ok and not field and not bands
        R.append({'size': name, 'result': 'PASS' if ok else 'FAIL', 'overlaps': o, 'small_buttons': small, 'hidden_buttons': hidden, 'min_font_px': m['minFont'], 'panel_scrolls': m['panelScroll'], 'kind': m['kind'], 'tier': m['tier'], 'errors': errs[:2]})
        print(R[-1]['result'], name, json.dumps({k: R[-1][k] for k in ('overlaps', 'small_buttons', 'hidden_buttons', 'min_font_px', 'panel_scrolls', 'kind')}, ensure_ascii=False), flush=True)
        ctx.close()
    b.close()
json.dump(R, open(OUT + 'layouts.json', 'w'), ensure_ascii=False, indent=1)
