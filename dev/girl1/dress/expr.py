# 2026-12-25 D 方案：clean faces and expression textures for the girl1 girls.
# Works in the head's front view (faceuv.npz: every front pixel -> atlas texel): the current face is sampled into a 1024
# front image, cleaned (no card hair strokes on the skin, a clean drawn mouth), and each expression is painted there
# (upper lids lowered / closed, mouth shape) and written back to the texels it shows.
#   python3 expr.py CID [--dbg]   -> girl/<cid>_tex.png (relaxed base) + girl/<cid>_tex_<expr>.png
import sys, numpy as np, cv2
CID = sys.argv[1]; DBG = '--dbg' in sys.argv
F = np.load('/home/claude/work/dress/faceuv.npz'); U, V, FC, MASK = F['U'], F['V'], F['F'], F['mask']
M = np.load('/home/claude/work/dress/maps2048.npz'); CLS = M['cls']; PART = M['part']; BN = [str(b) for b in M['bones']]
SRC = f'/home/claude/char3d/girl/{CID}_tex_src.png'   # the painted + card-projected texture (kept as the source)
import os
if not os.path.exists(SRC): cv2.imwrite(SRC, cv2.imread(f'/home/claude/char3d/girl/{CID}_tex.png'))
tex0 = cv2.imread(SRC); S = tex0.shape[0]
tu = np.clip((U * S).astype(int), 0, S - 1); tv = np.clip((V * S).astype(int), 0, S - 1)
head = (PART[tv, tu] == BN.index('Head')) & (CLS[tv, tu] != 4) & MASK
front = tex0[tv, tu].copy()
EYES = {   # centre, rx, ry in the 1024 front view; brow-lash colour
    'giloria': [((392, 512), 62, 47), ((636, 510), 62, 47)],
    'ruolan': [((388, 500), 60, 40), ((640, 500), 60, 40)],
    'kaori': [((392, 508), 62, 50), ((640, 508), 62, 50)],
    'heroine': [((384, 497), 50, 24), ((640, 496), 50, 24)],
}[CID]
MOUTH = {'giloria': (512, 745), 'ruolan': (512, 745), 'kaori': (512, 760), 'heroine': (512, 742)}[CID]
ANIME = CID != 'heroine'
lab = cv2.cvtColor(front, cv2.COLOR_BGR2LAB).astype(np.float32)
# skin reference: cheeks
cheek = np.zeros(front.shape[:2], bool); cheek[580:700, 330:420] = True; cheek[580:700, 600:690] = True; cheek &= head
skin = np.median(front[cheek], 0); skin_lab = np.median(lab[cheek], 0)
print(CID, 'skin', skin)
eyemask = np.zeros(front.shape[:2], np.uint8)
for (c, rx, ry) in EYES: cv2.ellipse(eyemask, c, (rx + 14, ry + 16), 0, 0, 360, 255, -1)
mouthbox = np.zeros_like(eyemask); cv2.ellipse(mouthbox, MOUTH, (78, 34 if CID != 'kaori' else 52), 0, 0, 360, 255, -1)
nose = np.zeros_like(eyemask); cv2.ellipse(nose, (512, 650), (50, 40), 0, 0, 360, 255, -1)
facepoly = np.array([(318, 440), (706, 440), (706, 620), (655, 800), (580, 880), (512, 900), (445, 880), (370, 800), (318, 620)], np.int32)
face = np.zeros_like(eyemask); cv2.fillPoly(face, [facepoly], 255); face = (face > 0) & head

# ---- 1. clean the skin: dark card strokes (hair strands over the face) outside eyes / nose / mouth are filled in
base = front.copy()
if ANIME:
    dark = (lab[..., 0] < skin_lab[0] - 22) & face & (eyemask == 0) & (nose == 0)
    dark = cv2.dilate(dark.astype(np.uint8) * 255, np.ones((5, 5), np.uint8))
    rm = dark.copy()
    base = cv2.inpaint(base, rm, 9, cv2.INPAINT_TELEA)
    # the mouth: filled with the skin round it (a clean drawn mouth goes on top)
    mm = mouthbox & face.astype(np.uint8) * 255
    ringm = (cv2.dilate(mm, np.ones((25, 25), np.uint8)) > 0) & (mm == 0) & face
    sk = np.median(base[ringm], 0)
    mmf = cv2.GaussianBlur(mm, (0, 0), 12).astype(np.float32)[..., None] / 255
    base = (base * (1 - mmf) + sk[None, None] * mmf).astype(np.uint8)
    rm = rm | mm
    base = np.where((rm > 0)[..., None], cv2.GaussianBlur(base, (0, 0), 2), base)
