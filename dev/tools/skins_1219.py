"""官方 2026-12-19 select.rar：五位角色。池邊動作沿用兩套完整動作（使用者 12-19 選「重新上色現有動作」）：
  強森 johnson   = 男主角動作原樣        格羅麗亞 giloria = 女主角動作原樣
  安東尼 anthony = 男主角動作：黑外套、灰白頭髮
  張若蘭 ruolan  = 女主角動作：紅髮、黑上衣、卡其帽、咖啡短褲
  藤原香織 kaori = 女主角動作：深棕髮、藍上衣、草帽
每一張動作圖逐格處理（格子位置取自 assets.json），遮罩用顏色＋該格身體的位置，釣竿這種細長的東西用形態學開運算排除。
輸出 img/ang-<skin>-*.webp、<skin>-idle/fight/walk、anim-catch-<skin>（女）或 <skin>-catch（男），並寫進 assets.json。
動作格位、手的位置等資料完全共用原本那一套（遊戲端在載入時對應），所以五位角色的動作永遠同步。
python3 -I skins_1219.py OUT_DIR [--preview DIR]"""
import sys, json, os
import numpy as np, cv2

OUT = sys.argv[1].rstrip('/') + '/'
PREV = sys.argv[sys.argv.index('--preview') + 1] if '--preview' in sys.argv else None
ONLY = sys.argv[sys.argv.index('--only') + 1].split(',') if '--only' in sys.argv else None
KEYS = sys.argv[sys.argv.index('--keys') + 1].split(',') if '--keys' in sys.argv else None
man = json.load(open(OUT + 'assets.json'))
Q = 90


def frames_for(key, W, H):
    """frame rects (x, y, w, h) in file pixels for one texture"""
    if key.startswith('ang-'):
        return [tuple(v[:4]) for v in man['meta']['ang'][key]['fr'].values()]
    if key.endswith('-walk'):
        n = (man['meta']['boy']['walk'] if key.startswith('boy') else man['meta']['girlWalk'])['n']
        fw = W / n
        return [(int(round(i * fw)), 0, int(round((i + 1) * fw)) - int(round(i * fw)), H) for i in range(n)]
    if key == 'anim-catchgirl':
        a = man['anim']['catchgirl']; cw, ch = a['cw'], a['ch']
        return [((i % a['cols']) * cw, (i // a['cols']) * ch, cw, ch) for i in range(a['n'])]
    return [(0, 0, W, H)]


def hsv_split(bgr):
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    return [hsv[..., i].astype(np.int16) for i in range(3)]


def keep_blobs(m, k, min_area, rel=0., grow=4, connected=False):
    """drop thin things (the rod, laces, strands of the background) and keep solid regions.
    rel: also drop blobs smaller than rel x the largest one. connected: keep every raw pixel joined to a kept blob
    (thin edges such as a hat brim) instead of only those near it."""
    if k <= 1: return m
    ker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
    seed = cv2.morphologyEx(m, cv2.MORPH_OPEN, ker)
    n, lab, st, _ = cv2.connectedComponentsWithStats(seed)
    if n <= 1: return np.zeros_like(m)
    big = st[1:, 4].max()
    good = [i for i in range(1, n) if st[i, 4] >= max(min_area, rel * big)]
    keep = np.isin(lab, good).astype(np.uint8)
    if connected:
        n2, lab2 = cv2.connectedComponents(m)
        ids = np.unique(lab2[keep > 0]); ids = ids[ids > 0]
        return np.isin(lab2, ids).astype(np.uint8)
    g = cv2.dilate(keep, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k + grow, k + grow)))
    return m & g


def body_box(a):
    """the body's vertical extent in a frame, without the rod (opening removes thin parts)"""
    m = (a > 128).astype(np.uint8)
    k = max(5, int(min(m.shape) * .06)) | 1
    o = cv2.morphologyEx(m, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    n, lab, st, _ = cv2.connectedComponentsWithStats(o)
    if n <= 1:
        ys = np.where(m.any(1))[0]
        return (int(ys[0]), int(ys[-1])) if len(ys) else (0, m.shape[0])
    i = 1 + int(np.argmax(st[1:, 4]))
    return int(st[i, 1]), int(st[i, 1] + st[i, 3])


def band(shape, top, hgt, f0, f1):
    m = np.zeros(shape, np.uint8)
    y0, y1 = max(0, int(top + f0 * hgt)), min(shape[0], int(top + f1 * hgt))
    if y1 > y0: m[y0:y1] = 1
    return m


def recolor(bgr, mask, fn):
    """apply fn(H,S,V)->(H,S,V) where mask (0..1 float, feathered) says so"""
    H, S, V = hsv_split(bgr)
    H2, S2, V2 = fn(H.astype(np.float32), S.astype(np.float32), V.astype(np.float32))
    hsv2 = np.stack([np.mod(H2, 180), np.clip(S2, 0, 255), np.clip(V2, 0, 255)], -1).astype(np.uint8)
    out = cv2.cvtColor(hsv2, cv2.COLOR_HSV2BGR).astype(np.float32)
    w = mask[..., None]
    return (bgr.astype(np.float32) * (1 - w) + out * w).astype(np.uint8)


def feather(m, s=.8):
    return cv2.GaussianBlur(m.astype(np.float32), (0, 0), s) if s > 0 else m.astype(np.float32)


# ---------------------------------------------------------------- masks (per frame)
def grow_into(core, loose, r):
    """grow a confident core into the looser colour region around it, at most r pixels"""
    if r <= 0: return core
    return loose & cv2.dilate(core, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)))


