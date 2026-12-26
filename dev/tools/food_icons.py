"""食物圖示（暫代，等官方美術）：數值表「裝備-食物」16 項，用 Noto Color Emoji（Apache 2.0）畫成 240 x 240 的 2 倍圖，加柔和陰影。
python3 -I food_icons.py OUT_DIR   → OUT_DIR/food-<n>.png（n 依數值表順序 1..16）"""
import sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
OUT = sys.argv[1].rstrip('/') + '/'
EMO = ImageFont.truetype('/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf', 109)
FOODS = ['🍬', '🍪', '🍞', '🥖', '🥮', '🍜', '🍰', '🍗', '🍕', '🥟', '🍱', '🍲', '🥩', '💊', '🧪', '⚗']   # 與 NAMES 同順序
NAMES = ['糖果', '餅乾', '土司', '法國麵包', '胡椒餅', '泡麵', '蛋糕', '雞排', '披薩', '餛飩麵', '豬排飯', '牛肉麵', '牛排', '健體膠囊', '強體丸', '爆體藥']
for i, ch in enumerate(FOODS, 1):
    im = Image.new('RGBA', (160, 160), (0, 0, 0, 0)); ImageDraw.Draw(im).text((80, 80), ch, font=EMO, embedded_color=True, anchor='mm')
    e = im.crop(im.getbbox()); k = 196 / max(e.size); e = e.resize((round(e.width * k), round(e.height * k)), Image.LANCZOS)
    c = Image.new('RGBA', (240, 240), (0, 0, 0, 0)); x, y = (240 - e.width) // 2, (240 - e.height) // 2
    sh = Image.new('RGBA', e.size, (20, 10, 0, 0)); sh.putalpha(e.getchannel('A').point(lambda v: v * .45))
    c.alpha_composite(sh.filter(ImageFilter.GaussianBlur(5)), (x + 5, y + 8)); c.alpha_composite(e, (x, y))
    c.save(f'{OUT}food-{i}.png')
print(len(FOODS), 'icons')