else:
    rm = np.zeros_like(eyemask)

def lid_paint(img, eye, c, shape='down', lash=None):
    """lower the upper lid over the eye: c=0 open, 1 closed (shape: 'down' ︶ relaxed close, 'up' ^ smiling close)"""
    (cx, cy), rx, ry = eye
    if c <= 0: return
    lash = lash if lash is not None else LASH
    X = np.arange(cx - rx - 10, cx + rx + 11)
    dx = np.clip((X - cx) / (rx + 2), -1, 1)
    top = cy - ry * np.sqrt(1 - dx ** 2) - 6
    if c >= 1:
        lidy = cy + (ry * .32 * (1 - dx ** 2) if shape == 'down' else ry * .15 - ry * .5 * (1 - dx ** 2))
    else:
        bot = cy + ry * np.sqrt(1 - dx ** 2)
        lidy = top + 6 + c * (bot - top - 6)
    m = np.zeros(img.shape[:2], np.uint8)
    pts = np.r_[np.c_[X, top - 4], np.c_[X[::-1], (lidy + (ry * .75 if c >= 1 else 3))[::-1]]].astype(np.int32)
    cv2.fillPoly(m, [pts], 255)
    m = cv2.GaussianBlur(m, (0, 0), 1.6).astype(np.float32)[..., None] / 255
    above = base[max(0, cy - ry - 34):cy - ry - 12, cx - rx // 2:cx + rx // 2].reshape(-1, 3)
    lc = np.median(above, 0) if len(above) else skin
    lc = skin * .97
    yy = np.arange(img.shape[0])[:, None].astype(np.float32)
    lidy_full = np.interp(np.arange(img.shape[1]), X, lidy)[None, :]
    g = np.clip(1 - (lidy_full - yy) / (ry * .9 + 1), 0, 1)[..., None]      # darker near the lash
    lid = lc[None, None, :] * (1 - .16 * g)
    img[:] = (img * (1 - m) + lid * m).astype(np.uint8)
    # the lid crease shade and the lash line
    line = np.c_[X, lidy].astype(np.int32)
    th = 6 if ANIME else 3
    for k in range(len(line) - 1):   # tapered lash line, thickest at the outer half
        q = k / (len(line) - 1); q = q if cx > 512 else 1 - q
        cv2.line(img, tuple(line[k]), tuple(line[k + 1]), tuple(int(v) for v in lash), max(2, int(round(th * (.55 + .6 * q)))), cv2.LINE_AA)
    if c >= .2 and ANIME:   # outer-corner lash flick
        sgn = 1 if cx > 512 else -1; ex = int(cx + sgn * (rx + 6)); ey = int(lidy[-1 if sgn > 0 else 0])
        cv2.line(img, (ex - sgn * 10, ey), (ex + sgn * 8, ey - 12), tuple(int(v) for v in lash), 5, cv2.LINE_AA)

# lash colour: the darkest pixels round the eyes
ring = (eyemask > 0) & head
vals = front[ring]; LASH = np.percentile(vals, 3, axis=0) if len(vals) else np.array([40, 30, 30])

def mouth_paint(img, kind):
    if not ANIME:
        if kind in ('focus', 'strain'):   # realistic lips: press them a little (darker line between)
            cv2.line(img, (MOUTH[0] - 40, MOUTH[1] + 2), (MOUTH[0] + 40, MOUTH[1] + 2), (70, 70, 120), 3, cv2.LINE_AA)
        if kind in ('happy', 'relief'):   # corners up
            for s in (-1, 1): cv2.line(img, (MOUTH[0] + s * 62, MOUTH[1] + 4), (MOUTH[0] + s * 74, MOUTH[1] - 6), (95, 105, 165), 3, cv2.LINE_AA)
        return
    if CID == 'kaori' and kind in ('happy', 'wink'):
        img[mouthbox > 0] = front[mouthbox > 0]; return   # the card's open smile
    col = (int(LASH[0] * .6 + 60), int(LASH[1] * .6 + 50), int(LASH[2] * .6 + 85))
    mx, my = MOUTH
    W = {'relaxed': 34, 'happy': 46, 'relief': 36, 'focus': 26, 'strain': 30, 'blink': 34, 'wink': 44}[kind]
    curve = {'relaxed': 7, 'happy': 13, 'relief': 9, 'focus': 1, 'strain': -3, 'blink': 7, 'wink': 12}[kind]
    xs = np.arange(-W, W + 1); ys = my - curve * (xs / W) ** 2 + curve * .35
    cv2.polylines(img, [np.c_[mx + xs, ys].astype(np.int32)], False, col, 5, cv2.LINE_AA)
    if kind == 'happy':   # a hint of the lower lip
        cv2.ellipse(img, (mx, my + 14), (14, 4), 0, 0, 180, tuple(int(c * .8 + 30) for c in col), 2, cv2.LINE_AA)

def kaori_open_eyes(img):
    # the card winks: the open left eye mirrored onto the right
    (c0, rx, ry), (c1, _, _) = EYES
    pad = 20; x0, y0 = c0[0] - rx - pad, c0[1] - ry - pad; w, h = 2 * (rx + pad), 2 * (ry + pad)
    patch = front[y0:y0 + h, x0:x0 + w][:, ::-1]
    m = np.zeros((h, w), np.uint8); cv2.ellipse(m, (w // 2, h // 2), (rx + 12, ry + 14), 0, 0, 360, 255, -1)
    m = cv2.GaussianBlur(m, (0, 0), 4).astype(np.float32)[..., None] / 255
    X0, Y0 = c1[0] - w // 2, c1[1] - h // 2
    img[Y0:Y0 + h, X0:X0 + w] = (img[Y0:Y0 + h, X0:X0 + w] * (1 - m) + patch * m).astype(np.uint8)

def kaori_card_wink(img):
    (c1, rx, ry) = EYES[1]
    m = np.zeros(img.shape[:2], np.uint8); cv2.ellipse(m, c1, (rx + 14, ry + 16), 0, 0, 360, 255, -1)
    m = cv2.GaussianBlur(m, (0, 0), 4).astype(np.float32)[..., None] / 255
    img[:] = (img * (1 - m) + front * m).astype(np.uint8)

if CID == 'heroine':
    hsv = cv2.cvtColor(base, cv2.COLOR_BGR2HSV)
    em = (eyemask > 0) & (hsv[..., 0] > 30) & (hsv[..., 0] < 95) & (hsv[..., 1] > 45)
    h2 = hsv.copy(); h2[..., 0][em] = 12; h2[..., 1][em] = np.clip(h2[..., 1][em].astype(int) * 1.1 + 20, 0, 255).astype(np.uint8); h2[..., 2][em] = (h2[..., 2][em] * .8).astype(np.uint8)
    base = cv2.cvtColor(h2, cv2.COLOR_HSV2BGR); rm = rm | (em.astype(np.uint8) * 255)
EXPR = {   # lids (left, right), lid shape, mouth
    'relaxed': ((0, 0), 'down'), 'focus': ((.22, .22), 'down'), 'strain': ((.38, .38), 'down'),
    'relief': ((.5, .5), 'down'), 'happy': ((.12, .12), 'up'), 'blink': ((1, 1), 'down'),
}
if CID == 'kaori': EXPR['wink'] = ((.12, 1), 'up')
outs = {}
for name, (lids, shape) in EXPR.items():
    img = base.copy()
    if CID in ('kaori', 'ruolan'): kaori_open_eyes(img)
    if CID == 'kaori' and name == 'wink': kaori_card_wink(img)
    else:
        for e, c in zip(EYES, lids): lid_paint(img, e, c, shape)
    mouth_paint(img, name)
    outs[name] = img

def writeback(img):
    diff = (np.abs(img.astype(int) - front.astype(int)).sum(2) > 3) | (rm > 0)
    diff = cv2.dilate(diff.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    ok = diff & head & (FC > .35)
    ys, xs = np.nonzero(ok); u, v = tu[ys, xs], tv[ys, xs]
    acc = np.zeros((S, S, 3), np.float32); cnt = np.zeros((S, S), np.float32)
    np.add.at(acc, (v, u), img[ys, xs].astype(np.float32)); np.add.at(cnt, (v, u), 1)
    hit = cnt > 0; out = tex0.astype(np.float32).copy(); out[hit] = acc[hit] / cnt[hit][:, None]
    return out.astype(np.uint8)

for name, img in outs.items():
    t = writeback(img)
    p = f'/home/claude/char3d/girl/{CID}_tex.png' if name == 'relaxed' else f'/home/claude/char3d/girl/{CID}_tex_{name}.png'
    cv2.imwrite(p, t)
if DBG:
    tiles = []
    for name in outs:
        t = cv2.imread(f'/home/claude/char3d/girl/{CID}_tex.png' if name == 'relaxed' else f'/home/claude/char3d/girl/{CID}_tex_{name}.png')
        f2 = t[tv, tu]; f2[~MASK] = 60
        im = cv2.resize(f2[400:880, 290:740], (225, 240)); cv2.putText(im, name, (4, 14), 0, .45, (255, 255, 255), 1); tiles.append(im)
    cv2.imwrite(f'/tmp/expr_{CID}.jpg', np.hstack(tiles))
print(CID, 'expressions', list(outs))
