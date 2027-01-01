"""商店彈窗與新分頁按鈕（官方稿 2027-01-01，圖：商店彈窗 720x1280）。
1) shop-pop：點商品跳出的卷軸。用官方商店底圖（lobby/shop/bg）下方那張卷軸：
   切出卷軸 → LaMa 補掉墨跡方塊、紅色價格牌、四顆圖釘 → 中間紙面拉高、中段切窄成稿子的大小（1x 494 x 680）
   → 墨跡方塊、價格牌、圖釘照稿子的位置放回去（它們從原圖跟補好的紙面相減取出，大小不變），最後加一層柔和陰影。
2) tab-<k>(-sel)：五個分頁按鈕改成稿子上的綠色寶石造型（深綠外框、斜角、寶石面），左邊圖示、右邊黃字；
   圖示用 tab_icons_0101.py 從官方木板分頁摳出來的，食物用官方的牛肉麵。選取中的多一圈亮黃光。
python3 -I shop_pop_0101.py SHOP_BG_PNG ICON_DIR FOOD_ICON_PNG OUT_DIR [SIGN_BG_PNG]
   SIGN_BG_PNG（選填）：招牌已改「商店」的底圖（shop_title.py 的輸出）→ 另存 shop-bg.png：稿子上木板下方沒有卷軸（說明改在彈窗），把它補成木板。
   SHOP_BG_PNG：從 atlas 取出的 lobby/shop/bg（1436 x 2458，2 倍圖）；ICON_DIR：icon-bait/rod/line/float.png；FOOD_ICON_PNG：牛肉麵.png"""
import sys, math, numpy as np, cv2, torch, torch.jit._serialization as S, cairocffi as cairo
from PIL import Image, ImageDraw, ImageFont, ImageFilter
BG, ICONS, FOOD, OUT = sys.argv[1], sys.argv[2].rstrip('/') + '/', sys.argv[3], sys.argv[4].rstrip('/') + '/'
model = S.load('/home/claude/models/big-lama.pt', map_location='cpu'); model.eval()
def lama(img, mk):
    h, w = mk.shape; H, W = (h + 7) // 8 * 8, (w + 7) // 8 * 8
    ip = np.zeros((H, W, 3), np.uint8); ip[:h, :w] = img; mp = np.zeros((H, W), np.uint8); mp[:h, :w] = mk; ip[mp > 0] = 0
    x = torch.from_numpy(ip).permute(2, 0, 1)[None].float() / 255; m = torch.from_numpy((mp > 0).astype(np.float32))[None, None]
    with torch.no_grad(): y = model(x, m)
    return (y[0].permute(1, 2, 0).numpy().clip(0, 1) * 255).astype(np.uint8)[:h, :w]

# ---------------- 1) the pop-up scroll ----------------
src = np.asarray(Image.open(BG).convert('RGB'))
X0, Y0, X1, Y1 = 110, 1480, 1345, 1950                 # the scroll on the board (2x)
c = src[Y0:Y1, X0:X1].copy(); H, W = c.shape[:2]
TAG = (860, 228, 1200, 372); PATCH = (112, 110, 368, 356)
PINS = [(75, 165), (75, 305), (1140, 165)]             # the fourth pin is under the tag
# scroll vs board: the paper and rolls are much less red-dominant than the orange/brown board
f = c.astype(np.float32); scroll = (f[..., 1] / (f[..., 0] + 1) > .6).astype(np.uint8)
scroll[TAG[1]:TAG[3], TAG[0]:1188] = 1
n, lab = cv2.connectedComponents(1 - scroll)
border = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
alpha = (~np.isin(lab, list(border))).astype(np.uint8)
alpha = cv2.morphologyEx(alpha, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
# the tag alone: its red body grown to take in the white rim and the soft shadow (not the paper edge or the roll next to it)
red = ((c[..., 0].astype(int) > 120) & (c[..., 1] < 45) & (c[..., 2] < 45)).astype(np.uint8); red[:, :TAG[0]] = 0; red[:TAG[1]] = 0; red[TAG[3]:] = 0   # the tag's pure red, not the brown roll curl
tagmask = cv2.GaussianBlur(cv2.dilate(red, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (23, 23))).astype(np.float32), (0, 0), 2)
tagmask[:, 1197:] = 0
# clean paper: patch, tag (with its shadow) and pins painted out
mk = np.zeros((H, W), np.uint8)
mk[PATCH[1]:PATCH[3], PATCH[0]:PATCH[2]] = 1; mk[tagmask > .05] = 1   # the tag's own outline, so the roll curl beside it stays untouched
for x, y in PINS: cv2.circle(mk, (x + 3, y + 4), 30, 1, -1)
mk &= alpha | cv2.dilate(alpha, np.ones((9, 9), np.uint8))
fillbg = c.copy(); fillbg[alpha == 0] = (188, 99, 31)
clean = lama(fillbg, mk)
# pieces to put back (difference matting against the clean paper)
def piece(box, thr=10, span=40, only=None):
    x0, y0, x1, y1 = box; o = c[y0:y1, x0:x1].astype(np.float32); b = clean[y0:y1, x0:x1].astype(np.float32)
    a = np.clip((np.abs(o - b).max(-1) - thr) / span, 0, 1); a = cv2.GaussianBlur(a, (0, 0), .5)
    if only is not None: a *= only[y0:y1, x0:x1]
    col = np.clip((o - (1 - a[..., None]) * b) / np.maximum(a[..., None], 1e-3), 0, 255); col[a > .97] = o[a > .97]
    return Image.fromarray(np.dstack([col, a * 255]).astype(np.uint8), 'RGBA')
