"""V4 遠景：晨光湖岸。天空與左側近岸樹林直接用官方封面（去掉標誌與殘留筆觸，等比例放大、不拼貼），
對岸的遠山與遠樹線是程序生成的剪影（輪廓由噪聲產生，裡面填封面樹林的筆觸），加空氣透視與晨霧，最後做晨光調色。
地平線以下只放湖色，水面在遊戲裡用 3D 即時畫。輸出 bg_mobile.png / bg_desktop.png / bg_meta.json。"""
import numpy as np, cv2, json, torch, torch.jit._serialization as S
from PIL import Image
model = S.load('/home/claude/models/big-lama.pt', map_location='cpu'); model.eval()
rng = np.random.default_rng(7)
def lama(img, mk):
    h, w = mk.shape; H, W = (h + 7) // 8 * 8, (w + 7) // 8 * 8
    ip = np.zeros((H, W, 3), np.uint8); ip[:h, :w] = img; mp = np.zeros((H, W), np.uint8); mp[:h, :w] = mk; ip[mp > 0] = 0
    x = torch.from_numpy(ip).permute(2, 0, 1)[None].float() / 255; m = torch.from_numpy((mp > 0).astype(np.float32))[None, None]
    with torch.no_grad(): y = model(x, m)
    return (y[0].permute(1, 2, 0).numpy().clip(0, 1) * 255).astype(np.uint8)[:h, :w]
C = np.asarray(Image.open('nologo1440.png').convert('RGB'))          # cover at 2x; cover coords = px / 2
c720 = cv2.resize(C, (720, 1280), interpolation=cv2.INTER_AREA)
# clean the sky/haze band of old rod/line remnants and specks (cover x 300..720, y 330..640)
reg = c720[:700].copy(); hsv = cv2.cvtColor(reg, cv2.COLOR_RGB2HSV).astype(int)
odd = np.zeros(reg.shape[:2], bool); odd[330:640, 300:720] = True
odd &= ((hsv[..., 1] > 85) & ((reg[..., 0].astype(int) - reg[..., 2] > 45) | (reg[..., 2].astype(int) - reg[..., 0] > 25))) | (hsv[..., 2] > 238)
odd = cv2.dilate(odd.astype(np.uint8), np.ones((9, 9), np.uint8)); odd[:, :300] = 0
fix = lama(reg, odd)
SKY = C[:1400].copy(); up = cv2.resize(fix, (1440, 1400), interpolation=cv2.INTER_CUBIC); om = cv2.resize(odd, (1440, 1400), interpolation=cv2.INTER_NEAREST)
SKY[om > 0] = up[om > 0]
# foliage texture for the far tree lines (dense painted leaves from the cover's left forest), mirrored into a seamless tile
pat = C[1160:1600, 40:460].astype(np.float32)
tile = np.concatenate([pat, pat[:, ::-1]], 1); tile = np.concatenate([tile, tile[::-1]], 0)
def fbm(n, oct=5, base=1.0, seed=0):
    r = np.random.default_rng(seed); x = np.zeros(n)
    for o in range(oct):
        k = int(4 * 2 ** o * base) + 1; pts = r.normal(0, 1, k); xi = np.linspace(0, k - 1, n)
        x += np.interp(xi, np.arange(k), pts) * .5 ** o
    return x / 1.9
def crowns(n, scale, seed):          # bumpy tree-crown profile
    r = np.random.default_rng(seed); prof = np.zeros(n); x = np.arange(n)
    c = 0
    while c < n:
        w = r.uniform(.6, 1.5) * scale; h = r.uniform(.5, 1.0) * scale * .55
        prof = np.maximum(prof, h * np.sqrt(np.clip(1 - ((x - c) / w) ** 2, 0, 1)))
        c += w * r.uniform(.7, 1.2)
    return prof
def grade(f, hy):
    lum = f @ np.array([.3, .59, .11]); warm = f[..., 0] - f[..., 2]
    f[..., 0] -= .2 * np.clip(warm, 0, None) * (1 - lum * .6)        # sunset orange -> soft morning gold
    f[..., 2] += .06 * (1 - lum) + .025                               # cool shade, fresh air
    f = f * .94 + .05
    H = f.shape[0]; y = np.arange(H)[:, None, None]
    band = np.exp(-((y - hy) / (H * .05)) ** 2) * .22                 # morning mist on the far shore
    f = f * (1 - band) + np.array([.85, .9, .92]) * band
    return np.clip(f, 0, 1)
