"""商店招牌改名：官方商店底圖（lobby/shop/bg）招牌上的「釣具店」→「商店」（使用者 2026-12-27 要求）。
LaMa 補回字底下的木紋，再照原字的樣式寫新字：黃到橘的漸層（上 #fccb36、下 #e6891a），深褐外框，淡淡的陰影。
python3 -I shop_title.py SHOP_BG_PNG OUT_PNG   （SHOP_BG_PNG：從 atlas 取出的 lobby/shop/bg，1436 x 2458，2 倍圖）"""
import sys, numpy as np, cv2, torch, torch.jit._serialization as S
from PIL import Image, ImageDraw, ImageFont, ImageFilter
model = S.load('/home/claude/models/big-lama.pt', map_location='cpu'); model.eval()
def lama(img, mk):
    h, w = mk.shape; H, W = (h + 7) // 8 * 8, (w + 7) // 8 * 8
    ip = np.zeros((H, W, 3), np.uint8); ip[:h, :w] = img; mp = np.zeros((H, W), np.uint8); mp[:h, :w] = mk; ip[mp > 0] = 0
    x = torch.from_numpy(ip).permute(2, 0, 1)[None].float() / 255; m = torch.from_numpy((mp > 0).astype(np.float32))[None, None]
    with torch.no_grad(): y = model(x, m)
    return (y[0].permute(1, 2, 0).numpy().clip(0, 1) * 255).astype(np.uint8)[:h, :w]
im = Image.open(sys.argv[1]).convert('RGBA'); a = np.asarray(im).copy()
X0, Y0, X1, Y1 = 500, 96, 930, 256                      # the sign's text area
reg = a[Y0:Y1, X0:X1, :3].astype(int); r, g, b = reg[..., 0], reg[..., 1], reg[..., 2]
fill = ((r > 205) & (g > 120) & (b < 95) & (r - b > 150)).astype(np.uint8)
mk = cv2.dilate(fill, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (19, 19)))
print('text pixels', int(fill.sum()), 'mask', int(mk.sum()))
# LaMa on a wider crop for context
cx0, cy0, cx1, cy1 = X0 - 60, Y0 - 40, X1 + 60, Y1 + 30
crop = a[cy0:cy1, cx0:cx1, :3].copy(); m2 = np.zeros(crop.shape[:2], np.uint8); m2[Y0 - cy0:Y1 - cy0, X0 - cx0:X1 - cx0] = mk
fillc = lama(crop, m2); w = cv2.GaussianBlur(m2.astype(np.float32), (0, 0), 2)[..., None]; w = np.maximum(w, m2[..., None])
a[cy0:cy1, cx0:cx1, :3] = (crop * (1 - w) + fillc * w).astype(np.uint8)
base = Image.fromarray(a)
# new title, same style as the old one
F = ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc', 122, index=2)
cxm, cym = 715, 172
W, H = 520, 220; t = Image.new('L', (W, H), 0); d = ImageDraw.Draw(t)
txt = '商店'; gap = 34
ws = [d.textbbox((0, 0), ch, font=F) for ch in txt]; tot = sum(bb[2] - bb[0] for bb in ws) + gap * (len(txt) - 1); x = (W - tot) / 2
pos = []
for ch, bb in zip(txt, ws): pos.append((x - bb[0], H / 2)); x += bb[2] - bb[0] + gap
def layer(stroke):
    L = Image.new('L', (W, H), 0); dd = ImageDraw.Draw(L)
    for ch, (px, py) in zip(txt, pos): dd.text((px, py), ch, font=F, anchor='lm', fill=255, stroke_width=stroke, stroke_fill=255)
    return L
inner, outer = layer(0), layer(6)
grad = np.zeros((H, W, 3), np.float32); ys = np.linspace(0, 1, H)[:, None]
top, bot = np.array([252, 203, 54]), np.array([230, 137, 26]); k = np.clip((ys - .28) / .44, 0, 1)
grad[:] = (top * (1 - k) + bot * k)[:, None, :] if False else (top[None, None, :] * (1 - k[..., None]) + bot[None, None, :] * k[..., None])
txtimg = Image.new('RGBA', (W, H), (0, 0, 0, 0))
shadow = Image.new('RGBA', (W, H), (40, 14, 4, 0)); shadow.putalpha(outer.point(lambda v: v * .5)); shadow = shadow.filter(ImageFilter.GaussianBlur(4))
txtimg.alpha_composite(shadow, (0, 0)); txtimg = txtimg.transform(txtimg.size, Image.AFFINE, (1, 0, 0, 0, 1, -5))
ol = Image.new('RGBA', (W, H), (86, 34, 10, 255)); ol.putalpha(outer); txtimg.alpha_composite(ol)
fi = Image.fromarray(np.dstack([grad, np.asarray(inner, np.float32)]).astype(np.uint8), 'RGBA'); txtimg.alpha_composite(fi)
base.alpha_composite(txtimg, (int(cxm - W / 2), int(cym - H / 2)))
base.save(sys.argv[2]); print('saved', base.size)
