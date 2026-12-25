"""2026-12-25 girl1.rar：所有女生角色（女主角、格羅麗亞、張若蘭、藤原香織）共用原版女釣手 3D 模型（char3d/retarget.html 換到 Bip01 骨架），打包成 girl3d。\n（以下為原 chars7_assets.py 說明）官方 2026-12-19 select.rar：五位新角色（強森、格羅麗亞、安東尼、張若蘭、藤原香織）。
每位都是 char3d 的 3D 模型照官方全身參考圖（12-19 13:40）的穿著（帽子、髮型、衣服、背心、皮帶、手套、槍套、長靴）用同一組關鍵影格算出來的（char3d/char7.py、run7.sh），
所以七位角色（加舊的男主角／女主角）的動作完全同步。這支把 char3d/out7/<id>/ 打包進遊戲：
  img/ang-<id>-H|C|L|CR|LR.webp（釣竿動作，格位資料 meta.ang）、img/<id>-idle|fight|catch|walk.webp、meta.chars[<id>]（錨點、手的位置、走路、漁獲姿勢）
比例：所有角色共用同一台相機，所以每公分的像素一樣；以男主角待機圖的換算（高 505）為準，女生自然比較矮。
也會清掉早上那版的重新上色素材（skins）。   python3 -I chars7_assets.py OUT_DIR"""
import sys, os, json, glob
import numpy as np
from PIL import Image
sys.path.insert(0, '/home/claude/tools')
OUT = sys.argv[1].rstrip('/') + '/'
import angler_anim as AA
AA.OUT = OUT
SRC = '/home/claude/char3d/out7/'
BOY = '/home/claude/char3d/out/'
IDS = ['girl3d']
man = json.load(open(OUT + 'assets.json'))

# ---- the three new girls' own sets are replaced by the shared girl1 model set (girl3d)
for cid in ('giloria', 'ruolan', 'kaori'):
    for k in list(man['img']):
        if k.startswith('ang-' + cid + '-') or k.startswith(cid + '-'):
            f = OUT + man['img'][k]['f']
            if os.path.exists(f): os.remove(f)
            del man['img'][k]
    for k in list(man['meta'].get('ang', {})):
        if k.startswith('ang-' + cid + '-'): del man['meta']['ang'][k]
    man['meta'].get('chars', {}).pop(cid, None)
# texture px per logical px, from the old male's idle (same camera for everyone)
SB = man['img']['boy-idle']['s']          # = rendered idle height / 505
SBW = SB * 1000 / 1400                      # the walk strip is rendered at 1000 px (idle at 1400)
SC = man['img']['boy-catch']['s']           # the 漁獲 pose camera


def single(key, im, s, q=88):
    f = 'img/' + key + '.webp'
    im.save(OUT + f, 'WEBP', quality=q, method=5)
    man['img'][key] = {'f': f, 'w': round(im.width / s, 2), 'h': round(im.height / s, 2), 's': s}


def feet_cx(path, scale):
    a = np.array(Image.open(path).getchannel('A')) > 40
    ys = np.where(a.any(1))[0]; feet = ys.max() + 1
    cols = np.where(a[feet - int(90 * scale):feet - int(20 * scale)].any(0))[0]
    return feet, (cols.min() + cols.max()) / 2


def pack(frames, maxw=2048, pad=2):
    order = sorted(range(len(frames)), key=lambda i: -frames[i][1].height)
    x = y = sh = 0; rects = [None] * len(frames)
    for i in order:
        w, h = frames[i][1].size
        if x + w > maxw: x, y, sh = 0, y + sh + pad, 0
        rects[i] = (x, y, w, h); x += w + pad; sh = max(sh, h)
    sheet = Image.new('RGBA', (maxw, y + sh))
    for i, (k, im) in enumerate(frames): sheet.paste(im, rects[i][:2])
    bb = sheet.getbbox(); return sheet.crop((0, 0, bb[2], bb[3])), rects