patch = piece(PATCH); tag = piece((TAG[0], TAG[1], TAG[2] + 8, TAG[3] + 6), only=np.clip(tagmask * 1.6, 0, 1)); pin = piece((PINS[0][0] - 30, PINS[0][1] - 30, PINS[0][0] + 34, PINS[0][1] + 36))
sc = np.dstack([clean, alpha * 255]).astype(np.uint8)
# narrow: drop 217 middle columns (rolls and paper are even left to right there)
CUT0, CUT1 = 500, 717
XF = 90                                                # cross-fade the two sides over 90 px so no seam shows
L_, R_ = sc[:, :CUT0 + XF].astype(np.float32), sc[:, CUT1:].astype(np.float32)
w_ = np.linspace(0, 1, XF)[None, :, None]
mid_ = L_[:, CUT0:] * (1 - w_) + R_[:, :XF] * w_
sc = np.concatenate([L_[:, :CUT0], mid_, R_[:, XF:]], 1).astype(np.uint8)
# tall: keep the rolls and the shade right under/over them, stretch the paper between
ys, ye = 150, 300; TOP = sc[:ys]; MID = sc[ys:ye]; BOT = sc[ye:]
TARGET_H = 1360 + 18                                   # 1x 302..982, plus the rows above/below the outline in the crop
mid_h = TARGET_H - TOP.shape[0] - BOT.shape[0]
MID = cv2.resize(MID, (MID.shape[1], mid_h), interpolation=cv2.INTER_CUBIC)
sc = np.concatenate([TOP, MID, BOT], 0)
# the stretched paper turns the source's slanted shine into faint upright streaks: smooth the inside of the paper (the mock's is plain)
rgb_ = sc[..., :3].astype(np.float32); hh, ww = rgb_.shape[:2]
soft = cv2.GaussianBlur(rgb_, (0, 0), 28)
wmap = np.zeros((hh, ww), np.float32); wmap[ys + 40:ys + mid_h - 20, 70:ww - 70] = 1
wmap = cv2.GaussianBlur(wmap, (0, 0), 20)[..., None]
sc[..., :3] = (rgb_ * (1 - wmap) + soft * wmap).astype(np.uint8)
img = Image.fromarray(sc, 'RGBA')
a_ = img.getchannel('A').filter(ImageFilter.GaussianBlur(.9)); img.putalpha(a_)
bb = img.getchannel('A').point(lambda v: 255 if v > 128 else 0).getbbox(); img = img.crop(bb)
print('scroll body', img.size, 'target ~ 988 x 1360')
img = img.resize((988, 1360), Image.LANCZOS)
# put the pieces back where the official mock-up has them (1x mock coords minus the scroll's top-left 118,302, doubled)
def at(x1, y1): return (int(round((x1 - 118) * 2)), int(round((y1 - 302) * 2)))
body = img.copy()
body.alpha_composite(patch, at(160 - 2, 362 - 2))
body.alpha_composite(tag, at(438, 421))
for px, py in ((150, 372), (582, 372), (150, 915), (582, 915)):
    x, y = at(px, py); body.alpha_composite(pin, (x - 30, y - 30))
