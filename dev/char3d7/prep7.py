"""Texture prep for the 2026-12-19 characters (painted outfits / hair on the Rocketbox colour maps).
python3 prep7.py [cid ...]"""
import sys, os
import numpy as np, cv2
RB = '/home/claude/char3d/rb/'; C7 = '/home/claude/char3d/c7/'
rng = np.random.default_rng(7)


def strands(h, w, base, hi=40, lo=25, vertical=True, density=.9):
    """hair-like texture: base colour with fine light/dark strands"""
    img = np.zeros((h, w, 3), np.float32); img[:] = base
    n = int(w * density) if vertical else int(h * density)
    for _ in range(n):
        x0 = rng.uniform(0, w if vertical else h); d = rng.uniform(-lo, hi); wid = rng.uniform(.6, 1.8)
        col = np.clip(np.array(base) + d, 0, 255)
        if vertical:
            xs = (x0 + np.sin(np.linspace(0, rng.uniform(2, 6), h)) * rng.uniform(1, 6)).astype(int)
            for y in range(0, h, 2): cv2.line(img, (int(xs[y]), y), (int(xs[min(h - 1, y + 2)]), min(h - 1, y + 2)), col.tolist(), max(1, int(wid)))
        else:
            cv2.line(img, (0, int(x0)), (w - 1, int(x0 + rng.uniform(-20, 20))), col.tolist(), max(1, int(wid)))
    return cv2.GaussianBlur(img, (0, 0), .7)


