"""Shop / tackle icons the original art set lacks (官方 2026-11-30 數值表): 5 尺手竿 (SR), 0.2 號線, and a proper 0.5 號線
(the old one reused the 0.4 spool and showed "0.4"). Made from the original icons: the label is cleared and re-lettered,
the colour is shifted. -> OUT/img/ui-extra.webp, an extra atlas page with ui keys tackle-icons/rods/5feet, …/lines/0.2, …/lines/0.5
python3 -I extra_icons.py OUT_DIR"""
import sys, json, colorsys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
OUT = sys.argv[1].rstrip('/') + '/'
man = json.load(open(OUT + 'assets.json'))
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
def icon(k):
    u = man['ui'][k]; f = man['atlas'][u['a']]; at = Image.open(OUT + (f if f.startswith('img/') else 'img/' + f)).convert('RGBA')
    return at.crop((u['x'], u['y'], u['x'] + u['w'], u['y'] + u['h'])), u['s']
def clear(im, box, pick):
    a = np.array(im); x0, y0, x1, y1 = box; sub = a[y0:y1, x0:x1, :3].astype(int)
    m = np.zeros(a.shape[:2], np.uint8); m[y0:y1, x0:x1] = pick(sub).astype(np.uint8) * 255
    m = cv2.dilate(m, np.ones((3, 3), np.uint8), iterations=2)
    a[..., :3] = cv2.inpaint(np.ascontiguousarray(a[..., :3]), m, 4, cv2.INPAINT_TELEA); return Image.fromarray(a)
def letter(im, txt, xy, size, fill, stroke=None, anchor='mm'):
    d = ImageDraw.Draw(im); f = ImageFont.truetype(FONT, size)
    d.text(xy, txt, font=f, fill=fill, anchor=anchor, stroke_width=2 if stroke else 0, stroke_fill=stroke)
def recolor(im, box, cond, rgb):
    a = np.array(im).astype(float); x0, y0, x1, y1 = box; s = a[y0:y1, x0:x1]
    c = cond(s[..., :3]); lum = s[..., :3].mean(-1, keepdims=True) / 255
    s[..., :3] = np.where(c[..., None], np.clip(lum * np.array(rgb) * 1.15, 0, 255), s[..., :3]); a[y0:y1, x0:x1] = s
    return Image.fromarray(a.astype(np.uint8))
def fill_cols(im, box):
    # replace the box by a vertical blend of the rows just above and below it (keeps the spool's left-right shading)
    a = np.array(im).astype(float); x0, y0, x1, y1 = box
    top, bot = a[y0 - 4:y0, x0:x1].mean(0), a[y1:y1 + 4, x0:x1].mean(0)
    for y in range(y0, y1):
        t = (y - y0) / max(1, y1 - y0 - 1); a[y, x0:x1] = top * (1 - t) + bot * t
    return Image.fromarray(a.astype(np.uint8))
def fill_rows(im, box, keep, span=(4, 84)):
    # the tag: the whole label box takes, row by row, the median tag colour from the same row outside the box
    a = np.array(im); x0, y0, x1, y1 = box
    for y in range(y0, y1):
        row = a[y, span[0]:span[1]]; xs = np.arange(span[0], span[1]); ok = keep(row[:, :3].astype(int)) & ((xs < x0) | (xs >= x1))
        if ok.sum() > 2: a[y, x0:x1] = np.median(row[ok], 0).astype(np.uint8)
    return Image.fromarray(a)
def text_box(im, cond, box):
    a = np.array(im)[..., :3].astype(int); x0, y0, x1, y1 = box; m = cond(a[y0:y1, x0:x1]); ys, xs = np.where(m)
    return (x0 + xs.min(), y0 + ys.min(), x0 + xs.max() + 1, y0 + ys.max() + 1)
out = {}
# 5 尺手竿: the 12 f icon, label "5 f", rod bands blue instead of yellow-green
r, s = icon('tackle-icons/rods/12feet')
tb = (6, 13, 68, 40)   # the 12 f lettering on the original tag
r = fill_rows(r, tb, lambda p: (p[..., 1] < 70) & (p[..., 0] > 100))
tcx, tcy = (tb[0] + tb[2]) / 2, (tb[1] + tb[3]) / 2
r = recolor(r, (0, 30, 172, 172), lambda p: (p[..., 0] > 90) & (p[..., 1] > 90) & (p[..., 2] < p[..., 1] * .6), (70, 150, 255))
letter(r, '5 f', (tcx, tcy), 24, (255, 255, 255)); out['tackle-icons/rods/5feet'] = r
# spools: clear "0.4" and re-letter; 0.2 tinted light blue
base, s2 = icon('tackle-icons/lines/0.4')
sb = (40, 78, 99, 121)   # the 0.4 lettering on the original spool
scx, scy = (sb[0] + sb[2]) / 2, (sb[1] + sb[3]) / 2
def spool(txt, tint=None):
    im = fill_cols(base.copy(), (sb[0] - 3, sb[1] - 3, sb[2] + 3, sb[3] + 3))
    if tint: im = recolor(im, (12, 40, 150, 160), lambda p: (p.min(-1) > 150) & (p.max(-1) - p.min(-1) < 30), tint)
    letter(im, txt, (scx, scy), 36, (12, 12, 12)); return im
out['tackle-icons/lines/0.5'] = spool('0.5')
out['tackle-icons/lines/0.2'] = spool('0.2', (150, 215, 255))
# pack one extra atlas page
W = 172 * len(out); page = Image.new('RGBA', (W, 172))
name = 'img/ui-extra.webp'
if name in man['atlas']: ai = man['atlas'].index(name)
else: man['atlas'].append(name); ai = len(man['atlas']) - 1
for i, (k, im) in enumerate(out.items()):
    page.paste(im, (i * 172, 0)); man['ui'][k] = {'a': ai, 'x': i * 172, 'y': 0, 'w': 172, 'h': 172, 's': s}
page.save(OUT + name, 'WEBP', quality=92, method=6)
json.dump(man, open(OUT + 'assets.json', 'w'), ensure_ascii=False, separators=(',', ':'))
page.save('/home/claude/raw/tackle/ui-extra-preview.png'); print('ok', list(out))
