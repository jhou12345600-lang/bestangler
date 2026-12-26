"""V4 前景石台（第二版）：在 rock.py 的成品（封面原畫的石塊）上
1. 往左延伸 330 px（石牆左段鏡射，接縫用 LaMa 補平，頂邊照原本的斜率往左上延伸），讓石台一路延伸出畫面左緣；
2. 依晨光逆光調色：石面降飽和、壓暗（原本偏螢光綠），頂邊的亮面收窄變柔，靠水的下緣加一點潮濕的深色。
輸入 rock.png（720 x 384，頂邊 y = 45 + 0.215x），輸出 rock2.png（1050 x 454，頂邊 y = 115 + 0.215(x - 330)）。
用法：cd ART_DIR && python3 -I rock2.py"""
import numpy as np, cv2, torch, torch.jit._serialization as S
from PIL import Image, ImageDraw
model = S.load('/home/claude/models/big-lama.pt', map_location='cpu'); model.eval()
def lama(img, mk):
    h, w = mk.shape; H, W = (h + 7) // 8 * 8, (w + 7) // 8 * 8
    ip = np.zeros((H, W, 3), np.uint8); ip[:h, :w] = img; mp = np.zeros((H, W), np.uint8); mp[:h, :w] = mk; ip[mp > 0] = 0
    x = torch.from_numpy(ip).permute(2, 0, 1)[None].float() / 255; m = torch.from_numpy((mp > 0).astype(np.float32))[None, None]
    with torch.no_grad(): y = model(x, m)
    return (y[0].permute(1, 2, 0).numpy().clip(0, 1) * 255).astype(np.uint8)[:h, :w]
R = np.asarray(Image.open('rock.png').convert('RGBA')).astype(np.float32)
EX, EY = 330, 70
W, H = 720 + EX, 384 + EY
def top(x): return 115 + 0.215 * (x - EX)            # ledge top edge in the new image
rgb = np.zeros((H, W, 3), np.float32); al = np.zeros((H, W), np.float32)
rgb[EY:, EX:] = R[..., :3]; al[EY:, EX:] = R[..., 3]
# left extension: the stone wall's left 330 px mirrored, each column shifted so the ledge line stays straight
src = R[..., :3]
for x in range(EX):
    sx = EX - 1 - x                                    # mirror about the old left edge
    sx = min(sx, 719)
    dy = int(round(top(x) - (45 + 0.215 * sx) - EY))  # shift the mirrored column so its ledge meets the new line
    col = src[:, sx]
    for y in range(H):
        ys = y - EY - dy
        if ys > 280: ys = 560 - ys                      # below the stones the old picture has water: fold back into stone
        if 0 <= ys < 384: rgb[y, x] = col[ys]
# alpha: under the (extended) top edge, same bottom fade as the original
A = Image.new('L', (W * 4, H * 4), 0); d = ImageDraw.Draw(A)
pts = [(x, top(x) - 1) for x in range(0, EX + 640, 10)] + [(EX + 640, top(EX + 640)), (EX + 690, 300), (EX + 700, H), (0, H)]
d.polygon([(x * 4, y * 4) for x, y in pts], fill=255)
a = np.asarray(A.resize((W, H), Image.LANCZOS)).astype(np.float32) / 255
xs = np.arange(W)[None, :]; ys = np.arange(H)[:, None]
a *= np.clip((EX + 660 - xs) / 110, 0, 1)
a *= np.clip((EY + 330 - ys) / 34, 0, 1)
# hide the mirror seam (and any empty pixels) with LaMa
u8 = rgb.clip(0, 255).astype(np.uint8)
seam = np.zeros((H, W), np.uint8); seam[:, EX - 14:EX + 14] = 1
empty = (rgb.sum(2) == 0) & (a > 0); seam[empty] = 1
seam &= (a > 0).astype(np.uint8) | (ys > top(xs) - 6).astype(np.uint8)
fill = lama(u8, cv2.dilate(seam, np.ones((5, 5), np.uint8))).astype(np.float32)
w = cv2.GaussianBlur(seam.astype(np.float32), (0, 0), 4)[..., None]; w = np.maximum(w, seam[..., None])
rgb = rgb * (1 - w) + fill * w
# grade: back-lit morning light. less saturation, darker face, softer pale top strip, wet base
f = rgb / 255
lum = (f @ np.array([.3, .59, .11]))[..., None]
f = lum + (f - lum) * .45                                  # desaturate
f = f * np.array([.78, .80, .84])                          # darker, a touch cooler (in shade)
depth = np.clip((ys - top(xs)) / 10, 0, 1)[..., None]      # the pale top face: keep a thin warm rim, then into shade quickly
f = f * (.86 + .14 * (1 - depth)) * np.where(depth < 1, np.array([1.02, 1.0, .96]), 1)
strip = np.clip(1 - (ys - top(xs)) / 16, 0, 1)[..., None] * (ys >= top(xs) - 2)[..., None]   # the pale top face reads as a painted line
lum2 = f.mean(2, keepdims=True); hot = np.clip((lum2 - .45) / .25, 0, 1) * strip
f = f * (1 - .5 * hot) + np.array([.62, .6, .52]) * .5 * hot
wet = np.clip((ys - (EY + 250)) / 70, 0, 1)[..., None]     # darker and bluer towards the water
f = f * (1 - .38 * wet) + np.array([.10, .16, .18]) * .38 * wet
# a little grain so the enlarged painting does not look smeared
g = cv2.GaussianBlur(np.random.default_rng(3).normal(0, 1, (H, W)).astype(np.float32), (0, 0), .8)[..., None] * .018
f = np.clip(f + g, 0, 1)
out = np.dstack([f * 255, a * 255]).clip(0, 255).astype(np.uint8)
Image.fromarray(out).save('rock2.png'); print('rock2', out.shape)
