import json
from PIL import Image, ImageDraw, ImageFont
OLD, NEW = '/home/claude/bestangler', '/tmp/stage'
A0, A1 = json.load(open(OLD + '/assets.json')), json.load(open(NEW + '/assets.json'))
try: FONT = ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc', 22)
except Exception: FONT = ImageFont.load_default()
BG = (58, 92, 108)
def ang(repo, a, key, n, H=520):
    m = a['meta']['ang'][key]; s = m['s']; atl = Image.open(f"{repo}/{a['img'][key]['f']}").convert('RGBA')
    nums = sorted(map(int, m['fr'])); fn = max([k for k in nums if k <= n] or [nums[0]]); f = m['fr'][str(fn)]
    t = atl.crop((int(f[0]), int(f[1]), int(f[0] + f[2]), int(f[1] + f[3]))).resize((max(1, round(f[2] / s)), max(1, round(f[3] / s))))
    c = Image.new('RGBA', (300, H), BG + (255,)); c.alpha_composite(t, (150 + round(f[4]), H - 20 + round(f[5]))) if 150 + round(f[4]) >= 0 and H - 20 + round(f[5]) >= 0 else c.paste(t, (150 + round(f[4]), H - 20 + round(f[5])), t)
    return c
def catch_old(cid, H=520):
    im = Image.open(f"{OLD}/{A0['img'][cid + '-catch']['f']}").convert('RGBA'); im.thumbnail((300, H - 10))
    c = Image.new('RGBA', (300, H), BG + (255,)); c.alpha_composite(im, ((300 - im.width) // 2, H - im.height - 5)); return c
def catch_new(cid, i=24, H=520):
    m = A1['meta']['chars'][cid]['catchAnim']; t = Image.open(f"{NEW}/{A1['img'][cid + '-catchA']['f']}").convert('RGBA')
    cw, ch = t.width // m['cols'], t.height // m['rows']; im = t.crop(((i % m['cols']) * cw, (i // m['cols']) * ch, (i % m['cols'] + 1) * cw, (i // m['cols'] + 1) * ch)); im.thumbnail((300, H - 10))
    c = Image.new('RGBA', (300, H), BG + (255,)); c.alpha_composite(im, ((300 - im.width) // 2, H - im.height - 5)); return c
NAMES = {'giloria': '格羅麗亞', 'ruolan': '張若蘭', 'kaori': '藤原香織', 'heroine': '原始女主角'}
cols = [('結算 改前', lambda c: catch_old(c)), ('結算 改後', lambda c: catch_new(c)),
        ('池邊站立 改前', lambda c: ang(OLD, A0, f'ang-{c}-H', 1)), ('改後', lambda c: ang(NEW, A1, f'ang-{c}-H', 1)),
        ('搏魚 改前', lambda c: ang(OLD, A0, f'ang-{c}-H', 60)), ('改後', lambda c: ang(NEW, A1, f'ang-{c}-H', 60)),
        ('撈網 改前', lambda c: ang(OLD, A0, f'ang-{c}-H', 74)), ('改後', lambda c: ang(NEW, A1, f'ang-{c}-H', 74)),
        ('起魚後 改前', lambda c: ang(OLD, A0, f'ang-{c}-H', 77)), ('改後 卸力', lambda c: ang(NEW, A1, f'ang-{c}-H', 83))]
o = Image.new('RGB', (160 + 300 * len(cols), 40 + 520 * 4), (30, 34, 40)); d = ImageDraw.Draw(o)
for j, (lab, _) in enumerate(cols): d.text((160 + j * 300 + 8, 8), lab, font=FONT, fill='white')
for i, c in enumerate(NAMES):
    d.text((10, 40 + i * 520 + 240), NAMES[c], font=FONT, fill='white')
    for j, (_, fn) in enumerate(cols): o.paste(fn(c).convert('RGB'), (160 + j * 300, 40 + i * 520))
o.save('/home/claude/work/dplan/deliver/四人改前改後對照.jpg', quality=86)
# the four side by side (result pose, game size and a close-up)
side = Image.new('RGB', (4 * 300, 40 + 520), BG); d = ImageDraw.Draw(side)
for i, c in enumerate(NAMES): side.paste(catch_new(c, 24).convert('RGB'), (i * 300, 40)); d.text((i * 300 + 10, 8), NAMES[c], font=FONT, fill='white')
side.save('/home/claude/work/dplan/deliver/四人並排.jpg', quality=88)
faces = Image.new('RGB', (4 * 320, 360), BG); d = ImageDraw.Draw(faces)
for i, c in enumerate(NAMES):
    for k, fr in enumerate([2, 15 if c != 'giloria' else 16, 26]):
        im = Image.open(f'/home/claude/char3d/out7/{c}/catch/{fr:04d}.png').convert('RGBA'); bb = im.getchannel('A').getbbox()
        cx = (bb[0] + bb[2]) // 2; fc = im.crop((cx - 85, bb[1] + 55, cx + 85, bb[1] + 225)).resize((106, 106))
        faces.paste(Image.alpha_composite(Image.new('RGBA', fc.size, BG + (255,)), fc).convert('RGB'), (i * 320 + 2 + k * 106, 40))
    big = Image.open(f'/home/claude/char3d/out7/{c}/catch/0022.png').convert('RGBA'); bb = big.getchannel('A').getbbox(); cx = (bb[0] + bb[2]) // 2
    fc = big.crop((cx - 85, bb[1] + 55, cx + 85, bb[1] + 225)).resize((210, 210)); faces.paste(Image.alpha_composite(Image.new('RGBA', fc.size, BG + (255,)), fc).convert('RGB'), (i * 320 + 50, 148))
    d.text((i * 320 + 8, 6), NAMES[c] + '  放鬆／表情／眨眼', font=FONT, fill='white')
faces.save('/home/claude/work/dplan/deliver/四人臉部近照.jpg', quality=90)
print('ok')