def girl_masks(fr, front=False):
    """front: the 漁獲 pose (warm front light, yellow skin); otherwise the angler seen from behind (grey skin)"""
    bgr, a = fr[..., :3], fr[..., 3]
    H, S, V = hsv_split(bgr)
    op = (a > 24).astype(np.uint8)
    top, bot = body_box(a); hgt = max(1, bot - top)
    k = max(3, int(hgt * (.007 if front else .014))) | 1
    # hat first: the low-saturation bright crown + brim at the top of the body
    if front: hat = ((H >= 24) & (H <= 98) & (S <= 90) & (V >= 100)).astype(np.uint8) & op & band(a.shape, top, hgt, -.02, .12)
    else: hat = ((S <= 95) & (V >= 95)).astype(np.uint8) & op & band(a.shape, top, hgt, -.02, .2)
    hk = max(5, int(hgt * (.012 if front else .03))) | 1
    hat = keep_blobs(hat, hk, hk * hk * 3, rel=.3, connected=True)
    # hair: blonde under the hat, only in the hat's columns (the yellow rod runs beside her)
    hb = band(a.shape, top, hgt, -.02, .34)
    if front:
        core = ((H >= 15) & (H <= 40) & (S >= 175) & (V <= 160)).astype(np.uint8) & op & hb
        loose = ((H >= 14) & (H <= 45) & (S >= 135)).astype(np.uint8) & op & hb
        hair = grow_into(keep_blobs(core, k, k * k * 4, rel=.05), loose, k)
    else:
        hair = ((H >= 16) & (H <= 52) & (S >= 52)).astype(np.uint8) & op & hb
    xs = np.where(hat.any(0))[0]
    if len(xs) > 4:
        w = xs[-1] - xs[0]; cols = np.zeros_like(hair); cols[:, max(0, int(xs[0] - .08 * w)):int(xs[-1] + .08 * w) + 1] = 1; hair &= cols
    if not front: hair = keep_blobs(hair, k, k * k * 4, rel=.15, grow=10)
    hat &= (1 - hair)
    # the floral top: a strongly red core, grown into its paler edges (lit skin is never that red)
    tb = band(a.shape, top, hgt, .12, .62)
    if front:
        redish = (((H <= 12) | (H >= 165)) & (S >= 95) & (V >= 30)).astype(np.uint8) & op & tb
        core = keep_blobs(redish & (S >= 125).astype(np.uint8), k, k * k * 4, rel=.3)
        red = grow_into(core, redish, k * 2)
    else:
        redish = (((H <= 14) | (H >= 160)) & (S >= 34) & (V >= 30)).astype(np.uint8) & op & tb
        kc = max(3, k // 2) | 1
        core = keep_blobs(redish & (S >= 70).astype(np.uint8), kc, k * k * 3, rel=.3)
        red = grow_into(core, redish, k * 2)
    denim = ((H >= 86) & (H <= 128) & (S >= 90)).astype(np.uint8) & op & band(a.shape, top, hgt, .3, .8)
    denim = keep_blobs(denim, k, k * k * 4)
    return dict(hair=hair, top=red, hat=hat, shorts=denim)


def boy_masks(fr, front=False):
    bgr, a = fr[..., :3], fr[..., 3]
    H, S, V = hsv_split(bgr)
    op = (a > 24).astype(np.uint8)
    top, bot = body_box(a); hgt = max(1, bot - top)
    k = max(3, int(hgt * .012)) | 1
    # the track jacket is a pure red (hue 0/179); lit skin is orange (hue 11+), so the hand holding it stays skin
    jb = band(a.shape, top, hgt, .1, .7) if front else band(a.shape, 0, hgt, 0, (top - 0) / max(1, hgt) + .7)
    jacket = ((((H <= 7) | (H >= 171)) & (S >= 95) & (V >= 8)) | ((H <= 11) & (S >= 120) & (V <= 130))).astype(np.uint8) & op & jb
    raw = jacket
    jacket = keep_blobs(raw, k, k * k * 3, rel=.04, connected=True)
    jacket |= grow_into(jacket, raw, k)      # thin red strips between the sleeve's white stripes
    # hair: the biggest dark blob in the top part of the body (the head; the rod is thin, the trousers are far below)
    hb = band(a.shape, top, hgt, -.02, .3)
    dark = ((V <= 112) & ~(((H <= 7) | (H >= 171)) & (S >= 95) & (V >= 40))).astype(np.uint8) & op & hb
    hk = max(5, int(hgt * .02)) | 1
    region = keep_blobs(dark, hk, hk * hk * 2, rel=.6)
    region = cv2.morphologyEx(region, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (hk, hk)))
    wgt = np.clip((135 - V) / 45., 0, 1) * region
    return dict(jacket=jacket, hair=wgt)