# soft drop shadow, baked in with a margin
M = 28; canvas = Image.new('RGBA', (body.width + 2 * M, body.height + 2 * M), (0, 0, 0, 0))
sh = Image.new('RGBA', body.size, (30, 10, 0, 0)); sh.putalpha(body.getchannel('A').point(lambda v: int(v * .42)))
canvas.alpha_composite(sh, (M, M + 12)); canvas = canvas.filter(ImageFilter.GaussianBlur(10))
canvas.alpha_composite(body, (M, M))
canvas.save(OUT + 'shop-pop.png'); print('shop-pop', canvas.size, '(2x; body at', M, M, ')')

# ---------------- 1b) the board without its lower scroll ----------------
if len(sys.argv) > 5:
    board = np.asarray(Image.open(sys.argv[5]).convert('RGBA')).copy()
    full = np.zeros(board.shape[:2], np.uint8)
    sil = cv2.dilate(alpha, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))   # (not up into the shelf's bottom edge)
    for d in range(2, 18, 2): sil |= np.roll(sil, 2, 0)   # and the scroll's shadow just under it
    full[Y0:Y1, X0:X1] = sil
    full &= (board[..., 3] > 0).astype(np.uint8)
    # the board there is flat cartoon wood (a light strip near the right edge runs up and down), so each column
    # takes the colour right under the scroll's shadow — a big inpaint only smears a brick-like blur into it
    xs_ = np.where(full.any(0))[0]; ref = {}
    for x in xs_:
        yb = np.where(full[:, x])[0].max() + 4; ref[x] = np.median(board[yb:yb + 40, x, :3], 0)
    row = np.array([ref[x] for x in xs_], np.float32)[None]          # one row of reference colours, smoothed sideways
    row = cv2.blur(cv2.medianBlur(row.astype(np.uint8), 5).astype(np.float32), (41, 1))[0]
    rng = np.random.default_rng(7)
    for i, x in enumerate(xs_):
        col_ = np.where(full[:, x])[0]
        board[col_, x, :3] = np.clip(row[i] + rng.normal(0, 1.2, (len(col_), 1)), 0, 255).astype(np.uint8)
    soft = cv2.GaussianBlur(board[..., :3], (0, 0), 1.2); w_ = cv2.GaussianBlur(full.astype(np.float32), (0, 0), 1.5)[..., None]
    edge = (w_ > 0) & (w_ < 1); board[..., :3] = np.where(edge, (board[..., :3] * (1 - .5) + soft * .5), board[..., :3]).astype(np.uint8)
    Image.fromarray(board, 'RGBA').save(OUT + 'shop-bg.png'); print('shop-bg (no lower scroll)', board.shape[1::-1])

# ---------------- 2) the tab buttons ----------------
# geometry in 1x tab-local units, measured on the mock-up (tab 207 x 77 + drop shadow)
OUTER = [(1, 11), (6, 0), (176, 0), (207, 16), (207, 62), (197, 77), (22, 77), (1, 62)]
FACE = [(11, 14), (15, 8), (174, 8), (198, 21), (198, 59), (191, 68), (26, 68), (11, 58)]
FACET = [(70, 200, 118), (66, 200, 112), (52, 176, 100), (28, 128, 72), (20, 110, 62), (14, 118, 70), (18, 106, 60), (32, 126, 70)]
PAD_X, PAD_Y, CW, CH, SC = 5, 12, 220, 102, 2            # canvas 1x 220 x 102, tab origin (5, 12), rendered at 2x
CJK = ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc', 42 * SC, index=2)
def poly(cx, pts, dx=0, dy=0):
    cx.move_to((pts[0][0] + PAD_X + dx) * SC, (pts[0][1] + PAD_Y + dy) * SC)
    for x, y in pts[1:]: cx.line_to((x + PAD_X + dx) * SC, (y + PAD_Y + dy) * SC)
    cx.close_path()
