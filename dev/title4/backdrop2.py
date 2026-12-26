"""V4 遠景（第二版，全螢幕）：晨光湖岸。
- 天空與左側近岸樹林：官方封面原畫（去標誌、去殘留筆觸、去樹林裡的白色水花斑點），不重畫。
- 對岸：程序生成、不重複的三層（遠山、丘陵、樹線），從左側樹林後方一路延伸到畫面最右邊，有空氣透視與晨霧。
- 封面沒有的部分（手機版上方的天空、平板的左右兩側）用 LaMa 往外補，再往天頂漸層。
- 地平線以下只放湖色（水面在遊戲裡用 3D 即時畫）。
輸出（在 cwd）：bg_mobile.png（邏輯 [-190,-520]–[910,1280]，1.5 px/單位）、bg_desktop.png（邏輯 [0,0]–[3276,1280]，1.25 px/單位）、bg_meta.json
用法：cd ART_DIR && python3 -I backdrop2.py   （需要 nologo1440.png、/home/claude/models/big-lama.pt）"""
import numpy as np, cv2, json, os, torch, torch.jit._serialization as S
from PIL import Image
model = S.load('/home/claude/models/big-lama.pt', map_location='cpu'); model.eval()
torch.set_num_threads(2)

def lama(img, mk):
    h, w = mk.shape; H, W = (h + 7) // 8 * 8, (w + 7) // 8 * 8
    ip = np.zeros((H, W, 3), np.uint8); ip[:h, :w] = img; mp = np.zeros((H, W), np.uint8); mp[:h, :w] = mk; ip[mp > 0] = 0
    x = torch.from_numpy(ip).permute(2, 0, 1)[None].float() / 255; m = torch.from_numpy((mp > 0).astype(np.float32))[None, None]
    with torch.no_grad(): y = model(x, m)
    return (y[0].permute(1, 2, 0).numpy().clip(0, 1) * 255).astype(np.uint8)[:h, :w]

HZ2 = 1220                                   # horizon in cover-2x px (cover 610)
C = np.asarray(Image.open('nologo1440.png').convert('RGB'))          # cover at 2x (1440 x 2560)

# ---------------- 1. clean the cover: old rod / line remnants in the haze band, white spray specks in the forest ----------------
def clean_cover():
    if os.path.exists('cover_clean2x.png'): return np.asarray(Image.open('cover_clean2x.png').convert('RGB'))
    c = C.copy()
    # (a) haze band (same rule as the first version, at 1x)
    c720 = cv2.resize(C, (720, 1280), interpolation=cv2.INTER_AREA)
    reg = c720[:700].copy(); hsv = cv2.cvtColor(reg, cv2.COLOR_RGB2HSV).astype(int)
    odd = np.zeros(reg.shape[:2], bool); odd[330:640, 300:720] = True
    odd &= ((hsv[..., 1] > 85) & ((reg[..., 0].astype(int) - reg[..., 2] > 45) | (reg[..., 2].astype(int) - reg[..., 0] > 25))) | (hsv[..., 2] > 238)
    odd = cv2.dilate(odd.astype(np.uint8), np.ones((9, 9), np.uint8)); odd[:, :300] = 0
    fix = lama(reg, odd)
    up = cv2.resize(fix, (1440, 1400), interpolation=cv2.INTER_CUBIC); om = cv2.resize(odd, (1440, 1400), interpolation=cv2.INTER_NEAREST)
    c[:1400][om > 0] = up[om > 0]
    # (b) forest specks: small bright, low-saturation dots on the foliage (left forest, cover-2x x < 900, y 640..1260)
    y0, y1, x1 = 640, 1260, 900
    reg = c[y0:y1, :x1].copy(); lum = cv2.cvtColor(reg, cv2.COLOR_RGB2GRAY)
    th = cv2.morphologyEx(lum, cv2.MORPH_TOPHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)))
    hsv = cv2.cvtColor(reg, cv2.COLOR_RGB2HSV)
    med = cv2.medianBlur(lum, 31)
    sp = (th > 38) & (lum > 120) & (hsv[..., 1] < 120) & (med < 150)          # bright dot on darker foliage (not the fog bank)
    n, lab, st, _ = cv2.connectedComponentsWithStats(sp.astype(np.uint8), 8)
    keep = np.zeros_like(sp)
    for i in range(1, n):
        if st[i, cv2.CC_STAT_AREA] <= 180: keep[lab == i] = True
    keep = cv2.dilate(keep.astype(np.uint8), np.ones((7, 7), np.uint8))
    print('forest specks', int(keep.sum()), 'px in', n - 1, 'blobs')
    if keep.any(): c[y0:y1, :x1] = np.where(keep[..., None] > 0, lama(reg, keep), reg)
    Image.fromarray(c).save('cover_clean2x.png')
    return c
