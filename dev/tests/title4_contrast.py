"""V4 文字對比（WCAG）：每個文字元素取前景色，背景用截圖中元素範圍最亮與最暗的像素（動畫明暗變化的最差情況），
並在 14 秒時間軸的 6 個時間點各量一次。python3 title4_contrast.py URL"""
import sys, json
from playwright.sync_api import sync_playwright
from PIL import Image
URL = sys.argv[1]
ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist', '--enable-unsafe-swiftshader']
def lum(c):
    def ch(v): v /= 255; return v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4
    return .2126 * ch(c[0]) + .7152 * ch(c[1]) + .0722 * ch(c[2])
def cr(a, b): la, lb = lum(a), lum(b); return (max(la, lb) + .05) / (min(la, lb) + .05)
worst = {}
with sync_playwright() as p:
    b = p.chromium.launch(args=ARGS); pg = b.new_page(viewport={'width': 390, 'height': 844})
    pg.add_init_script("addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');s.textContent='.firebase-emulator-warning{display:none!important}';document.head.appendChild(s)})")
    pg.goto(URL + '?v4test=1'); pg.wait_for_function('V4.state==="on" && V4.essReady && FB.restored!==undefined', timeout=180000); pg.wait_for_timeout(800)
    pg.evaluate('V4.freeze = true')
    for t in (0.5, 3.6, 4.7, 5.1, 5.6, 9):
        pg.evaluate(f'V4.g3.seek({t}); V4.g3.frame(1/24)'); pg.wait_for_timeout(200)
        # background only: hide the glyphs (transparent text), keep boxes, borders and the panel glass
        pg.evaluate("document.body.classList.add('qa-notext'); if(!document.getElementById('qa-css')){const s=document.createElement('style');s.id='qa-css';s.textContent='body.qa-notext #v4p *, body.qa-notext #v4f *{color:transparent!important;text-shadow:none!important;text-decoration-color:transparent!important}';document.head.appendChild(s)}")
        pg.wait_for_timeout(150); pg.screenshot(path='/tmp/ctr.png'); im = Image.open('/tmp/ctr.png').convert('RGB'); pg.evaluate("document.body.classList.remove('qa-notext')")
        els = pg.evaluate("""[...document.querySelectorAll('#v4p button, #v4p p, #v4f span, #v4f button')].filter(e=>e.offsetParent).map(e=>{const r=e.getBoundingClientRect(),cs=getComputedStyle(e);
          return {k:(e.dataset.a||e.tagName)+':'+e.textContent.trim().slice(0,8), fg:cs.color, box:[r.left,r.top,r.right,r.bottom].map(Math.round)}})""")
        for e in els:
            fg = [int(x) for x in e['fg'][e['fg'].find('(') + 1:e['fg'].find(')')].split(',')[:3]]
            x0, y0, x1, y1 = e['box']; inset = 4     # inside the box, away from borders / rounded corners
            bg = [im.getpixel((x, y)) for x in range(max(0, x0 + inset), min(im.width, x1 - inset), 2) for y in range(max(0, y0 + inset), min(im.height, y1 - inset), 2)]
            bg.sort(key=lum); lo, hi = bg[len(bg) // 50], bg[-1 - len(bg) // 50]      # 2nd / 98th percentile = worst real background
            r = min(cr(fg, hi), cr(fg, lo))
            worst[e['k']] = min(worst.get(e['k'], 99), r)
    b.close()
for k, v in worst.items(): print(('PASS' if v >= 4.5 else 'FAIL'), k, round(v, 2))