def button(sel):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, CW * SC, CH * SC); cx = cairo.Context(surf)
    if sel:   # glow
        for w, a in ((16, .16), (11, .26), (7, .45)):
            poly(cx, OUTER); cx.set_source_rgba(1, .93, .45, a); cx.set_line_width(w * SC / 2); cx.set_line_join(cairo.LINE_JOIN_ROUND); cx.stroke()
    poly(cx, OUTER, 0, 7); cx.set_source_rgba(0, 0, 0, .5); cx.fill()                    # drop shadow (the mock's is half-black)
    poly(cx, OUTER); cx.set_source_rgb(0, 72 / 255, 0); cx.fill()
    IN = [(x + (FACE[i][0] - x) * .22, y + (FACE[i][1] - y) * .22) for i, (x, y) in enumerate(OUTER)]   # inside the dark rim
    for i in range(8):
        j = (i + 1) % 8; q = [IN[i], IN[j], FACE[j], FACE[i]]
        col = FACET[i] if not sel else tuple(min(255, int(v * 1.12 + 8)) for v in FACET[i])
        poly(cx, q); cx.set_source_rgb(*(v / 255 for v in col)); cx.fill()
    g = cairo.LinearGradient(0, (8 + PAD_Y) * SC, 0, (68 + PAD_Y) * SC)
    top, bot = ((48, 188, 96), (16, 150, 94)) if not sel else ((86, 218, 122), (30, 178, 104))
    g.add_color_stop_rgb(0, *(v / 255 for v in top)); g.add_color_stop_rgb(1, *(v / 255 for v in bot))
    poly(cx, FACE); cx.set_source(g); cx.fill()
    # thin light edge along the face's top and top-right, like the mock
    cx.move_to((FACE[1][0] + PAD_X) * SC, (FACE[1][1] + PAD_Y + .8) * SC); cx.line_to((FACE[2][0] + PAD_X) * SC, (FACE[2][1] + PAD_Y + .8) * SC)
    cx.line_to((FACE[3][0] + PAD_X - .6) * SC, (FACE[3][1] + PAD_Y + .6) * SC)
    cx.set_source_rgba(.62, 1, .72, .55 if not sel else .8); cx.set_line_width(1.4 * SC); cx.stroke()
    buf = np.frombuffer(surf.get_data(), np.uint8).reshape(CH * SC, CW * SC, 4).copy()
    rgb = buf[..., [2, 1, 0]].astype(np.float32); a = buf[..., 3:4].astype(np.float32) / 255
    rgb = np.where(a > 0, rgb / np.maximum(a, 1e-3), 0)                      # un-premultiply
    return Image.fromarray(np.dstack([np.clip(rgb, 0, 255), a * 255]).astype(np.uint8), 'RGBA')
def label(word):
    t = Image.new('RGBA', (CW * SC, CH * SC), (0, 0, 0, 0)); d = ImageDraw.Draw(t)
    cxy = ((PAD_X + 130) * SC, (PAD_Y + 37) * SC)
    d.text(cxy, word, font=CJK, anchor='mm', fill=(62, 96, 30, 255), stroke_width=int(3.6 * SC), stroke_fill=(62, 96, 30, 255))
    # fill: cream at the top to warm yellow at the bottom
    m = Image.new('L', t.size, 0); ImageDraw.Draw(m).text(cxy, word, font=CJK, anchor='mm', fill=255)
    y0, y1 = cxy[1] - 21 * SC, cxy[1] + 21 * SC; gy = np.clip((np.arange(t.height) - y0) / (y1 - y0), 0, 1)[:, None]
    top, bot = np.array([255, 251, 236]), np.array([255, 212, 116])
    k = np.clip((gy - .25) / .6, 0, 1); col = top * (1 - k[..., None]) + bot * k[..., None]
    fill = np.dstack([np.broadcast_to(col, (t.height, t.width, 3)), np.asarray(m)]).astype(np.uint8)
    t.alpha_composite(Image.fromarray(fill, 'RGBA')); return t
def icon_img(k):
    im = Image.open(FOOD if k == 'food' else ICONS + f'icon-{k}.png').convert('RGBA'); im = im.crop(im.getchannel('A').point(lambda v: 255 if v > 10 else 0).getbbox())
    bw, bh = (70, 64) if k == 'food' else (74, 82)                            # 1x box; the bowl sits inside the face like the mock
    s = min(bw * SC / im.width, bh * SC / im.height); im = im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS)
    cxy = ((PAD_X + 48) * SC, (PAD_Y + (36 if k == 'food' else 37)) * SC)
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); sh.putalpha(im.getchannel('A').point(lambda v: int(v * .35)))
    return im, sh, (int(cxy[0] - im.width / 2), int(cxy[1] - im.height / 2))
for k, word in (('bait', '魚餌'), ('rod', '釣竿'), ('food', '食物'), ('line', '釣線'), ('float', '浮標')):
    im, sh, p = icon_img(k)
    for sel in (False, True):
        b = button(sel)
        b.alpha_composite(sh.filter(ImageFilter.GaussianBlur(3)), (p[0] + 4, p[1] + 6)); b.alpha_composite(im, p)
        b.alpha_composite(label(word))
        b.save(OUT + f'tab-{k}{"-sel" if sel else ""}.png')
print('tabs', CW * SC, CH * SC, '(2x; tab body origin', PAD_X, PAD_Y, '1x)')
