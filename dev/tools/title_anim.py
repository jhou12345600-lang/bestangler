"""登入首頁動態（官方 girl1.fbx 走路、大海鰱.fbx 游泳）→ 精靈表＋乾淨封面底圖，寫進 assets.json。
python3 -I title_anim.py GIRL_DIR FISH_DIR CLEAN_PLATE_1440.png OUT_DIR
GIRL_DIR: R_###.png / L_###.png（dev/title/girl_title.py 算圖，透明底）
FISH_DIR: R_###.png / L_###.png（dev/title/fish_title.py 算圖，13 格游泳循環）
官方 FBX 與貼圖不進公開 repo，只放算好的圖。"""
import sys, os, json, glob
from PIL import Image
import numpy as np
GD, FD, PLATE, OUT = sys.argv[1:5]
OUT = OUT.rstrip('/') + '/'
man = json.load(open(OUT + 'assets.json'))

def sheet(paths, cols, name, q):
    ims = [Image.open(p).convert('RGBA') for p in paths]
    al = np.stack([np.array(i)[:, :, 3] for i in ims]).max(0)
    ys, xs = np.nonzero(al > 4)
    x0, x1, y0, y1 = max(xs.min() - 2, 0), min(xs.max() + 3, al.shape[1]), max(ys.min() - 2, 0), min(ys.max() + 3, al.shape[0])
    x0, x1, y0, y1 = int(x0), int(x1), int(y0), int(y1); fw, fh = x1 - x0, y1 - y0; rows = (len(ims) + cols - 1) // cols
    sh = Image.new('RGBA', (fw * cols, fh * rows), (0, 0, 0, 0))
    for k, im in enumerate(ims): sh.paste(im.crop((x0, y0, x1, y1)), ((k % cols) * fw, (k // cols) * fh))
    f = f'img/{name}.webp'; sh.save(OUT + f, 'WEBP', quality=q, alpha_quality=100, method=6)
    man['img'][name] = {'f': f, 'w': float(sh.width), 'h': float(sh.height), 's': 1}
    print(name, sh.size, os.path.getsize(OUT + f) // 1024, 'KB')
    return {'fw': fw, 'fh': fh, 'cols': cols, 'n': len(ims), 'ox': int(x0), 'oy': int(y0), 'W': ims[0].width, 'H': ims[0].height}

T = {}
for d in 'RL':
    T['girl' + d] = sheet(sorted(glob.glob(f'{GD}/{d}_*.png')), 6, 'title-girl-' + d, 90)
    T['fish' + d] = sheet(sorted(glob.glob(f'{FD}/{d}_*.png'))[:12], 4, 'title-fish-' + d, 90)   # 第 13 格＝第 1 格：不重複，循環才不會頓一下
# 原圖座標：女孩 560 高的格子裡腳底約 y=545、身體中線 x=140；魚 560 寬的格子身體中心
T['girl'] = {'fps': 12, 'footY': 545, 'midX': 140, 'k': .64, 'speed': 97}      # k：原圖→畫面（約 320 px 高，跟 3D 版一樣）；speed：每秒步幅（px，畫面）
T['fish'] = {'fps': 24, 'k': .47}
pl = Image.open(PLATE).convert('RGB'); assert pl.size == (1440, 2560)
pl.save(OUT + 'img/title-bg.webp', 'WEBP', quality=86, method=6)
man['img']['title-bg'] = {'f': 'img/title-bg.webp', 'w': 720.0, 'h': 1280.0, 's': 2}
print('title-bg', os.path.getsize(OUT + 'img/title-bg.webp') // 1024, 'KB')
# 即時 3D 版（dev/title3d/build_girl.py、build_fish.py 產生）：模型與眨眼貼圖
G3 = os.environ.get('GLB_DIR')
if G3:
    import shutil
    os.makedirs(OUT + 'img/title', exist_ok=True)
    for a, b in (('girl1.glb', 'img/title/girl1.glb'), ('tarpon.glb', 'img/title/tarpon.glb')): shutil.copy(G3 + '/' + a, OUT + b)
    Image.open(G3 + '/tex/girl1_eye_blink.png').convert('RGB').save(OUT + 'img/title/girl1_eye_blink.webp', 'WEBP', quality=90)
    st = Image.open(G3 + '/still.png').convert('RGBA'); al = np.array(st)[:, :, 3]; ys, xs = np.nonzero(al > 4)
    box = (int(xs.min()) - 4, int(ys.min()) - 4, int(xs.max()) + 5, int(ys.max()) + 5); st = st.crop(box)
    st.save(OUT + 'img/title-girl-still.webp', 'WEBP', quality=90, alpha_quality=100, method=6)
    man['img']['title-girl-still'] = {'f': 'img/title-girl-still.webp', 'w': float(st.width), 'h': float(st.height), 's': 1}
    T['still'] = {'footY': int(ys.max()) - box[1], 'midX': int((xs.min() + xs.max()) / 2) - box[0], 'k': round(320 / (int(ys.max()) - int(ys.min())), 4)}   # 減少動態時的靜止女孩（idle 第 0 格）
    T['glb'] = {'girl': 'img/title/girl1.glb', 'fish': 'img/title/tarpon.glb', 'blink': 'img/title/girl1_eye_blink.webp'}
    for f in T['glb'].values(): print(f, os.path.getsize(OUT + f) // 1024, 'KB')
man['meta']['title'] = T
json.dump(man, open(OUT + 'assets.json', 'w'), ensure_ascii=False, separators=(',', ':'))
