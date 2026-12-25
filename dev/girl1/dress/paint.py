# Paint the girl1 body atlas (2048, clean xatlas layout) as one of the girls, from her official select card / original art.
# python3 paint.py CID  ->  /home/claude/char3d/girl/<cid>_tex.png  _n.png  _mr.png
import sys, math, numpy as np, cv2, cairocffi as cairo
CID = sys.argv[1]
M = np.load('/home/claude/work/dress/maps2048.npz')
POS, NRM, PART, CLS, COV = M['pos'], M['nrm'], M['part'], M['cls'], M['cov']
BN = [str(b) for b in M['bones']]
base = cv2.imread('/home/claude/work/dress/base2048.png').astype(np.float32)   # BGR
S = base.shape[0]
X, Y, Z = POS[..., 0], POS[..., 1], POS[..., 2]
NX, NY, NZ = NRM[..., 0], NRM[..., 1], NRM[..., 2]
pn = lambda *names: np.isin(PART, [BN.index(n) for n in names if n in BN])
side = lambda n: [s + n for s in ('L_', 'R_')]
FING = [f'{s}Finger{a}{b}' for s in ('L_', 'R_') for a in range(5) for b in ('', '1', '2')]
TIPS = [f'{s}Finger{a}2' for s in ('L_', 'R_') for a in range(5)]
torso = pn('Pelvis', 'Spine', 'Spine1', 'Spine2', 'Neck', *side('Clavicle'))
upperarm, forearm, hand, fingers = pn(*side('UpperArm')), pn(*side('Forearm')), pn(*side('Hand')), pn(*FING)
thigh, calf, foot = pn(*side('Thigh')), pn(*side('Calf')), pn(*side('Foot'), *side('Toe0'))
head = pn('Head')
JEANS, LEATHER, PINK, HAIR, SKIN = CLS == 1, CLS == 2, CLS == 3, CLS == 4, CLS == 5
rng = np.random.default_rng(11)
def noise(sig, amp, seed=0):
    r = np.random.default_rng(seed); n = cv2.resize(cv2.GaussianBlur(r.normal(0, 1, (S // 4, S // 4)).astype(np.float32), (0, 0), max(sig / 4, .5)), (S, S))
    return n / (n.std() + 1e-6) * amp
def col(hexs):   # '#rrggbb' -> BGR float
    h = hexs.lstrip('#'); return np.array([int(h[4:6], 16), int(h[2:4], 16), int(h[0:2], 16)], np.float32)
out = base.copy()
lum = cv2.cvtColor(base.astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
def put(mask, rgb, a=1.0):
    global out
    m = (mask.astype(np.float32) * a)[..., None]
    out = out * (1 - m) + rgb * m
def tone(target, detail=.35, seed=1, lumsrc=None):
    """flat colour with the base texture's own folds kept as gentle light/dark (detail) + a little fabric noise"""
    l = lum if lumsrc is None else lumsrc
    hp = l - cv2.GaussianBlur(l, (0, 0), 6)
    f = 1 + hp[..., None] * 2.2 * detail + noise(3, .035, seed)[..., None]
    return np.clip(target[None, None, :] * f, 0, 255)
def recolor(mask, target, keep=.9):
    """re-dye keeping the original luminance pattern (denim -> khaki, blonde -> red ...)"""
    global out
    l = lum[..., None]; ml = np.median(lum[mask]) if mask.any() else .5
    dyed = np.clip(target[None, None, :] * (l / max(ml, .05)) ** keep, 0, 255)
    put(mask, dyed)
# ---- skin: the girl's own skin colour, flat with soft variation where cloth is turned into skin
skin_ref = np.median(base[SKIN & torso & (Y < 1.25) & (Y > 1.05)], axis=0)
def skin_fill(seed=3):
    return np.clip(skin_ref[None, None, :] * (1 + noise(30, .015, seed)[..., None] + noise(4, .006, seed + 1)[..., None]), 0, 255)
SK = skin_fill()
# pattern coordinates in metres on the body surface (front/back use x, the sides use z)
PU = np.where(np.abs(NX) > np.abs(NZ), Z, X); PV = Y
def tile_sample(tile, k):
    th, tw = tile.shape[:2]
    mx = ((PU * k) % 1 * tw).astype(np.float32); my = ((1 - (PV * k) % 1) * th).astype(np.float32)
    return cv2.remap(tile, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP).astype(np.float32)
def floral_tile(bg, petals, centre, leaf=None, n=26, seed=5, size=512, white=False):
    r = np.random.default_rng(seed); surf = cairo.ImageSurface(cairo.FORMAT_RGB24, size, size); cr = cairo.Context(surf)
    c = [int(bg[i:i + 2], 16) / 255 for i in (1, 3, 5)]; cr.set_source_rgb(*c); cr.paint()
    for _ in range(n):
        x, y, rad = r.uniform(0, size), r.uniform(0, size), r.uniform(.05, .11) * size; rot = r.uniform(0, 6.28)
        pc = petals[r.integers(len(petals))]; pc = [int(pc[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        for dx in (-size, 0, size):
            for dy in (-size, 0, size):
                cr.save(); cr.translate(x + dx, y + dy); cr.rotate(rot)
                if leaf:
                    lc = [int(leaf[i:i + 2], 16) / 255 for i in (1, 3, 5)]; cr.set_source_rgba(*lc, .9)
                    for k in range(2): cr.save(); cr.rotate(k * 2.6 + .4); cr.scale(rad * 1.25, rad * .4); cr.arc(.9, 0, .6, 0, 6.28); cr.restore(); cr.fill()
                for k in range(5):
                    cr.save(); cr.rotate(k * 6.283 / 5); cr.scale(rad * .62, rad * .36); cr.arc(1.0, 0, 1, 0, 6.28); cr.restore()
                    cr.set_source_rgba(*pc, .95); cr.fill_preserve() if False else cr.fill()
                    cr.save(); cr.rotate(k * 6.283 / 5); cr.set_line_width(rad * .05); cr.set_source_rgba(0, 0, 0, .18); cr.move_to(rad * .15, 0); cr.line_to(rad * .9, 0); cr.stroke(); cr.restore()
                cc = [int(centre[i:i + 2], 16) / 255 for i in (1, 3, 5)]; cr.set_source_rgb(*cc); cr.arc(0, 0, rad * .2, 0, 6.28); cr.fill()
                cr.restore()
    surf.flush(); a = np.ndarray((size, size, 4), np.uint8, surf.get_data())[..., :3].copy()   # BGRA -> BGR
    return a
def band_mask(cx, cy, cz, r, axis=None):
    return (X - cx) ** 2 + (Y - cy) ** 2 + (Z - cz) ** 2 < r * r
# ---------------------------------------------------------------------------------------------------------------- outfits
# shared landmarks (girl1 body on the Bip01 rig, metres): knee .533, hip .94, pelvis 1.005, chest 1.30, shoulder 1.41, neck 1.46
legs = thigh | calf | foot | (JEANS & ~torso) | ((Y < 1.0) & ~hand & ~fingers & ~forearm)
upper_body = torso | upperarm
cloth_upper = upper_body & (LEATHER | PINK | SKIN) & ~head
front = NZ > 0
if CID in ('giloria', 'heroine'):
    # 格羅麗亞：紅橘花紋細肩帶綁帶上衣（露腰）、牛仔短褲（毛邊）、咖啡色皮帶＋皮套、皮手環、咖啡色長靴；金色長髮、白牛仔帽
    # 女主角（原版圖）：紅底白花繞頸綁帶短上衣、牛仔短褲、皮帶＋腰包水壺、紅綁帶涼鞋；金色長髮、白牛仔帽
    put(cloth_upper | (upper_body & JEANS & (Y > 1.07)), SK)                    # jacket / pink top -> skin, then the top on top
    if CID == 'giloria':
        tile = floral_tile('#d8401f', ['#f6a23a', '#ffcf5a', '#ff7a3c', '#f26a7e'], '#ffe7a0', leaf='#b02a16', seed=7)
        top = torso & (Y > 1.165) & (Y < 1.375) & (np.abs(X) < .135 - (Y - 1.30).clip(0) * .5) & ~(front & (np.abs(X) < .03 + (Y - 1.30).clip(0) * .5) & (Y > 1.30))
        top &= ~((~front) & (Y > 1.34))                                           # low open back, held by the straps
    else:
        tile = floral_tile('#c8202a', ['#ffffff', '#ffe8ee', '#ffd0d8'], '#ffd23c', leaf=None, seed=9)
        top = torso & (Y > 1.215) & (Y < 1.37) & (np.abs(X) < .135 - (Y - 1.30).clip(0) * .5) & ~((~front) & (Y > 1.30))        # halter crop top, tied at the back
    fl = tile_sample(tile, 7.0)
    if CID == 'giloria':   # thin spaghetti straps over the shoulders
        straps = (torso | pn(*side('Clavicle'))) & (np.abs(np.abs(X) - .085) < .0095) & (Y > 1.33)
        put(straps, col('#c9361c'))
    hp = lum - cv2.GaussianBlur(lum, (0, 0), 6)
    put(top, np.clip(fl * (1 + hp[..., None] * .8), 0, 255))
    edge = top & ~cv2.erode(top.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
    put(edge, col('#8a1c10'), .55)
    # denim cut-off shorts: the jeans down to the hem, frayed white edge; skin below
    hem = .80 if CID == 'giloria' else .815
    shorts = (Y >= hem) & (Y < 1.075) & ~hand & ~fingers & ~forearm & ~upperarm & ~head
    below = legs & (Y < hem)
    put(below, SK)
    blue = col('#355d8c')
    put(shorts & ~JEANS, tone(blue, .3, 4)); put(shorts & JEANS, tone(blue, .9, 4, lumsrc=lum), .35)                                      # any leg part that was not denim
    fr = shorts & (Y < hem + .018); put(fr, col('#cfd8e6'), .55 + 0 * fr)          # frayed hem
    threads = below & (Y > hem - .012) & (noise(1.2, 1, 21) > .9); put(threads, col('#dfe6ef'), .7)
    if CID == 'giloria':
        boots = legs & (Y < .44)                                                 # tall brown boots to below the knee
        put(boots, tone(col('#7a4a28'), .5, 6)); put(boots & (Y > .425), col('#5a3418'), .8)   # boot top rim
        put(legs & (Y < .025), col('#2a1a10'))                                   # sole
        # leather bracelets on both wrists
        for s in ('L_', 'R_'):
            hp_ = M['pos'][PART == BN.index(s + 'Hand')]
            if len(hp_): c = np.median(hp_, 0); bw = (forearm | hand) & (np.sqrt((X - c[0]) ** 2 + (Y - c[1]) ** 2 + (Z - c[2]) ** 2) < .055) & (np.sqrt((X - c[0]) ** 2 + (Y - c[1]) ** 2 + (Z - c[2]) ** 2) > .032)
            else: bw = np.zeros_like(forearm)
            put(bw & forearm, tone(col('#6b4428'), .4, 8))
    else:
        # strappy red-laced sandals with a dark wedge sole
        put(legs & (Y < .12), SK)
        lace = legs & (Y < .12) & ((np.sin((Y * 260) + np.arctan2(X - np.sign(X) * .1, Z) * 2) > .55))
        put(lace, col('#d22a3a'))
        put(legs & (Y < .03), col('#2a1e1a'))
    hair_col = col('#d8b763')
elif CID == 'ruolan':
    # 張若蘭：黑色背心、咖啡色格子褶裙、黑色露指手套、黑長靴；紅色高馬尾、卡其棒球帽
    put(cloth_upper | (upper_body & JEANS & (Y > 1.07)), SK)
    tank = torso & (Y > 1.07) & (Y < 1.395) & ~(front & (Y > 1.345) & (np.abs(X) < .085)) & ~((~front) & (Y > 1.37) & (np.abs(X) < .07))
    tank &= ~(np.abs(X) > .135)                                                   # wide shoulder straps, bare shoulders
    put(tank, tone(col('#18181b'), .55, 12))
    put(tank & ~cv2.erode(tank.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool), col('#2c2c31'), .7)
    skirt = (Y >= .88) & (Y < 1.075) & ~hand & ~fingers & ~forearm & ~upperarm & ~head                                        # under the pleated skirt (the skirt mesh sits over it)
    put(skirt, tone(col('#5c4430'), .3, 13))
    put(legs & (Y < .88), SK)
    boots = legs & (Y < .45); put(boots, tone(col('#151517'), .5, 14)); put(boots & (Y > .435), col('#2b2b2e'), .8); put(legs & (Y < .025), col('#0b0b0c'))
    tipsm = pn(*TIPS)
    put((hand | (fingers & ~tipsm)), tone(col('#1a1a1c'), .4, 15))                # fingerless gloves
    hair_col = col('#7c2620')
elif CID == 'kaori':
    # 藤原香織：藍色短袖 T 恤（胸前小字）、卡其短褲、咖啡色短靴；棕色長髮、草帽＋米白緞帶
    put(cloth_upper | (upper_body & JEANS & (Y > 1.07)), SK)
    shirt = (torso & (Y > 1.02)) | (upperarm & (Y > 1.30))
    shirt &= ~(front & (Y > 1.40) & (np.abs(X) < .055)) & ~((~front) & (Y > 1.44))
    put(shirt, tone(col('#3c6aa0'), .55, 16))
    put(shirt & ~cv2.erode(shirt.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool), col('#2e5684'), .8)
    logo = front & torso & (Y > 1.315) & (Y < 1.335) & (X > .04) & (X < .095)
    put(logo & (noise(1.0, 1, 31) > -.2), col('#dfe8f2'), .85)
    hem = .80; shorts = (Y >= hem) & (Y < 1.075) & ~hand & ~fingers & ~forearm & ~upperarm & ~head
    put(legs & (Y < hem), SK)
    recolor(shorts & JEANS, col('#b49866'), .3); put(shorts & ~JEANS, tone(col('#b49866'), .3, 17))
    put(shorts & (Y < hem + .012), col('#8f7650'), .8)
    boots = legs & (Y < .16); put(boots, tone(col('#6a4026'), .5, 18)); put(legs & (Y < .025), col('#2a1a10'))
    hair_col = col('#5a3a28')
# hair the girl1 bob keeps as an underlayer, dyed to her colour; eyes after the card
hm = HAIR & head
# the girl1 bob texture has harsh zig-zag strands: soften it and dye it (the GLB locks carry the visible length)
soft = cv2.GaussianBlur(lum, (0, 0), 3.5) * .75 + lum * .25
hp_h = soft - cv2.GaussianBlur(soft, (0, 0), 12)
hcol = np.clip(hair_col[None, None, :] * (1 + hp_h[..., None] * 1.6 + noise(2, .03, 41)[..., None]), 0, 255)
put(hm, hcol)
iris = head & (CLS != 4)
b8 = base.astype(np.uint8); hsv = cv2.cvtColor(b8, cv2.COLOR_BGR2HSV)
teal = head & (hsv[..., 0] > 70) & (hsv[..., 0] < 105) & (hsv[..., 1] > 60)
eye = {'giloria': '#3f7fd0', 'heroine': '#5a7a4a', 'ruolan': '#6a3e22', 'kaori': '#3f8a4e'}[CID]
recolor(teal, col(eye), .8)
out[~COV] = 0
img = np.clip(out, 0, 255).astype(np.uint8)
# pad the charts so mip-mapping never pulls in black
pad = img.copy(); m = COV.astype(np.uint8)
for _ in range(12):
    d = cv2.dilate(pad, np.ones((3, 3), np.uint8)); grow = (m == 0); pad[grow] = d[grow]; m = cv2.dilate(m, np.ones((3, 3), np.uint8))
cv2.imwrite(f'/home/claude/char3d/girl/{CID}_tex.png', pad)
L = cv2.cvtColor(pad, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
hp = cv2.GaussianBlur(L - cv2.GaussianBlur(L, (0, 0), 10), (0, 0), 1.2)
gx = cv2.Sobel(hp, cv2.CV_32F, 1, 0, ksize=3); gy = cv2.Sobel(hp, cv2.CV_32F, 0, 1, ksize=3); k = 4.0
nx, ny, nz = -gx * k, -gy * k, np.ones_like(gx); n = np.sqrt(nx * nx + ny * ny + nz * nz)
cv2.imwrite(f'/home/claude/char3d/girl/{CID}_n.png', ((np.dstack([nz / n, ny / n, nx / n]) * .5 + .5) * 255).astype(np.uint8))
rough = np.full((S, S), .62, np.float32); rough[LEATHER] = .45
mr = np.zeros((S, S, 3), np.uint8); mr[..., 1] = (rough * 255).astype(np.uint8); mr[..., 2] = 255
cv2.imwrite(f'/home/claude/char3d/girl/{CID}_mr.png', mr)
print(CID, 'ok')
