"""V4 前景石台：封面原畫的石塊（只剪出石頭本身，不重畫）。女孩原本坐在上面，腳的位置用去除後的版本補。"""
import numpy as np, cv2
from PIL import Image, ImageDraw
O = np.asarray(Image.open('/home/claude/cover/cover_orig.png').convert('RGB')).astype(np.float32)
N = np.asarray(Image.open('nologo1440.png').convert('RGB')).astype(np.float32)
X0, Y0, W, H = 0, 1640, 720, 384
o = O[Y0:Y0 + H, X0:X0 + W].copy(); n = N[Y0:Y0 + H, X0:X0 + W]
# her feet / sandals and the old fish tail: take the cleaned plate there
feet = np.zeros((H, W), np.float32)
cv2.ellipse(feet, (190, 40), (85, 62), 0, 0, 360, 1, -1); cv2.ellipse(feet, (655, 95), (95, 120), 0, 0, 360, 1, -1); cv2.rectangle(feet, (520, 300), (720, 380), 1, -1)
feet = cv2.GaussianBlur(feet, (0, 0), 6)[..., None]
img = o * (1 - feet) + n * feet
# the pale top face of the stones was partly lost under the feet: rebuild that strip from its clean neighbours along the edge
def top(x): return 45 + 0.215 * x            # the ledge's top edge (a straight, slightly sloping line)
for x in range(108, 262):
    src = x + 160
    for dy in range(0, 16):
        y = int(top(x)) + dy; ys = int(top(src)) + dy
        if 0 <= y < H and 0 <= ys < H: img[y, x] = img[ys, src] * .85 + img[y, x] * .15
# alpha: under the top edge, fade at the right end (where the water splashed) and at the bottom (water line)
A = Image.new('L', (W * 4, H * 4), 0); d = ImageDraw.Draw(A)
pts = [(0, top(0) - 1)] + [(x, top(x) - 1) for x in range(0, 640, 20)] + [(640, top(640)), (690, 230), (700, 384), (0, 384)]
d.polygon([(x * 4, y * 4) for x, y in pts], fill=255)
a = np.asarray(A.resize((W, H), Image.LANCZOS)).astype(np.float32) / 255
xs = np.arange(W)[None, :]; ys = np.arange(H)[:, None]
a *= np.clip((660 - xs) / 110, 0, 1)                # right end dissolves into the water
a *= np.clip((330 - ys) / 34, 0, 1)                 # bottom: water line
# the old rapids threw droplets on the stones: fill them with stone (LaMa)
import torch, torch.jit._serialization as S
model = S.load('/home/claude/models/big-lama.pt', map_location='cpu'); model.eval()
u8 = img.clip(0, 255).astype(np.uint8); hsv = cv2.cvtColor(u8, cv2.COLOR_RGB2HSV)
drop = (hsv[..., 2] > 195) & (hsv[..., 1] < 70) & (ys > top(xs) + 14) & (a > .05)
drop = cv2.dilate(drop.astype(np.uint8), np.ones((9, 9), np.uint8))
x = torch.from_numpy(np.where(drop[..., None] > 0, 0, u8)).permute(2, 0, 1)[None].float() / 255
with torch.no_grad(): y = model(x, torch.from_numpy(drop.astype(np.float32))[None, None])
fill = (y[0].permute(1, 2, 0).numpy().clip(0, 1) * 255)[:H, :W]
img = np.where(drop[..., None] > 0, fill, img); print('droplet px', int(drop.sum()))
out = np.dstack([img.clip(0, 255), a * 255]).astype(np.uint8)
Image.fromarray(out).save('rock.png'); print('rock', out.shape, 'top edge y(x)= 45+0.215x in rock px (1440 scale)')