CC = clean_cover()

# ---------------- 2. noise in cover-2x coordinates (resolution independent, the same for every target) ----------------
NX0, NY0 = -1200, -1600                      # lattice origin (cover-2x px)
def lattice(seed, cell, nx=None, ny=None):
    r = np.random.default_rng(seed); nx = nx or int(6000 / cell) + 4; ny = ny or int(4400 / cell) + 4
    return r.random((ny, nx)).astype(np.float32), cell
def sample2(L, X, Y):                         # value noise (bicubic lattice) at arrays X, Y (cover-2x px)
    G, cell = L; mx = ((X - NX0) / cell).astype(np.float32); my = ((Y - NY0) / cell).astype(np.float32)
    return cv2.remap(G, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
def fbm2(X, Y, cell, oct, seed, gain=.5):
    v = 0; a = 1; s = 0
    for o in range(oct): v = v + a * (sample2(lattice(seed + o, cell / 2 ** o), X, Y) - .5); s += a; a *= gain
    return v / s
def fbm1(X, cell, oct, seed, gain=.55):       # 1-D profile (ridges): smoothstep value noise
    v = np.zeros_like(X, np.float64); a = 1; s = 0
    for o in range(oct):
        r = np.random.default_rng(seed * 31 + o); c = cell / 2 ** o; u = (X - NX0) / c; i = np.floor(u).astype(int); f = u - i
        tab = r.random(int(i.max()) + 3); f = f * f * (3 - 2 * f)
        v += a * ((tab[i] * (1 - f) + tab[i + 1] * f) - .5); s += a; a *= gain
    return v / s

# ---------------- 3. one target = a logical rectangle at a pixel scale, with its mapping to cover-2x ----------------
HZC = np.array([.88, .86, .82])               # horizon haze colour (linear-ish 0..1, display space)
LAKE = np.array([70, 104, 108]) / 255
def grade(f, hy, mist_px):
    lum = f @ np.array([.3, .59, .11]); warm = f[..., 0] - f[..., 2]
    f[..., 0] -= .2 * np.clip(warm, 0, None) * (1 - lum * .6)        # sunset orange -> soft morning gold
    f[..., 2] += .06 * (1 - lum) + .025                               # cool shade, fresh air
    f = f * .94 + .05
    y = np.arange(f.shape[0])[:, None, None]
    band = np.exp(-((y - hy) / mist_px) ** 2) * .22                   # morning mist on the far shore
    f = f * (1 - band) + np.array([.85, .9, .92]) * band
    return np.clip(f, 0, 1)

def target(name, X0, Y0, W, H, sc, k, hz, sides=False):
    """logical rect [X0, X0+W] x [Y0, Y0+H] at sc px/unit; cover x2 = 2*xl/k, cover y2 = 2*(610 - (hz - yl)/k)"""
    PW, PH = int(round(W * sc)), int(round(H * sc))
    xl = X0 + (np.arange(PW) + .5) / sc; yl = Y0 + (np.arange(PH) + .5) / sc
    X2 = (2 * xl / k).astype(np.float32); Y2 = (2 * (610 - (hz - yl) / k)).astype(np.float32)
    XX, YY = np.meshgrid(X2, Y2)
    hy = int(round((hz - Y0) * sc))           # horizon row in the output
    px2 = sc * k / 2                          # output px per cover-2x px
    src = CC.astype(np.float32) / 255
    if px2 < 1: src = cv2.GaussianBlur(src, (0, 0), .5 / px2)
    cov = cv2.remap(src, XX, YY, cv2.INTER_CUBIC if px2 > 1 else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    # --- above the painting (mobile, under the status bar): its top edge continues upwards, smoothing into a calm zenith
    topc = cv2.GaussianBlur(src[0:36].mean(0)[None], (0, 0), 90)[0]
    xb = np.clip(X2, 0, 1439).astype(int)
    up = np.clip(-YY / 300, 0, 1)[..., None]; up = up * up * (3 - 2 * up)
    zen = topc[xb][None] * np.array([.9, .91, .95])
    above = (topc[xb][None] * (1 - up) + zen * up) + (fbm2(XX, YY, 220, 3, 71) * .03)[..., None]
    wtop = np.clip((140 - YY) / 160, 0, 1)[..., None]; wtop = wtop * wtop * (3 - 2 * wtop)
    cov = cov * (1 - wtop) + above * wtop
    # --- left of the painting (desktop under a landscape notch): its left columns, very soft (mobile sides use LaMa below)
    yr = np.clip(YY, 0, 2559).astype(int)
    if XX.min() < 0:
        mir = cv2.remap(cv2.GaussianBlur(src, (0, 0), 10), np.abs(XX), np.clip(YY, 0, 2559), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        wl = np.clip(-XX / 40, 0, 1)[..., None]
        cov = cov * (1 - wl) + mir * wl
    # --- sky continuation where the old cover had the fish + spray (x2 >= 560, y2 >= 660) and to the right of the cover
    bandc = cv2.GaussianBlur(CC[600:660].astype(np.float32).mean(0)[None] / 255, (0, 0), 120)[0]
    edge = bandc[1300:1440].mean(0)
    wout = np.clip((X2 - 1300) / 400, 0, 1)[:, None]
    bcol = bandc[xb] * (1 - wout) + edge * wout
    t = np.clip((Y2 - 660) / (HZ2 - 660), 0, 1)[:, None, None]
    skyx = bcol[None] * (1 - t) + HZC * t
    skyx = skyx + (fbm2(XX, YY, 260, 3, 11) * .05)[..., None]
    # right of the cover, above the band (desktop): per-row colour of the cover's right columns, soft wisps
    rowc = cv2.GaussianBlur(CC[:, 1100:1440].astype(np.float32).mean(1)[:, None] / 255, (0, 0), 60)[:, 0]
    rightsky = rowc[yr] + (fbm2(XX, YY, 340, 4, 81) * .06)[..., None]
    t2 = np.clip((YY - 560) / 100, 0, 1)[..., None]
    rightfill = rightsky * (1 - t2) + skyx * t2
    ur = np.clip((XX - 470) / 330, 0, 1); ur = ur * ur * (3 - 2 * ur)
    uv_ = np.clip((YY - 600) / 220, 0, 1); rep = (ur * uv_ * uv_ * (3 - 2 * uv_))[..., None]
    f = cov * (1 - rep) + skyx * rep
    if not sides and X2.max() > 1440:
        u = np.clip((XX - 1060) / 380, 0, 1); wr = (u * u * (3 - 2 * u))[..., None]
        f = f * (1 - wr) + np.where((YY < 660)[..., None], rightfill, skyx) * wr
    else:
        wr = np.clip((XX - 1380) / 60, 0, 1)[..., None]
        f = f * (1 - wr) + skyx * wr

    # --- far shore: three layers, continuous across the whole width, hidden behind the left forest
    yy = YY
    rise = np.clip((X2 - 300) / 1400, 0, 1)
    # distant mountains: soft, very hazy, their feet lost in the morning mist
    rid = 1 - np.abs(2 * (fbm1(X2, 520, 3, 3) + .5) - 1); rid = rid * rid
    mtn = HZ2 - (26 + 42 * rise + 36 * rid * (.45 + .8 * rise) + 22 * fbm1(X2, 1300, 2, 2) + 18 * fbm1(X2, 170, 3, 4) + 8 * fbm1(X2, 64, 3, 6) + 3 * fbm1(X2, 22, 2, 5))
    a = np.clip((yy - mtn[None, :]) / 1.6, 0, 1) * (yy < HZ2 + 14) * np.clip((XX - 300) / 200, 0, 1)
    a = a * (1 - .55 * np.clip((yy - mtn[None, :]) / np.maximum(HZ2 - mtn[None, :], 1), 0, 1) ** 1.5)    # mist at the base
    c = np.array([.56, .6, .66]) * (1 + fbm2(XX, YY, 90, 4, 21)[..., None] * .06)
    c = c * .62 + HZC * .38
    f = f * (1 - a[..., None] * .8) + c * a[..., None] * .8
    # mid hills: greener, closer
    hil = HZ2 - (20 + 18 * fbm1(X2, 620, 3, 7) + 9 * fbm1(X2, 150, 3, 8) + 3 * fbm1(X2, 28, 3, 9))
    a = np.clip((yy - hil[None, :]) / 1.2, 0, 1) * (yy < HZ2 + 14) * np.clip((XX - 340) / 160, 0, 1)
    sh = np.clip((yy - hil[None, :]) / 40, 0, 1)[..., None]
    c = np.array([.36, .44, .40]) * (1 + fbm2(XX, YY, 40, 4, 31)[..., None] * .14) * (1 - .12 * sh)
    c = c * .7 + HZC * .3
    f = f * (1 - a[..., None]) + c * a[..., None]
    # tree line on the far shore: crowns, leaf clumps from noise, darker underneath
    rr = np.random.default_rng(12); crown = np.zeros_like(X2, np.float64); xc = X2.min() - 30
    while xc < X2.max() + 30:
        w = rr.uniform(6, 16); h = rr.uniform(3, 8)
        crown = np.maximum(crown, h * np.sqrt(np.clip(1 - ((X2 - xc) / w) ** 2, 0, 1))); xc += w * rr.uniform(.55, 1.1)
    tre = HZ2 - (8 + 7 * fbm1(X2, 380, 3, 13) + crown + 1.2 * fbm1(X2, 9, 2, 14))
    clump = fbm2(XX, YY, 12, 3, 41) + .6 * fbm2(XX, YY, 4.5, 2, 51)
    green = np.array([.22, .28, .17]) * (1 + .6 * clump[..., None]) + np.array([.12, .1, .04]) * np.clip(clump[..., None] * 2.2, 0, 1)
    a = np.clip((yy - tre[None, :]) / 1.0, 0, 1) * (yy < HZ2 + 14) * np.clip((XX - 380) / 160, 0, 1)
    under = np.clip((yy - tre[None, :]) / 20, 0, 1)[..., None]
    c = green * (1 - .3 * under); c = c * .78 + HZC * .22
    f = f * (1 - a[..., None]) + c * a[..., None]
    # the far shore fades into haze at the far right end of the picture (wider screens clamp the last column)
    if X2.max() > 1440:   # desktop only (the mobile picture ends at the cover's own edge)
        fe = np.clip((X2.max() - XX) / 240, 0, 1)[..., None]; f = f * fe + skyx * (1 - fe)
    # shoreline: a faint bright line of mist right at the water
    sl = np.exp(-((yy - (HZ2 + 6)) / 4) ** 2)[..., None] * np.clip((XX - 420) / 160, 0, 1)[..., None] * .3
    f = f * (1 - sl) + np.array([.86, .88, .87]) * sl
    f[hy + int(round(7 * px2)):] = LAKE
    f = np.clip(f, 0, 1)
    # --- tablets: the painting's left and right sides do not exist. LaMa, full resolution, one strip per side
    if sides:
        u8 = (f * 255).astype(np.uint8)
        def strip(mask, xa, xb, ya, yb):
            m = mask[ya:yb, xa:xb].astype(np.uint8); crop = u8[ya:yb, xa:xb].copy()
            fill = lama(crop, cv2.dilate(m, np.ones((5, 5), np.uint8))).astype(np.float32) / 255
            w = np.maximum(cv2.GaussianBlur(m.astype(np.float32), (0, 0), 5), m)[..., None]
            f[ya:yb, xa:xb] = f[ya:yb, xa:xb] * (1 - w) + fill * w
        cx0 = int(round((0 - X0) * sc)); cx1 = int(round((720 - X0) * sc))
        L = (XX < 0) & (YY < HZ2 + 14); strip(L, 0, min(PW, cx0 + 520), 0, min(PH, hy + 30))
        u8 = (f * 255).astype(np.uint8)
        R = (XX > 1440) & (YY < 700); yb = int(round((360 - Y0) * sc))
        strip(R, max(0, cx1 - 520), PW, 0, yb)
    f = grade(f, hy, 64 * sc)
    out = (f * 255 + .5).astype(np.uint8)
    Image.fromarray(out).save(f'bg_{name}.png'); print(name, out.shape, 'horizon row', hy)
    return {'x': X0, 'y': Y0, 'w': W, 'h': H, 'scale': sc, 'horizon': hz, 'k': k}

meta = {}
meta['mobile'] = target('mobile', 0, -150, 720, 790, 2.0, 1.0, 610)
meta['desktop'] = target('desktop', -160, -120, 3270, 920, 1.25, 1.96, 760)
json.dump(meta, open('bg_meta.json', 'w'), indent=1)
