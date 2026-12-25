from PIL import Image, ImageDraw, ImageFont
import json, os
FONT = ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc', 20)
B = '/tmp/vid'   # the user's old recording, 960x540 frames f%03d (crop 300,120 420x420) -> re-extract full
os.makedirs('/tmp/vidfull', exist_ok=True)
if not os.listdir('/tmp/vidfull'):
    os.system('ffmpeg -v error -i /mnt/user-data/uploads/3056fe03-kaori_newplayer.mp4 -q:v 2 /tmp/vidfull/f%03d.jpg')
A = '/tmp/rec_kaori_H'
def old(n, box): return Image.open(f'/tmp/vidfull/f{n + 1:03d}.jpg').crop(box)
def new(n, box): im = Image.open(f'{A}/{n:04d}.jpg').resize((960, 540)); return im.crop(box)
rows = [
 ('轉身：改前（2.83→2.92 秒直接鏡像）', [old(n, (330, 160, 560, 470)) for n in (33, 34, 35, 36, 56, 57, 58)]),
 ('轉身：改後（換向半轉、停步轉回背面持竿）', [new(n, (330, 160, 560, 470)) for n in (34, 35, 36, 37, 57, 58, 59)]),
 ('揚竿：改前（10.00–10.08 秒兩道手臂與竿）', [old(n, (330, 140, 560, 450)) for n in (117, 118, 119, 120, 121, 122, 123)]),
 ('揚竿：改後（同一時刻只有一個人物）', [new(n, (330, 140, 560, 450)) for n in (119, 120, 121, 122, 123, 124, 125)]),
 ('撈網：改前（網突然伸出、魚瞬間轉向）', [old(n, (200, 160, 560, 470)) for n in (172, 173, 174, 175, 176, 178, 180)]),
 ('撈網：改後（握網、入水、引魚、提起、卸力）', [new(n, (200, 160, 560, 470)) for n in (177, 179, 181, 183, 185, 189, 195)]),
]
W = 230; o = Image.new('RGB', (W * 7 + 10, sum(36 + 310 for _ in rows)), (24, 28, 34)); d = ImageDraw.Draw(o); y = 0
for lab, ims in rows:
    d.text((8, y + 6), lab, font=FONT, fill='white'); y += 36
    for i, im in enumerate(ims): im = im.resize((W - 4, int((W - 4) * im.height / im.width))); o.paste(im, (i * W + 4, y))
    y += 310
o.save('/home/claude/work/dplan/deliver/逐格證據_轉身_揚竿_撈網.jpg', quality=86); print('ok')
