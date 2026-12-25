"""2026-12-25：四位女生（格羅麗亞、張若蘭、藤原香織、女主角 heroine）改用 girl1.rar 原版女釣手 3D 身體＋骨架動作，衣服配件、臉、髮型照各自選角卡／女主角原圖（char3d dress.html、work/dress）。只重打包這四位。\n（以下為原 chars7_assets.py 說明）官方 2026-12-19 select.rar：五位新角色（強森、格羅麗亞、安東尼、張若蘭、藤原香織）。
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
# D 方案: this script deletes the girls' previous sets first — run it on a full staging copy, never on the only copy
if os.path.realpath(OUT).startswith('/home/claude/bestangler') and '--in-place' not in sys.argv:
    sys.exit('girl1_dress_assets.py: run on a staging copy (see README), or pass --in-place')
for _c in ['giloria', 'ruolan', 'kaori', 'heroine']:   # every input must exist before anything is removed
    for _f in ['boy.json', 'boy-idle.png', 'boy-catch.png', 'boy-walk.json', 'anim/H/meta.json', 'anim/C/meta.json', 'anim/L/meta.json', 'anim/CR/meta.json', 'anim/LR/meta.json']:
        if not os.path.exists(f'/home/claude/char3d/out7/{_c}/{_f}'): sys.exit(f'missing render input {_c}/{_f}: nothing removed')
import angler_anim as AA
AA.OUT = OUT
SRC = '/home/claude/char3d/out7/'
BOY = '/home/claude/char3d/out/'
IDS = ['giloria', 'ruolan', 'kaori', 'heroine']
man = json.load(open(OUT + 'assets.json'))

# ---- the girls' previous sets go (replaced below, same keys)
for cid in ('giloria', 'ruolan', 'kaori', 'heroine'):
    for k in list(man['img']):
        if k.startswith('ang-' + cid + '-') or k.startswith(cid + '-'):
            f = OUT + man['img'][k]['f']
            if os.path.exists(f): os.remove(f)
            del man['img'][k]
    for k in list(man['meta'].get('ang', {})):
        if k.startswith('ang-' + cid + '-'): del man['meta']['ang'][k]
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
HS = {'johnson': 1.0, 'giloria': .975, 'anthony': .985, 'ruolan': .97, 'kaori': .95, 'heroine': .97}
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
    c = man['meta']['chars'][cid]
    # ---- D 方案 (2026-12-25): the new landing timeline, the turning frames and the played 漁獲 performance
    c['land2'] = True
    if os.path.exists(d + 'turn.json'):
        tj = json.load(open(d + 'turn.json')); ts = Image.open(d + 'turn.png').convert('RGBA')
        single(cid + '-turn', ts, SBW, 88)
        c['turn'] = {'n': tj['n'], 'fw': round(tj['fw'] / SBW, 2), 'fh': round(tj['fh'] / SBW, 2),
                     'cx': {k: [round(v / SBW, 1) for v in vs] for k, vs in tj['cx'].items()}, 'fy': {k: [round(v / SBW, 1) for v in vs] for k, vs in tj['fy'].items()}}
    if os.path.exists(d + 'catch/catch.json'):
        cj = json.load(open(d + 'catch/catch.json')); ims = [Image.open(d + f'catch/{i:04d}.png').convert('RGBA') for i in range(cj['n'])]
        bbs = [im.getchannel('A').getbbox() for im in ims]
        bx = (min(b[0] for b in bbs) - 3, min(b[1] for b in bbs) - 3, max(b[2] for b in bbs) + 3, max(b[3] for b in bbs) + 3)
        cw, ch = bx[2] - bx[0], bx[3] - bx[1]; cols = max(1, 2048 // cw); rows = (cj['n'] + cols - 1) // cols
        sheet = Image.new('RGBA', (cw * cols, ch * rows))
        for i, im in enumerate(ims): sheet.paste(im.crop(bx), ((i % cols) * cw, (i // cols) * ch))
        single(cid + '-catchA', sheet, SC, 86)
        L = lambda v: round(v / SC, 1)
        c['catchAnim'] = {'n': cj['n'], 'entry': cj['entry'], 'fps': cj['fps'], 'cols': cols, 'rows': rows, 'fw': L(cw), 'fh': L(ch),
                          'fr': [[L(f['tip'][0] - bx[0]), L(f['tip'][1] - bx[1]), L(f['feet'][0] - bx[0]), L(f['feet'][1] - bx[1])] for f in cj['frames']]}
    print(cid, 'h', c['anchor']['h'], 'catchH', c['catchH'], 'walk rate', c['walk']['rate'], 'turn', 'turn' in c, 'catchAnim', 'catchAnim' in c)
json.dump(man, open(OUT + 'assets.json', 'w'), ensure_ascii=False, separators=(',', ':'))