# ---------------------------------------------------------------- colour recipes
def to_hue(h, smul=1., sadd=0., vmul=1., vadd=0.):
    return lambda H, S, V: (np.full_like(H, h), S * smul + sadd, V * vmul + vadd)


SKINS = {
    'ruolan': dict(base='girl', ops=[
        ('hair', lambda H, S, V: (np.full_like(H, 176.), np.clip(S * .72 + 45, 0, 215), V * .86 + 4)),    # 酒紅色長髮
        ('top', lambda H, S, V: (H, S * .15, V * .2 + 10)),                                               # 黑色上衣
        ('hat', lambda H, S, V: (np.full_like(H, 19.), 70 + (255 - V) * .25, V * .86)),                   # 卡其帽
        ('shorts', lambda H, S, V: (np.full_like(H, 13.), S * .5, V * 1.12 + 6)),                       # 咖啡格紋裙色
    ]),
    'kaori': dict(base='girl', ops=[
        ('hair', lambda H, S, V: (np.full_like(H, 11.), np.clip(S * .7 + 30, 0, 200), V * .62)),        # 深棕長髮
        ('top', lambda H, S, V: (np.full_like(H, 107.), np.clip(S * .85 + 25, 0, 230), V * .9 + 8)),     # 藍色上衣
        ('hat', lambda H, S, V: (np.full_like(H, 22.), 95 + (255 - V) * .3, V * .93)),                    # 草帽
    ]),
    'anthony': dict(base='boy', ops=[
        ('jacket', lambda H, S, V: (H, S * .1, V * .3 + 6)),                                               # 黑外套
        ('hair', lambda H, S, V: (H, S * .05, 92 + V * 1.15)),                                            # 灰白頭髮
    ]),
}

