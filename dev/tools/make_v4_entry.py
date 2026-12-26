"""把 V4 首頁套到根目錄 index.html（原地修改）：開啟 V4（網址加 ?v4=0 可暫時回到原版首頁，方便對照或救急），
並在 #wrap 一開頭放一張純 HTML 的靜態海報（遊戲腳本與圖片載入前就看得到；位置用跟遊戲同樣的規則算，接手時不會跳）。
舊的 /2/ 預覽資料夾會被移除。在 make_site.py、version_assets.py、stamp_build.py 之後執行。python3 -I make_v4_entry.py OUT_DIR"""
import sys, os, json, shutil
OUT = sys.argv[1].rstrip('/') + '/'
h = open(OUT + 'index.html', encoding='utf8').read()
tag = '<meta charset="utf-8">'
assert tag in h and 'id="v4pre"' not in h, 'index.html must be fresh from make_site.py'
h = h.replace(tag, tag + '\n<script>if (!/[?&]v4=0\\b/.test(location.search)) { window.TITLE_V4 = 1; document.documentElement.classList.add("v4boot"); }</script>', 1)
man = json.load(open(OUT + 'assets.json')); ver = man.get('ver', {})
u = lambda k: man['img'][k]['f'] + ('?v=' + ver[man['img'][k]['f']] if man['img'][k]['f'] in ver else '')
# same placement as the game: V4.lay().poster and resize()'s stage alignment (tall phones: top; very wide: left)
place = ('(function(){var p=document.getElementById("v4pre");if(!p||!document.documentElement.classList.contains("v4boot"))return;var im=p.querySelector("img");'
         'function f(){var w=document.getElementById("wrap").getBoundingClientRect(),LH=1280,raw=LH*w.width/Math.max(1,w.height),LW=Math.round(Math.min(Math.max(raw,720),LH*16/9)),'
         'fits=raw>=719.5&&raw<=LH*16/9+.5,sc=Math.min(w.width/LW,w.height/LH),cw=fits?w.width:Math.floor(LW*sc),ch=fits?w.height:Math.floor(LH*sc),'
         'sl=w.left+(!fits&&cw<w.width-1?0:(w.width-cw)/2),st=w.top+(!fits&&ch<w.height-1?0:(w.height-ch)/2),S=ch/LH,r,s=LW/720;'
         'r=LW<1100?[0,610-760*s,720*s,1850*s]:[-160,-120,3270,1480];'
         'im.style.left=sl+r[0]*S+"px";im.style.top=st+r[1]*S+"px";im.style.width=r[2]*S+"px";im.style.height=r[3]*S+"px";}'
         'f();addEventListener("resize",f);})();')
pre = (f'<picture id="v4pre" aria-hidden="true"><source media="(min-aspect-ratio: 86/100)" srcset="{u("title4-poster-d")}">'
       f'<source media="(max-height: 699px)" srcset="{u("title4-poster-ms")}"><img src="{u("title4-poster-m")}" alt="" fetchpriority="high"></picture>'
       f'<script>{place}</script>')
assert '<div id="wrap">' in h
h = h.replace('<div id="wrap">', '<div id="wrap">\n  ' + pre, 1)
open(OUT + 'index.html', 'w', encoding='utf8').write(h)
if os.path.isdir(OUT + '2'): shutil.rmtree(OUT + '2'); print('removed 2/')
print('V4 applied to index.html')