def johnson():
    """the knit beanie becomes the brown crown of his cap (the bill is a mesh); a few panel seams"""
    src = cv2.imread(RB + 'Delivery_Male_01/m112_head_color.png')
    hsv = cv2.cvtColor(src, cv2.COLOR_BGR2HSV)
    H, S, V = [hsv[..., i].astype(int) for i in range(3)]
    yy = np.arange(src.shape[0])[:, None] * np.ones((1, src.shape[1]))
    knit = ((V < 95) & (S < 120) & (yy < 700)).astype(np.uint8)
    knit = cv2.morphologyEx(knit, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    knit = cv2.morphologyEx(knit, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    m = cv2.GaussianBlur(knit.astype(np.float32), (0, 0), 2.5)[..., None]
    base = np.array([53, 84, 123], np.float32)          # BGR of #7b5435
    fab = np.empty_like(src, dtype=np.float32); fab[:] = base
    fab += rng.normal(0, 6, fab.shape[:2])[..., None]
    shade = (cv2.GaussianBlur(V.astype(np.float32), (0, 0), 6)[..., None] / 52.).clip(.6, 1.3)
    fab *= shade
    for x0 in (256, 640, 1024, 1408, 1792):              # panel seams down the crown
        cv2.line(fab, (x0, 0), (x0 + 40, 650), (30, 48, 72), 5)
    out = src.astype(np.float32) * (1 - m) + fab * m
    os.makedirs(C7 + 'johnson', exist_ok=True)
    cv2.imwrite(C7 + 'johnson/head.png', out.clip(0, 255).astype(np.uint8))


def recolor_hsv(img, mask, hue=None, sat=None, vmul=1., vadd=0., smul=None):
    """img BGR uint8, mask float 0..1 (H,W); hue in OpenCV units (0..180)"""
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV).astype(np.float32)
    H, S, V = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    if hue is not None: H = np.full_like(H, hue)
    if sat is not None: S = np.full_like(S, sat) if smul is None else S * smul + sat
    elif smul is not None: S = S * smul
    V = V * vmul + vadd
    out = cv2.cvtColor(np.stack([H, S.clip(0, 255), V.clip(0, 255)], -1).astype(np.uint8), cv2.COLOR_HSV2BGR).astype(np.float32)
    m = mask[..., None]
    return (img.astype(np.float32) * (1 - m) + out * m).clip(0, 255).astype(np.uint8)


def face_ellipse(shape, cx, cy, ax, ay):
    m = np.zeros(shape[:2], np.uint8); cv2.ellipse(m, (cx, cy), (ax, ay), 0, 0, 360, 1, -1); return m


def soft(m, s=2.):
    return cv2.GaussianBlur(m.astype(np.float32), (0, 0), s)


def recolor_rgba(path, out, **kw):
    im = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    rgb, a = im[..., :3], im[..., 3]
    rgb = recolor_hsv(rgb, (a > 0).astype(np.float32), **kw)
    cv2.imwrite(out, np.dstack([rgb, a]))


def anthony():
    d = C7 + 'anthony/'; os.makedirs(d, exist_ok=True)
    b = cv2.imread(RB + 'Gardener_Male_01/m106_body_color.png')
    hsv = cv2.cvtColor(b, cv2.COLOR_BGR2HSV); H, S, V = [hsv[..., i].astype(int) for i in range(3)]
    yy, xx = np.mgrid[0:b.shape[0], 0:b.shape[1]]
    brown = (H >= 5) & (H <= 25) & (S >= 50) & (V >= 15) & (V < 160)
    yellow = (H >= 18) & (H <= 35) & (S >= 120) & (V >= 120)
    glove = (H >= 25) & (H <= 60) & (S < 90) & (V >= 90) & (yy > 1620)
    pants = brown & ((xx < 600) | (xx > 1440)) & (yy > 900) & (yy < 1700)
    jacket = brown & ~pants
    out = recolor_hsv(b, soft(jacket, 1.5), sat=8, vmul=.42, vadd=6)                # 黑色連帽衫
    out = recolor_hsv(out, soft(pants, 1.5), hue=108, sat=40, vmul=.62, vadd=4)      # 深色牛仔褲
    out = recolor_hsv(out, soft(yellow, 1.5), hue=12, sat=120, vmul=.42, vadd=0)     # 咖啡色靴子
    out = recolor_hsv(out, soft(glove, 1.5), hue=12, sat=95, vmul=1.05, vadd=10)     # 手套 → 膚色
    cv2.imwrite(d + 'body.png', out)
    h = cv2.imread(RB + 'Gardener_Male_01/m106_head_color.png')
    hsv = cv2.cvtColor(h, cv2.COLOR_BGR2HSV); H, S, V = [hsv[..., i].astype(int) for i in range(3)]
    face = face_ellipse(h.shape, 1024, 560, 330, 420)
    hair = ((V < 95) & (S < 170) & (face == 0) & (np.mgrid[0:2048, 0:2048][0] < 900)).astype(np.float32)
    out = recolor_hsv(h, soft(hair, 2), sat=6, vmul=1.75, vadd=55)                  # 灰白頭髮
    # beard: fuller and greyer around the mouth / jaw (the existing stubble, lifted)
    beard = np.zeros(h.shape[:2], np.float32); cv2.ellipse(beard, (1024, 820), (300, 230), 0, 0, 180, 1, -1); cv2.ellipse(beard, (1024, 700), (120, 60), 0, 0, 360, 1, -1)
    hsv2 = cv2.cvtColor(out, cv2.COLOR_BGR2HSV); stub = (hsv2[..., 1] < 70).astype(np.float32)
    bm = soft(beard, 25) * np.clip(stub + .55, 0, 1)
    tex = strands(2048, 2048, [150, 152, 156], hi=45, lo=55)
    out = (out.astype(np.float32) * (1 - bm[..., None] * .85) + tex * (bm[..., None] * .85)).clip(0, 255).astype(np.uint8)
    cv2.imwrite(d + 'head.png', out)
    recolor_rgba(RB + 'Gardener_Male_01/m106_opacity_color.png', d + 'opacity.png', sat=6, vmul=1.75, vadd=55)


def kaori():
    d = C7 + 'kaori/'; os.makedirs(d, exist_ok=True)
    b = cv2.imread(RB + 'Female_Adult_08/f008_body_color.png')
    hsv = cv2.cvtColor(b, cv2.COLOR_BGR2HSV); H, S, V = [hsv[..., i].astype(int) for i in range(3)]
    yy, xx = np.mgrid[0:2048, 0:2048]
    tee = ((S < 45) & (V > 40) & (xx > 680) & (xx < 1330) & (yy < 1560)).astype(np.uint8)
    tee = cv2.morphologyEx(tee, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
    out = recolor_hsv(b, soft(tee, 1.5), hue=107, sat=150, vmul=.8, vadd=8)             # 藍色 T 恤
    cv2.imwrite(d + 'body.png', out)
    h = cv2.imread(RB + 'Female_Adult_08/f008_head_color.png')
    hsv = cv2.cvtColor(h, cv2.COLOR_BGR2HSV); H, S, V = [hsv[..., i].astype(int) for i in range(3)]
    face = face_ellipse(h.shape, 1024, 560, 300, 400)
    hair = ((V < 120) & (H < 30) & (face == 0)).astype(np.float32)
    cv2.imwrite(d + 'head.png', recolor_hsv(h, soft(hair, 2), hue=12, sat=40, smul=.9, vmul=1.35, vadd=12))
    recolor_rgba(RB + 'Female_Adult_08/f008_opacity_color.png', d + 'opacity.png', hue=12, sat=40, smul=.9, vmul=1.35, vadd=12)


def blonde_red():
    for cid, kw in (('giloria', dict(hue=21, sat=40, smul=.55, vmul=1.55, vadd=40)), ('ruolan', dict(hue=176, sat=95, smul=.75, vmul=1.05, vadd=8))):
        d = C7 + cid + '/'; os.makedirs(d, exist_ok=True)
        recolor_rgba(RB + 'Female_Adult_15/f018_opacity_color.png', d + 'hair.png', **kw)
        hv = cv2.imread(RB + 'Female_Adult_15/f018_head_color.png')
        cv2.imwrite(d + 'hairvol.png', recolor_hsv(hv, np.ones(hv.shape[:2], np.float32), **kw))
        # the skull's painted hair (Sports_Female_01) in the same colour
        h = cv2.imread(RB + 'Sports_Female_01/f021_head_color.png')
        hsv = cv2.cvtColor(h, cv2.COLOR_BGR2HSV); H, S, V = [hsv[..., i].astype(int) for i in range(3)]
        face = face_ellipse(h.shape, 1024, 600, 290, 420)
        yy, xx = np.mgrid[0:2048, 0:2048]
        # blonde hair is yellower (hue 15-18) than her skin (10-13): a soft hue ramp keeps the hairline natural
        hf = cv2.cvtColor(h, cv2.COLOR_BGR2HSV).astype(np.float32)
        hair = np.clip((hf[..., 0] - 13.6) / 1.4, 0, 1) * np.clip((hf[..., 1] - 60) / 30, 0, 1) * (hf[..., 0] < 32) * ((yy < 860) | (yy > 1250))
        if cid == 'giloria': out = recolor_hsv(h, soft(hair, 1), hue=21, sat=40, smul=.55, vmul=1.25, vadd=25)
        else: out = recolor_hsv(h, soft(hair, 1), **kw)
        # halter strings painted on the neck / chest part of the head map: painted out
        strings = ((((H >= 140) | (H <= 8)) & (S >= 60)) & (yy > 700) & (yy < 1250) & (face == 0)).astype(np.uint8)
        strings = cv2.dilate(strings, np.ones((11, 11), np.uint8))
        small = cv2.resize(out, (1024, 1024), interpolation=cv2.INTER_AREA); ms = cv2.resize(strings, (1024, 1024), interpolation=cv2.INTER_NEAREST)
        fill = cv2.resize(cv2.inpaint(small, ms, 9, cv2.INPAINT_TELEA), (2048, 2048), interpolation=cv2.INTER_CUBIC)
        m = soft(strings, 2)[..., None]; out = (out * (1 - m) + fill * m).clip(0, 255).astype(np.uint8)
        cv2.imwrite(d + 'head.png', out)
        # the bikini under her clothes: painted out (no pink straps at the neckline)
        b = cv2.imread(RB + 'Sports_Female_01/f021_body_color.png')
        hsv = cv2.cvtColor(b, cv2.COLOR_BGR2HSV); H, S, V = [hsv[..., i].astype(int) for i in range(3)]
        pink = (((H >= 140) | (H <= 8)) & (S >= 70) & (V >= 60))
        pink = cv2.dilate(pink.astype(np.uint8), np.ones((9, 9), np.uint8))
        small = cv2.resize(b, (1024, 1024), interpolation=cv2.INTER_AREA); ms = cv2.resize(pink, (1024, 1024), interpolation=cv2.INTER_NEAREST)
        fill = cv2.resize(cv2.inpaint(small, ms, 9, cv2.INPAINT_TELEA), (2048, 2048), interpolation=cv2.INTER_CUBIC)
        m = soft(pink, 2)[..., None]
        out_b = (b * (1 - m) + fill * m).clip(0, 255).astype(np.uint8)
        # the bikini cups (their own UV island, bottom centre) become skin under her top
        chest = b[700:900, 800:1250].reshape(-1, 3); skin = np.median(chest, 0)
        isl = np.zeros(b.shape[:2], np.uint8); isl[int(2048 * .76):, int(2048 * .27):int(2048 * .73)] = 1
        tile = cv2.resize(b[650:950, 700:1350], (int(2048 * .46) + 1, int(2048 * .24) + 1))
        sk = out_b.copy(); sk[int(2048 * .76):, int(2048 * .27):int(2048 * .27) + tile.shape[1]] = tile[:2048 - int(2048 * .76), :]
        cv2.imwrite(d + 'body.png', np.where(isl[..., None] > 0, sk, out_b))


PREP = {'johnson': johnson, 'anthony': anthony, 'kaori': kaori, 'giloria': blonde_red}
if __name__ == '__main__':
    for c in sys.argv[1:] or PREP: PREP[c](); print('prep', c)