BASE_KEYS = {
    'girl': [k for k in man['meta']['ang'] if k.startswith('ang-girl-')] + ['girl-idle', 'girl-fight', 'girl-walk', 'anim-catchgirl'],
    'boy': [k for k in man['meta']['ang'] if k.startswith('ang-boy-')] + ['boy-idle', 'boy-fight', 'boy-walk', 'boy-catch'],
}


def out_key(skin, base, key):
    if key == 'anim-catchgirl': return 'anim-catch-' + skin
    return key.replace('ang-' + base + '-', 'ang-' + skin + '-').replace(base + '-', skin + '-', 1) if not key.startswith('ang-') else key.replace('ang-' + base + '-', 'ang-' + skin + '-')


def src_file(key):
    if key == 'anim-catchgirl': return man['anim']['catchgirl']['f']
    return man['img'][key]['f']


def process(skin, cfg, key):
    f = OUT + src_file(key)
    im = cv2.imread(f, cv2.IMREAD_UNCHANGED)
    if im.shape[2] == 3: im = np.dstack([im, np.full(im.shape[:2], 255, np.uint8)])
    Hh, Ww = im.shape[:2]
    res = im.copy()
    for (x, y, w, h) in frames_for(key, Ww, Hh):
        fr = im[y:y + h, x:x + w]
        if fr.size == 0 or fr[..., 3].max() < 30: continue
        ms = girl_masks(fr, key == 'anim-catchgirl') if cfg['base'] == 'girl' else boy_masks(fr, key == 'boy-catch')
        bgr = fr[..., :3].copy()
        for name, fn in cfg['ops']:
            m = feather(ms[name], 1.2 if ms[name].dtype != np.uint8 else .8) * (fr[..., 3] > 0)
            if m.max() <= 0: continue
            bgr = recolor(bgr, m, fn)
        res[y:y + h, x:x + w, :3] = bgr
    ok = out_key(skin, cfg['base'], key)
    name = 'img/' + ok + '.webp'
    cv2.imwrite(OUT + name, res, [cv2.IMWRITE_WEBP_QUALITY, Q])
    if key == 'anim-catchgirl':
        man['anim'][ok[5:]] = dict(man['anim']['catchgirl'], f=name)
    else:
        man['img'][ok] = dict(man['img'][key], f=name)
    if PREV:
        os.makedirs(PREV, exist_ok=True)
        fr0 = frames_for(key, Ww, Hh)
        tiles = []
        for (x, y, w, h) in fr0[::max(1, len(fr0) // 6)][:6]:
            pair = []
            for src in (im, res):
                t = src[y:y + h, x:x + w]; al = t[..., 3:] / 255.
                pair.append((t[..., :3] * al + np.array([160, 140, 90]) * (1 - al)).astype(np.uint8))
            tiles.append(np.concatenate(pair, 1))
        hm = max(t.shape[0] for t in tiles)
        tiles = [cv2.copyMakeBorder(t, 0, hm - t.shape[0], 0, 6, cv2.BORDER_CONSTANT, value=(40, 40, 40)) for t in tiles]
        sheet = np.concatenate(tiles, 1)
        s = min(1., 1900 / sheet.shape[1], 1000 / sheet.shape[0])
        cv2.imwrite(f'{PREV}/{ok}.jpg', cv2.resize(sheet, None, fx=s, fy=s, interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 86])
    return ok


done = []
for skin, cfg in SKINS.items():
    if ONLY and skin not in ONLY: continue
    for key in BASE_KEYS[cfg['base']]:
        if KEYS and key not in KEYS: continue
        done.append(process(skin, cfg, key))
man['meta']['skins'] = {s: c['base'] for s, c in SKINS.items()}
json.dump(man, open(OUT + 'assets.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('skins ok', len(done))
