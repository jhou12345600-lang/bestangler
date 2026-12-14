"""官方 2026-12-14 talk.rar：對話（現場對話、好友對話）— 頭上的對話泡泡、下方的輸入框與送出鍵、右側的對話按鈕.
Written to img/ui-official4.webp.   python3 -I talk_1214.py OUT_DIR"""
import sys, json
from PIL import Image
OUT = sys.argv[1].rstrip('/') + '/'
R = '/home/claude/raw/Bestfisher/images/talk1214/'
man = json.load(open(OUT + 'assets.json'))
items = {'talk/bubble': 'talk-bubble', 'talk/inbox': 'talk-inbox', 'talk/send': 'button-send', 'talk/button': 'button-talk'}
ims = {k: Image.open(R + f + '.png').convert('RGBA') for k, f in items.items()}
W = 1024; x = y = rh = 0; place = {}
for k, im in ims.items():
    if x + im.width > W: x = 0; y += rh + 2; rh = 0
    place[k] = (x, y); x += im.width + 2; rh = max(rh, im.height)
page = Image.new('RGBA', (W, y + rh))
for k, im in ims.items(): page.paste(im, place[k])
name = 'img/ui-official4.webp'
if name in man['atlas']: ai = man['atlas'].index(name)
else: man['atlas'].append(name); ai = len(man['atlas']) - 1
for k, im in ims.items(): man['ui'][k] = {'a': ai, 'x': place[k][0], 'y': place[k][1], 'w': im.width, 'h': im.height, 's': 1}
page.save(OUT + name, 'WEBP', quality=95, method=6)
json.dump(man, open(OUT + 'assets.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('ok', page.size)
