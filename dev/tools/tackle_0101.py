"""我的裝備（官方 2027-01-01 tackle.rar）：底板換成新的較高版本（708 x 802），標題木牌與「我的裝備」字拆成獨立的圖。
其餘按鈕、格子、血條與 2026-12-27 版相同（tackle_1227.py）。
python3 -I tackle_0101.py TACKLE_DIR GAME_DIR   （TACKLE_DIR：解開 tackle.rar 後的 tackle 資料夾）"""
import sys, json, os
from PIL import Image
T, G = sys.argv[1].rstrip('/') + '/', sys.argv[2].rstrip('/') + '/'
man = json.load(open(G + 'assets.json'))
for src, key in (('bg.png', 'tk-bg'), ('title-bar.png', 'tk-title-bar'), ('title-tw.png', 'tk-title-tw')):
    im = Image.open(T + src).convert('RGBA'); f = f'img/{key}.webp'
    im.save(G + f, 'WEBP', quality=92, alpha_quality=100, method=6)
    man['img'][key] = {'f': f, 'w': im.width, 'h': im.height, 's': 1}; print(key, im.size, os.path.getsize(G + f) // 1024, 'KB')
json.dump(man, open(G + 'assets.json', 'w'), ensure_ascii=False, separators=(',', ':'))
