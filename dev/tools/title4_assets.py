"""登入首頁 V4 素材打包 → img/title4-*.webp、img/title/*.glb，寫進 assets.json（img 與 meta.title4）。
python3 -I title4_assets.py ART_DIR GLB_DIR OUT_DIR
ART_DIR：dev/title4/*.py 的輸出（bg_mobile.png、bg_desktop.png、rock2.png、logo_clean.png、poster_m.png、poster_ms.png、poster_d.png；海報沒有時先用遠景代替）
GLB_DIR：dev/title3d/build_girl.py、build_fish.py 的輸出（girl1.glb、tarpon.glb）。官方 FBX／原始貼圖不進 repo。
w、h 是素材在舞台邏輯座標裡的大小（遊戲用 lay() 決定放哪裡）：
  bg-m 720 x 790（邏輯 y -150..640）、bg-d 3270 x 920（x -160..3110，y -120..800）
  poster-m／ms 720 x 1850（y -150..1700）、poster-d 3270 x 1480（x -160..3110，y -120..1360）"""
import sys, os, json, shutil
from PIL import Image
ART, GLB, OUT = [a.rstrip('/') + '/' for a in sys.argv[1:4]]
man = json.load(open(OUT + 'assets.json'))
def put(src, key, w, h, q=86, alpha=False):
    im = Image.open(ART + src); im = im.convert('RGBA' if alpha else 'RGB')
    f = f'img/{key}.webp'; im.save(OUT + f, 'WEBP', quality=q, method=6, **({'alpha_quality': 100} if alpha else {}))
    man['img'][key] = {'f': f, 'w': float(w), 'h': float(h), 's': im.width / w}
    print(key, im.size, os.path.getsize(OUT + f) // 1024, 'KB')
put('bg_mobile.png', 'title4-bg-m', 720, 790)
put('bg_desktop.png', 'title4-bg-d', 3270, 920)
put('poster_m.png', 'title4-poster-m', 720, 1850, 80)
put('poster_ms.png', 'title4-poster-ms', 720, 1850, 80)
put('poster_d.png', 'title4-poster-d', 3270, 1480, 80)
r = Image.open(ART + 'rock2.png'); put('rock2.png', 'title4-rock', r.width, r.height, 88, True)
l = Image.open(ART + 'logo_clean.png'); put('logo_clean.png', 'title4-logo', l.width / 2, l.height / 2, 90, True)
os.makedirs(OUT + 'img/title', exist_ok=True)
for a in ('girl1.glb', 'tarpon.glb'): shutil.copy(GLB + a, OUT + 'img/title/' + a); print(a, os.path.getsize(OUT + 'img/title/' + a) // 1024, 'KB')
man['meta']['title4'] = {'girl': 'img/title/girl1.glb', 'fish': 'img/title/tarpon.glb'}
json.dump(man, open(OUT + 'assets.json', 'w'), ensure_ascii=False, separators=(',', ':'))
