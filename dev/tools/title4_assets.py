"""登入首頁 V4 素材打包 → img/title4-*.webp、img/title/*.glb，寫進 assets.json（img 與 meta.title4）。
python3 -I title4_assets.py ART_DIR GLB_DIR OUT_DIR
ART_DIR：dev/title4/*.py 的輸出（bg_mobile.png、bg_desktop.png、rock.png、logo_clean.png、poster_m.png、poster_d.png；海報沒有時先用遠景代替）
GLB_DIR：dev/title3d/build_girl.py、build_fish.py 的輸出（girl1.glb、tarpon.glb）。官方 FBX／原始貼圖不進 repo。"""
import sys, os, json, shutil
from PIL import Image
ART, GLB, OUT = [a.rstrip('/') + '/' for a in sys.argv[1:4]]
man = json.load(open(OUT + 'assets.json'))
def put(src, key, w, h, q=86, alpha=False):
    im = Image.open(ART + src); im = im.convert('RGBA' if alpha else 'RGB')
    f = f'img/{key}.webp'; im.save(OUT + f, 'WEBP', quality=q, method=6, **({'alpha_quality': 100} if alpha else {}))
    man['img'][key] = {'f': f, 'w': float(w), 'h': float(h), 's': im.width / w}
    print(key, im.size, os.path.getsize(OUT + f) // 1024, 'KB')
put('bg_mobile.png', 'title4-bg-m', 720, 1280)
put('bg_desktop.png', 'title4-bg-d', 2275, 1280)
put('poster_m.png' if os.path.exists(ART + 'poster_m.png') else 'bg_mobile.png', 'title4-poster-m', 720, 1280, 84)
put('poster_d.png' if os.path.exists(ART + 'poster_d.png') else 'bg_desktop.png', 'title4-poster-d', 2275, 1280, 84)
r = Image.open(ART + 'rock.png'); put('rock.png', 'title4-rock', r.width, r.height, 88, True)
l = Image.open(ART + 'logo_clean.png'); put('logo_clean.png', 'title4-logo', l.width / 2, l.height / 2, 90, True)
os.makedirs(OUT + 'img/title', exist_ok=True)
for a in ('girl1.glb', 'tarpon.glb'): shutil.copy(GLB + a, OUT + 'img/title/' + a); print(a, os.path.getsize(OUT + 'img/title/' + a) // 1024, 'KB')
man['meta']['title4'] = {'girl': 'img/title/girl1.glb', 'fish': 'img/title/tarpon.glb'}
json.dump(man, open(OUT + 'assets.json', 'w'), ensure_ascii=False, separators=(',', ':'))
