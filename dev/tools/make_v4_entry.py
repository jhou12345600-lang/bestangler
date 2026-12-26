"""產生 /2/index.html：跟根目錄同一份遊戲，<base href="../"> 讓素材、設定、存檔路徑都跟根目錄共用，並開啟 V4 首頁。
在 make_site.py、version_assets.py、stamp_build.py 之後執行（同一個 BUILD 版本號）。python3 -I make_v4_entry.py OUT_DIR"""
import sys, os
OUT = sys.argv[1].rstrip('/') + '/'
h = open(OUT + 'index.html', encoding='utf8').read()
tag = '<meta charset="utf-8">'
assert tag in h and '<base ' not in h
h = h.replace(tag, tag + '\n<base href="../">\n<script>window.TITLE_V4 = 1; document.documentElement.classList.add("v4boot");</script>', 1)
# the static poster shows as plain HTML while the game script and its pictures load (same picture the title starts with)
import json
man = json.load(open(OUT + 'assets.json')); ver = man.get('ver', {})
u = lambda k: man['img'][k]['f'] + ('?v=' + ver[man['img'][k]['f']] if man['img'][k]['f'] in ver else '')
pre = (f'<picture id="v4pre" aria-hidden="true"><source media="(min-aspect-ratio: 86/100)" srcset="{u("title4-poster-d")}">'
       f'<img src="{u("title4-poster-m")}" alt="" fetchpriority="high"></picture>')
assert '<div id="wrap">' in h
h = h.replace('<div id="wrap">', '<div id="wrap">\n  ' + pre, 1)
os.makedirs(OUT + '2', exist_ok=True)
open(OUT + '2/index.html', 'w', encoding='utf8').write(h)
print('wrote 2/index.html')
