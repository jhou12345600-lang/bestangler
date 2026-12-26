"""標誌圖層清理：只留跟標誌主體相連的部分，去掉去背時沾到的雲塊（標誌本身不動）。"""
import numpy as np, cv2
from PIL import Image
L = np.asarray(Image.open('logo.png')).astype(np.float32); a = L[..., 3] / 255; rgb = L[..., :3]
hsv = cv2.cvtColor(rgb.astype(np.uint8), cv2.COLOR_RGB2HSV).astype(int)
strong = (a > .9) & ((hsv[..., 1] > 110) | (hsv[..., 2] < 110))            # ink, colour fills, dark outlines
hull = cv2.dilate(cv2.morphologyEx(strong.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8)), np.ones((15, 15), np.uint8))
ff = hull.copy(); m = np.zeros((ff.shape[0] + 2, ff.shape[1] + 2), np.uint8); cv2.floodFill(ff, m, (0, 0), 1); hull = hull | (ff == 0)
n, lab, st, _ = cv2.connectedComponentsWithStats(hull.astype(np.uint8)); big = 1 + np.argmax(st[1:, cv2.CC_STAT_AREA]); keep = lab == big
keep = cv2.GaussianBlur(keep.astype(np.float32), (0, 0), 2.0)
core = cv2.morphologyEx(strong.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((31, 31), np.uint8))
ff2 = core.copy(); m2 = np.zeros((ff2.shape[0] + 2, ff2.shape[1] + 2), np.uint8); cv2.floodFill(ff2, m2, (0, 0), 1); core = (core | (ff2 == 0)) > 0
core = cv2.dilate(core.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
cloud = (hsv[..., 1] < 60) & (hsv[..., 2] > 170) & ~core          # cream/white cloud bits outside the logo's own shapes
a2 = a * keep * np.where(cloud, .0, 1.0)
a2 = cv2.GaussianBlur(a2, (0, 0), .6)
out = np.dstack([rgb, a2 * 255]).clip(0, 255).astype(np.uint8)
ys, xs = np.nonzero(a2 > .02); out = out[max(0, ys.min() - 2):ys.max() + 3, max(0, xs.min() - 2):xs.max() + 3]
Image.fromarray(out).save('logo_clean.png'); print(out.shape)
