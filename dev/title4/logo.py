"""V4: 把官方標誌從封面分離成獨立透明圖層（不重畫），並得到沒有標誌的天空。
B = LaMa 補出的無標誌背景；α 由 |I−B| 求得（差異去背），標誌內部補成不透明；F = (I − (1−α)B)/α。"""
import numpy as np, cv2, torch, torch.jit._serialization as S
from PIL import Image
model = S.load('/home/claude/models/big-lama.pt', map_location='cpu'); model.eval()
def lama(img, mk):
    img = img.copy(); img[mk > 0] = 0
    x = torch.from_numpy(img).permute(2, 0, 1)[None].float() / 255; m = torch.from_numpy((mk > 0).astype(np.float32))[None, None]
    with torch.no_grad(): y = model(x, m)
    return (y[0].permute(1, 2, 0).numpy().clip(0, 1) * 255).astype(np.uint8)
I = np.asarray(Image.open('/home/claude/cover/valley1440.png').convert('RGB'))       # 1440x2560
i720 = cv2.resize(I, (720, 1280), interpolation=cv2.INTER_AREA)
# logo extent: everything inside the logo boxes that is not plain sky/cloud
box = np.zeros((1280, 720), bool); box[0:414, 118:582] = True; box[410:486, 214:552] = True
hsv = cv2.cvtColor(i720, cv2.COLOR_RGB2HSV).astype(int)
# sky/cloud: low-saturation bright or warm-grey; logo: saturated colours, very dark ink, white/silver letters with dark outline
sat = hsv[..., 1]; val = hsv[..., 2]
logoish = box & ((sat > 120) | (val < 95))
logoish = cv2.morphologyEx(logoish.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8)) > 0
# fill holes (silver letters, cyan text inside dark outlines)
ff = logoish.astype(np.uint8).copy(); h, w = ff.shape; m2 = np.zeros((h + 2, w + 2), np.uint8); cv2.floodFill(ff, m2, (0, 0), 1)
holes = (ff == 0); solid = logoish | holes
M = cv2.dilate(solid.astype(np.uint8), np.ones((13, 13), np.uint8)) > 0
M &= box | (cv2.dilate(box.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0)
Image.fromarray((M * 255).astype(np.uint8)).save('logo_mask720.png')
# background without the logo: coarse at 360, refine at 720
i360 = cv2.resize(i720, (360, 640), interpolation=cv2.INTER_AREA); m360 = cv2.resize(M.astype(np.uint8), (360, 640), interpolation=cv2.INTER_NEAREST)
c360 = i360.copy(); c360[m360 > 0] = lama(i360, m360)[m360 > 0]
B720 = i720.copy(); B720[M] = cv2.resize(c360, (720, 1280), interpolation=cv2.INTER_CUBIC)[M]
edge = M & ~(cv2.erode(M.astype(np.uint8), np.ones((31, 31), np.uint8)) > 0)
B720[edge] = lama(B720, edge.astype(np.uint8))[edge]
Image.fromarray(B720).save('nologo720.png')
B = cv2.resize(B720, (1440, 2560), interpolation=cv2.INTER_CUBIC).astype(np.float32)
Mf = cv2.resize(M.astype(np.uint8), (1440, 2560), interpolation=cv2.INTER_NEAREST) > 0
If = I.astype(np.float32)
d = np.abs(If - B).max(2)
a = np.clip((d - 10) / 45, 0, 1)
a[~Mf] = 0
core = cv2.resize(solid.astype(np.uint8), (1440, 2560), interpolation=cv2.INTER_NEAREST) > 0
core = cv2.erode(core.astype(np.uint8), np.ones((7, 7), np.uint8)) > 0
a = np.maximum(a, core.astype(np.float32))
a = cv2.GaussianBlur(a, (0, 0), .7)
F = np.where(a[..., None] > .02, (If - (1 - a[..., None]) * B) / np.maximum(a[..., None], .02), If)
F = F.clip(0, 255)
ys, xs = np.nonzero(a > .02); x0, x1, y0, y1 = max(0, xs.min() - 4), xs.max() + 5, max(0, ys.min() - 4), ys.max() + 5
rgba = np.dstack([F, a * 255]).astype(np.uint8)[y0:y1, x0:x1]
Image.fromarray(rgba).save('logo.png'); print('logo box (1440 px)', x0, y0, x1 - x0, y1 - y0)
# background without logo at 1440: keep original outside the logo mask
Mf2 = cv2.GaussianBlur(cv2.dilate(Mf.astype(np.uint8), np.ones((9, 9), np.uint8)).astype(np.float32), (0, 0), 3)[..., None]
noise = np.random.default_rng(1).normal(0, 2.5, B.shape).astype(np.float32)
out = If * (1 - Mf2) + (B + noise) * Mf2
Image.fromarray(out.clip(0, 255).astype(np.uint8)).save('nologo1440.png')
