# Paint each girl's face from her official select card (女主角: the original art) onto the girl1 head:
# the card face is warped (thin-plate spline on eyes / nose / mouth / chin / face outline) onto a front view of the head,
# and every front-view pixel is written back to the atlas texel it shows.   python3 face.py CID
import sys, json, numpy as np, cv2
from scipy.interpolate import RBFInterpolator
CID = sys.argv[1]
F = np.load('/home/claude/work/dress/faceuv.npz'); U, V, FC, MASK = F['U'], F['V'], F['F'], F['mask']
M = np.load('/home/claude/work/dress/maps2048.npz'); CLS = M['cls']; PART = M['part']; BN = [str(b) for b in M['bones']]
TEXP = f'/home/claude/char3d/girl/{CID}_tex.png'
tex = cv2.imread(TEXP).astype(np.float32); S = tex.shape[0]
# render landmarks (1024 front view): eyes, nose tip, mouth, chin, outline at eye level / cheeks / jaw
R_PTS = np.array([[378, 497], [640, 496], [512, 650], [512, 743], [512, 905], [305, 495], [720, 495], [318, 650], [705, 650], [395, 830], [630, 830]], float)
CARDS = {
    'giloria': ('character-2.png', [[142.5, 92.5], [182.5, 91], [157.5, 105], [162.5, 116], [163.75, 131], [135, 93], [190, 95], [138.75, 107.5], [188.75, 107.5], [147.5, 120], [181, 122.5]]),
    'ruolan': ('character-4.png', [[135, 90], [168.75, 90], [155, 105], [148.75, 113.75], [150, 128.75], [126.25, 90], [180, 91], [128.75, 106.25], [177.5, 106.25], [138.75, 120], [165, 120]]),
    'kaori': ('character-5.png', [[86.25, 91.25], [127.5, 91.25], [100, 106], [107.5, 117.5], [105, 132.5], [76.25, 92.5], [142.5, 92.5], [78.75, 108.75], [138.75, 108.75], [88.75, 125], [123.75, 125]]),
    'heroine': ('girl_catch0.png', [[181.7, 108.3], [230, 106.7], [206, 135], [206, 154], [205, 180], [172, 108], [240, 106], [170, 133], [243, 133], [180, 167], [233, 165]]),
}
fn, cp = CARDS[CID]
card = cv2.imread('/home/claude/work/dress/' + fn, cv2.IMREAD_UNCHANGED)
UP = 4
cardU = cv2.resize(card[..., :3], None, fx=UP, fy=UP, interpolation=cv2.INTER_LANCZOS4).astype(np.float32)
C_PTS = np.array(cp, float) * UP
tps = RBFInterpolator(R_PTS, C_PTS, kernel='thin_plate_spline', smoothing=0.0)
H, W = U.shape
poly = np.array([(305, 462), (720, 462), (715, 620), (660, 800), (580, 880), (512, 906), (445, 880), (365, 800), (310, 620)], np.int32)
reg = np.zeros((H, W), np.uint8); cv2.fillPoly(reg, [poly], 255)
reg = cv2.GaussianBlur(reg.astype(np.float32), (0, 0), 9) / 255
ys, xs = np.nonzero((reg > .02) & MASK)
tu = np.clip((U[ys, xs] * S).astype(int), 0, S - 1); tv = np.clip((V[ys, xs] * S).astype(int), 0, S - 1)
cls = CLS[tv, tu]; head = PART[tv, tu] == BN.index('Head')
ok = (cls != 4) & head                                  # not on the bangs, only the head
ys, xs, tu, tv = ys[ok], xs[ok], tu[ok], tv[ok]
cxy = tps(np.c_[xs, ys].astype(float))
nn = len(cxy); pad = (-nn) % 1024
mx = np.r_[cxy[:, 0], np.zeros(pad)].astype(np.float32).reshape(-1, 1024); my = np.r_[cxy[:, 1], np.zeros(pad)].astype(np.float32).reshape(-1, 1024)
smp = cv2.remap(cardU, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).reshape(-1, 3)[:nn]
# colour: match the card's skin to the body's skin (keep the card's eyes / lines / blush relative to it)
hsv = cv2.cvtColor(np.clip(smp, 0, 255).astype(np.uint8).reshape(-1, 1, 3), cv2.COLOR_BGR2HSV).reshape(-1, 3).astype(int)
skinlike = (hsv[:, 2] > 150) & (hsv[:, 1] > 25) & (hsv[:, 1] < 140) & ((hsv[:, 0] < 25) | (hsv[:, 0] > 170))
card_med = np.median(smp[skinlike], 0) if skinlike.sum() > 50 else np.median(smp, 0)
body_med = np.median(tex[tv, tu], 0)
k = np.clip(body_med / np.maximum(card_med, 1), .6, 1.4)
smp = np.clip(smp * k * .55 + smp * .45, 0, 255)          # half-way: a touch of the card's lighter anime skin stays
w = reg[ys, xs] * np.clip((FC[ys, xs] - .25) / .35, 0, 1)
acc = np.zeros((S, S, 3), np.float32); wa = np.zeros((S, S), np.float32)
np.add.at(acc, (tv, tu), smp * w[:, None]); np.add.at(wa, (tv, tu), w)
hit = wa > 1e-3
col = np.zeros_like(acc); col[hit] = acc[hit] / wa[hit][:, None]
cnt = np.zeros((S, S), np.float32); np.add.at(cnt, (tv, tu), 1.0)
wavg = np.zeros((S, S), np.float32); wavg[hit] = wa[hit] / np.maximum(cnt[hit], 1)
# close tiny gaps between hit texels
k3 = np.ones((3, 3), np.uint8)
for _ in range(2):
    d = cv2.dilate(col, k3); dw = cv2.dilate(wavg, k3); g = (~hit) & (dw > 0) & (cv2.dilate(hit.astype(np.uint8), k3) > 0)
    col[g] = d[g]; wavg[g] = dw[g] * .8; hit = hit | g
out = tex * (1 - wavg[..., None]) + col * wavg[..., None]
cv2.imwrite(TEXP, np.clip(out, 0, 255).astype(np.uint8))
print(CID, 'face texels', int(hit.sum()), 'skin k', np.round(k, 2))