HZ = 610                                    # horizon in cover coords
def painting():
    """the backdrop in cover space at 2x (1440 wide, horizon at 1220): original sky + left forest; the smeared right half of
    the old cover (x>=280, y>=330, where the jumping fish and its spray used to be) is replaced by sky + far hills + tree line."""
    W, Hh = 1440, 2 * HZ + 40
    f = SKY[:Hh].astype(np.float32) / 255
    x = np.arange(W)[None, :]; y = np.arange(Hh)[:, None]
    # region to replace (soft edge towards the left forest)
    rep = np.clip((x - 560) / 120, 0, 1) * np.clip((y - 660) / 80, 0, 1)
    # sky continuation: the clouds' lower band (y 620..660 at 2x) stretched down and fading into horizon haze
    band = cv2.GaussianBlur(f[600:660].mean(0)[None], (0, 0), 70)[0]   # per-column colour, smoothed (no streaks)
    hz_col = np.array([.88, .86, .82])
    t = np.clip((y - 660) / (2 * HZ - 660), 0, 1)[..., None]
    skyx = band[None] * (1 - t) + hz_col * t
    lf = cv2.GaussianBlur(cv2.resize(rng.normal(0, 1, (Hh // 40 + 2, W // 40 + 2)).astype(np.float32), (W, Hh), interpolation=cv2.INTER_CUBIC), (0, 0), 30)[..., None] * 3
    skyx = skyx + lf * .025
    f = f * (1 - rep[..., None]) + skyx * rep[..., None]
    hy = 2 * HZ; xx = np.arange(W)
    sky_col = hz_col
    # far hills (hazy), across the whole width but hidden behind the left forest
    ridge = hy - (100 + 38 * fbm(W, 3, .6, 3) + 18 * np.sin(xx / W * 2.2 + .7))
    yy = np.arange(Hh)[:, None]
    mh = np.clip((yy - ridge[None, :]) / 3, 0, 1) * (yy < hy + 12)
    mh *= np.clip((xx[None, :] - 420) / 160, 0, 1)
    hill = sky_col * .55 + np.array([.42, .5, .54]) * .45
    hill = hill * (1 - .25 * np.clip((yy - ridge[None, :]) / 180, 0, 1)[..., None])
    f = f * (1 - mh[..., None] * .9) + hill * mh[..., None] * .9
    # tree line on the far shore: bumpy crowns filled with the cover's painted foliage, hazed
    for li, (hgt, haze, sd) in enumerate([(84, .42, 5), (52, .22, 6)]):
        top = hy - (hgt * .4 + crowns(W, hgt * 1.25, sd) + 6 * fbm(W, 5, 2, sd)) - li * 4
        m = np.clip((yy - top[None, :]) / 2.4, 0, 1) * (yy < hy + 12)
        m *= np.clip((xx[None, :] - 380) / 140, 0, 1)
        tl = cv2.resize(tile, (int(tile.shape[1] * .5), int(tile.shape[0] * .5)), interpolation=cv2.INTER_AREA)
        tex = np.tile(tl, (Hh // tl.shape[0] + 2, W // tl.shape[1] + 2, 1))[:Hh, :W] / 255
        shade = np.clip((yy - top[None, :]) / (hgt * 2.2), 0, 1)[..., None]
        col = tex * (1 - .35 * shade) * np.array([.92, 1.0, .9])
        col = col * (1 - haze) + sky_col * haze
        f = f * (1 - m[..., None]) + col * m[..., None]
    f[hy + 12:] = np.array([70, 104, 108]) / 255
    return grade(f, hy)
P = painting()
Image.fromarray((P * 255).astype(np.uint8)).save('painting.png')
def build(Wl, Hl, scale, horizon, k, paint_w=None):
    W, H = int(Wl * scale), int(Hl * scale); hy = int(horizon * scale)
    s = k * scale / 2
    pi = cv2.resize(P, (int(P.shape[1] * s), int(P.shape[0] * s)), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
    oy = int(hy - 2 * HZ * s)
    out = np.zeros((H, W, 3), np.float32) + np.array([70, 104, 108]) / 255
    ya, yb = max(0, oy), min(H, oy + pi.shape[0]); w0 = min(W, pi.shape[1])
    out[ya:yb, :w0] = pi[ya - oy:yb - oy, :w0]
    if ya > 0: out[:ya, :w0] = out[ya:ya + 1, :w0]
    if w0 < W:      # beyond the painting (desktop, under the login panel's glass): colours of its right edge, softly
        col = cv2.GaussianBlur(out[:, w0 - 40:w0].mean(1, keepdims=True), (0, 0), 40)          # per-row colour, very smooth
        ramp = np.clip((np.arange(W - w0)[None, :] / (W - w0)), 0, 1)[..., None]
        out[:, w0:] = col * (1 - .35 * ramp) + np.array([.16, .25, .28]) * .35 * ramp
        k = 90; t = np.linspace(0, 1, k)[None, :, None]
        out[:, w0 - k:w0] = out[:, w0 - k:w0] * (1 - t) + col * t
    out[hy + int(6 * scale):] = np.array([70, 104, 108]) / 255
    return (out * 255).astype(np.uint8), hy
mob, _ = build(720, 1280, 1.5, 610, 1.0)
Image.fromarray(mob).save('bg_mobile.png')
desk, _ = build(2275, 1280, 1.25, 760, 1.96)
Image.fromarray(desk).save('bg_desktop.png')
json.dump({'mobile': {'w': 720, 'h': 1280, 'scale': 1.5, 'horizon': 610}, 'desktop': {'w': 2275, 'h': 1280, 'scale': 1.25, 'horizon': 760, 'paint_w': 1411}}, open('bg_meta.json', 'w'))
print('ok', mob.shape, desk.shape)