# heights relative to each other as in the official full-body art (13:40): the girls a little shorter than 強森, 安東尼 about his height
HS = {'johnson': 1.0, 'giloria': .975, 'anthony': .985, 'ruolan': .97, 'kaori': .95, 'girl3d': .97}
SB0, SBW0, SC0 = SB, SBW, SC
for cid in IDS:
    d = SRC + cid + '/'
    hk = 1 / HS.get(cid, 1.0); SB, SBW, SC = SB0 * hk, SBW0 * hk, SC0 * hk
    if not os.path.exists(d + 'boy.json'): print('skip', cid); continue
    # ---- fishing animation (rod families) and the reel-cranking loops
    for fam in ['H', 'C', 'L']:
        m = json.load(open(d + f'anim/{fam}/meta.json'))
        files = {int(k): d + f'anim/{fam}/{int(k):04d}.png' for k in m['frames']}
        feet, cx = feet_cx(files[1], m['scale'])
        AA.build(cid, fam, files, m['scale'] * hk, feet, cx, man['meta']['ang'], man['img'], m['frames'])
    for fam in ['C', 'L']:
        rd = d + f'anim/{fam}R/'; m = json.load(open(rd + 'meta.json')); scale = m['scale']
        feet, cx = feet_cx(rd + 'ref.png', scale); scale *= hk
        frames, info = [], []
        for k, fm in sorted(m['frames'].items(), key=lambda kv: int(kv[0])):
            im = Image.open(rd + f'{int(k):04d}.png').convert('RGBA'); bb = im.getchannel('A').getbbox()
            frames.append((int(k), im.crop(bb))); tip = fm['tip']
            info.append((int(k), (bb[0] - cx) / scale, (bb[1] - feet) / scale, (tip[0] - cx) / scale, (tip[1] - feet) / scale))
        sheet, rects = pack(frames); key = f'ang-{cid}-{fam}R'
        sheet.save(OUT + 'img/' + key + '.webp', 'WEBP', quality=84, method=5)
        man['img'][key] = {'f': 'img/' + key + '.webp', 'w': round(sheet.width / scale, 1), 'h': round(sheet.height / scale, 1), 's': scale}
        man['meta']['ang'][key] = {'s': scale, 'fr': {str(n): [r[0], r[1], r[2], r[3], round(ox, 1), round(oy, 1), round(tx, 1), round(ty, 1), 0, 0, 0]
                                                    for (n, ox, oy, tx, ty), r in zip(info, rects)}}
    # ---- idle / fight / 漁獲 / walk
    bj = json.load(open(d + 'boy.json'))
    idle = Image.open(d + 'boy-idle.png').convert('RGBA'); fight = Image.open(d + 'boy-fight.png').convert('RGBA')
    W_, H_ = idle.size
    a = np.array(idle.getchannel('A')); legs = a[int(H_ * .6):]
    cols = np.where(legs.max(0) > 40)[0]; body_cx = (cols.min() + cols.max()) / 2
    ax_ = 392 - body_cx / SB; ay_ = 1266 - H_ / SB
    single(cid + '-idle', idle, SB, 90); single(cid + '-fight', fight, SB, 90)
    cat = Image.open(d + 'boy-catch.png').convert('RGBA')
    sc_ = SC
    ca = np.array(cat.getchannel('A')); lc = np.where(ca[int(cat.size[1] * .6):].max(0) > 40)[0]
    single(cid + '-catch', cat, sc_, 88)
    wj = json.load(open(d + 'boy-walk.json')); ws = Image.open(d + 'boy-walk.png').convert('RGBA')
    single(cid + '-walk', ws, SBW, 88)
    wa = np.array(ws.crop((0, 0, wj['fw'], wj['fh'])).getchannel('A'))
    tc = np.where(wa[int(wj['fh'] * .2):int(wj['fh'] * .45)].max(0) > 40)[0]
    man['meta'].setdefault('chars', {})[cid] = {
        'anchor': {'x': round(ax_, 1), 'y': round(ay_, 1), 'w': round(W_ / SB, 1), 'h': round(H_ / SB, 1)},
        'handIdle': [round(ax_ + bj['idle']['hand'][0] / SB, 1), round(ay_ + bj['idle']['hand'][1] / SB, 1)],
        'handFight': [round(ax_ + bj['fight']['hand'][0] / SB, 1), round(ay_ + bj['fight']['hand'][1] / SB, 1)],
        'catchW': round(cat.size[0] / sc_, 1), 'catchH': round(cat.size[1] / sc_, 1),
        'catchCx': round(((lc.min() + lc.max()) / 2) / sc_, 1),
        'catchTip': [round(bj['catch']['tip'][0] / sc_, 1), round(bj['catch']['tip'][1] / sc_, 1)],
        'walk': {'n': wj['n'], 'fw': round(wj['fw'] / SBW, 2), 'fh': round(wj['fh'] / SBW, 2), 'cx': round((tc.min() + tc.max()) / 2 / SBW, 1),
                 'hands': [[round(h[0] / SBW, 1), round(h[1] / SBW, 1)] for h in wj['hands']], 'rate': round(375 / (wj['stanceTravel'] / SBW), 3), 'noRod': True},
    }
    if os.path.exists(d + 'boy-head.png'): single(cid + '-head', Image.open(d + 'boy-head.png').convert('RGBA'), Image.open(d + 'boy-head.png').size[0] / 230, 90)
    c = man['meta']['chars'][cid]
    print(cid, 'h', c['anchor']['h'], 'catchH', c['catchH'], 'walk rate', c['walk']['rate'])
json.dump(man, open(OUT + 'assets.json', 'w'), ensure_ascii=False, separators=(',', ':'))
