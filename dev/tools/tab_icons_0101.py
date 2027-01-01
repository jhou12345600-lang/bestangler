"""商店分頁新按鈕（官方稿 2027-01-01）的圖示：從官方木板分頁（lobby/shop/label-button-*）把左邊的圖示（蚯蚓、釣竿、線軸、浮標）摳成去背圖。
做法：找出跟木板顏色差很多的像素當圖示 → 放大一圈遮起來用 LaMa 補出乾淨木板 → 原圖跟乾淨木板相減得到透明度（木板外面的部分直接用原本的透明度）。
python3 -I tab_icons_0101.py ATLAS_DIR_ROOT OUT_DIR   （ATLAS_DIR_ROOT：遊戲資料夾，讀 assets.json 與 img/）"""
import sys, json, numpy as np, cv2, torch, torch.jit._serialization as S
from PIL import Image, ImageDraw, ImageFilter
ROOT, OUT = sys.argv[1].rstrip('/') + '/', sys.argv[2].rstrip('/') + '/'
man = json.load(open(ROOT + 'assets.json')); cache = {}
def spr(k):
    e = man['ui'][k]
    if e['a'] not in cache: cache[e['a']] = Image.open(ROOT + man['atlas'][e['a']]).convert('RGBA')
    return np.asarray(cache[e['a']].crop((e['x'], e['y'], e['x'] + e['w'], e['y'] + e['h']))).copy()
model = S.load('/home/claude/models/big-lama.pt', map_location='cpu'); model.eval()
def lama(img, mk):
    h, w = mk.shape; H, W = (h + 7) // 8 * 8, (w + 7) // 8 * 8
    ip = np.zeros((H, W, 3), np.uint8); ip[:h, :w] = img; mp = np.zeros((H, W), np.uint8); mp[:h, :w] = mk; ip[mp > 0] = 0
    x = torch.from_numpy(ip).permute(2, 0, 1)[None].float() / 255; m = torch.from_numpy((mp > 0).astype(np.float32))[None, None]
    with torch.no_grad(): y = model(x, m)
    return (y[0].permute(1, 2, 0).numpy().clip(0, 1) * 255).astype(np.uint8)[:h, :w]
for name in ('bait', 'rod', 'line', 'float'):
    a = spr('lobby/shop/label-button-' + name); H, W = a.shape[:2]
    rgb = a[..., :3].astype(np.int32); al = a[..., 3]
    # the plank is flat cartoon wood, so each row is compared with the same rows of the plank's clean right end (no icon, no text)
    d = np.full((H, W), 999.0)
    for y in range(H):
        ref = rgb[max(0, y - 3):y + 4, 425:495].reshape(-1, 3); ra = al[max(0, y - 3):y + 4, 425:495].reshape(-1)
        ref = ref[ra > 30]
        if len(ref) == 0: continue
        ref = np.unique(ref // 4 * 4, axis=0)
        d[y, :220] = np.min(np.linalg.norm(rgb[y, :220, None, :] - ref[None], axis=-1), -1)
    X1 = 215                                      # the icon lives left of the text
    icon = np.zeros((H, W), np.uint8); icon[:, :X1] = ((d[:, :X1] > 38) & (al[:, :X1] > 30)).astype(np.uint8)
    icon = cv2.morphologyEx(icon, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(icon)
    keep = np.zeros_like(icon)
    for i in range(1, n):
        if st[i, cv2.CC_STAT_AREA] > 400: keep[lab == i] = 1
    mk = cv2.dilate(keep, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13)))
    clean = lama(a[..., :3], mk)
    diff = np.abs(rgb - clean.astype(np.int32)).max(-1).astype(np.float32)
    alpha = np.clip((diff - 14) / 46, 0, 1); alpha[mk == 0] = 0
    # outside the plank (transparent in the label) the icon keeps its own alpha
    plank = cv2.erode((al > 250).astype(np.uint8), np.ones((5, 5), np.uint8))
    outside = (plank == 0) & (al > 0) & (cv2.dilate(keep, np.ones((3, 3), np.uint8)) > 0)
    alpha[outside] = al[outside] / 255
    alpha = cv2.GaussianBlur(alpha, (0, 0), .6); alpha[:, X1 + 6:] = 0
    # the plank's bottom shade line runs the full width under the icon: drop those rows, then drop stray specks
    for y in range(H - 40, H):
        if (alpha[y, 150:X1] > .3).mean() > .5: alpha[max(0, y - 1):y + 2] = 0
    n, lab, st, _ = cv2.connectedComponentsWithStats((alpha > .25).astype(np.uint8))
    big = np.zeros((H, W), bool)
    top = max([st[i, cv2.CC_STAT_AREA] for i in range(1, n)] or [0])
    for i in range(1, n):
        if st[i, cv2.CC_STAT_AREA] > max(350, .12 * top): big |= lab == i
    alpha[~cv2.dilate(big.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)] = 0
    # un-mix the colour where alpha is partial: c = (p - (1-a) bg) / a
    A_ = np.maximum(alpha[..., None], 1e-3); col = np.clip((rgb - (1 - alpha[..., None]) * clean) / A_, 0, 255)
    col[outside] = rgb[outside]; col[alpha > .95] = rgb[alpha > .95]
    if name == 'float': alpha[62:, :89] = 0           # a plank knot left of the ball
    if name == 'bait':                                # plank olive seen through the hook ring at the top
        r_, g_, b_ = rgb[..., 0], rgb[..., 1], rgb[..., 2]
        olive = (g_ > b_ + 45) & (np.abs(r_ - g_) < 40) & (r_ > 60); olive[50:] = False
        alpha[olive] = 0
    out = np.dstack([col.astype(np.uint8), (alpha * 255).astype(np.uint8)])
    im = Image.fromarray(out, 'RGBA')
    if name == 'float':
        # the thin yellow stick and red tip above the ball are the plank's own yellow, so they can't be told apart: redraw them
        # from the measured centre line (core x 72.5@y20, 80.5@y32, 88.5@y44) under the ball
        st_ = Image.new('RGBA', im.size, (0, 0, 0, 0)); dd = ImageDraw.Draw(st_)
        dd.line([(64, 10), (98, 61)], fill=(52, 46, 0, 255), width=9); dd.line([(64, 10), (98, 61)], fill=(226, 246, 14, 255), width=5)
        dd.line([(65.5, 11), (98, 60)], fill=(246, 255, 150, 255), width=1)
        dd.line([(60, 3), (66, 13)], fill=(90, 14, 0, 255), width=12); dd.line([(60, 3), (66, 13)], fill=(244, 12, 6, 255), width=8)
        dd.ellipse((58, 2, 63, 7), fill=(255, 150, 140, 255))
        st_.alpha_composite(im); im = st_
    bb = im.getchannel('A').point(lambda v: 255 if v > 8 else 0).getbbox()
    im = im.crop(bb); im.save(OUT + f'icon-{name}.png'); print(name, im.size, bb)
