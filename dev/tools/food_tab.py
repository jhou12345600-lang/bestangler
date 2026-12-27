"""商店「食物」分頁按鈕：沿用官方「釣線」分頁的木板（一般／選取兩種），把線軸與字的位置用同一列的木板顏色填平，畫上食物圖示（Noto Color Emoji 🍗）和「食物」。
python3 -I food_tab.py LINE_PNG LINE_SELECTED_PNG OUT_DIR [ICON_PNG]（官方食物圖示，2026-12-27 起用官方的雞排）   → OUT_DIR/label-food.png、label-food-selected.png（504 x 174，2 倍圖）"""
import sys, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
EMO = ImageFont.truetype('/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf', 109)
CJK = ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc', 92, index=2)   # TC
def emoji(ch, size):
    im = Image.new('RGBA', (140, 140), (0, 0, 0, 0)); ImageDraw.Draw(im).text((70, 70), ch, font=EMO, embedded_color=True, anchor='mm')
    return im.crop(im.getbbox()).resize((size, size), Image.LANCZOS)
def make(src, out):
    im = Image.open(src).convert('RGBA'); a = np.asarray(im).copy(); rgb = a[..., :3].copy()
    mk = np.zeros(a.shape[:2], np.uint8); mk[18:160, 34:205] = 1; mk[16:156, 205:476] = 1
    mk &= (a[..., 3] > 200).astype(np.uint8)
    # the plank is flat two-tone cartoon wood: each masked row takes the median colour of the same row's clean plank
    clean = (mk == 0) & (a[..., 3] > 200); clean[:, :30] = False
    for y in range(a.shape[0]):
        xs = np.where(clean[y])[0]
        if len(xs) < 4 or not mk[y].any(): continue
        rgb[y, mk[y] > 0] = np.median(rgb[y, xs], 0)
    soft = cv2.GaussianBlur(rgb, (0, 0), 1.2)
    w = cv2.GaussianBlur(mk.astype(np.float32), (0, 0), 1.5)[..., None]
    a[..., :3] = (a[..., :3] * (1 - w) + soft * w).astype(np.uint8)
    base = Image.fromarray(a)
    dd = ImageDraw.Draw(base)                          # the plank's little yellow knots, like the other labels
    for x, y, r in ((438, 44, 11), (466, 40, 6), (424, 66, 4)): dd.ellipse((x - r, y - r, x + r, y + r), fill=(205, 195, 48, 255))
    # icon: a soft shadow, then the emoji (sits on the plank's left like the spool)
    ic = Image.open(sys.argv[4]).convert('RGBA').resize((112, 112), Image.LANCZOS) if len(sys.argv) > 4 else emoji('🍗', 112); sh = Image.new('RGBA', ic.size, (0, 0, 0, 0)); sh.putalpha(ic.getchannel('A').point(lambda v: v * .55))
    base.alpha_composite(sh.filter(ImageFilter.GaussianBlur(4)), (66, 40)); base.alpha_composite(ic, (58, 30))
    # text: same yellow and dark outline as the official labels
    t = Image.new('RGBA', base.size, (0, 0, 0, 0)); d = ImageDraw.Draw(t)
    d.text((318, 92), '食物', font=CJK, anchor='mm', fill=(246, 236, 140, 255), stroke_width=9, stroke_fill=(58, 56, 14, 255))
    base.alpha_composite(t)
    base.save(out); print(out, base.size)
make(sys.argv[1], sys.argv[3].rstrip('/') + '/label-food.png')
make(sys.argv[2], sys.argv[3].rstrip('/') + '/label-food-selected.png')
