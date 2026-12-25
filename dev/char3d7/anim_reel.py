"""Boy reel-cranking loops (官方 2026-11-25：拋出後收線、中魚後搏魚都要有捲線動作；路亞竿/投竿不能用手竿的動作).
frames 125-140 = 收線 retrieve (rod forward and low), 141-156 = 搏魚 crank fight (rod raised and bent).
The left palm follows the reel's turning handle (numeric IK each frame).
python3 anim_reel.py probe out.png        contact sheet (back + side views)
python3 anim_reel.py render FAMILY        out/anim/<FAMILY>R/NNNN.png + meta.json   (FAMILY: C, L)"""
import base64, io, json, math, os, sys
import numpy as np
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw
sys.argv_ = sys.argv; sys.argv = ['x']
from anim_boy import ARGS, W, H, CAM, SCALE, GRIP, FAMILY, grade, state_at, LREL
sys.argv = sys.argv_
N = 16
import os as _os
# left hand closed round the handle knob (finger curl sign checked on this rig: LF)
LF = float(_os.environ.get('LF', 1))
LGRIP = {}
for _f in '1234':
    LGRIP[f'L_Finger{_f}'] = [0, 0, 55 * LF]; LGRIP[f'L_Finger{_f}1'] = [0, 0, 75 * LF]; LGRIP[f'L_Finger{_f}2'] = [0, 0, 55 * LF]
LGRIP['L_Finger0'] = [0, 0, 20 * LF]; LGRIP['L_Finger01'] = [0, 0, 25 * LF]
TW = float(_os.environ.get('TW', -20))   # torso turn toward the rod (X = twist on this rig)
CLAV = _os.environ.get('CLAV', '1') == '1'
RY = float(_os.environ.get('RY', 37)); RX = float(_os.environ.get('RX', -14)); RZ = float(_os.environ.get('RZ', 12))
# 官方 2026-11-25：男角捲線動作跟女角一樣 — rod held up on the right with both hands at head height, the reel beside
# the head and the left hand reaching across to turn the handle. rh: right palm target relative to the right shoulder.
POSES = {
    # like the girl's original frames: the rod raised on the right with the reel up beside/above the head,
    # the right elbow out to the side and the left hand reaching over to the handle
    'retrieve': {'body': {'Spine': [TW * .4, 0, 0], 'Spine1': [TW * .6, 0, -2], 'Neck': [-TW * .5, 0, 5]}, 'rh': [RX, RY, RZ], 'rinit': [0, 30, -30, 0, 95, -5],
                 'rod': {'dir': [-.72, 1, .38], 'bend': [.2, -.4, 1], 'k': .12}},
    'fight': {'body': {'Spine': [TW * .4, 0, 0], 'Spine1': [TW * .6, 0, -7], 'Neck': [-TW * .5, 0, 8]}, 'rh': [RX - 1, RY + 3, RZ - 3], 'rinit': [0, 30, -30, 0, 95, -5],
              'rod': {'dir': [-.68, 1, .3], 'bend': [.3, -.35, 1], 'k': .42}},
}
BOB = {'retrieve': 1.0, 'fight': 2.2}
import charenv as _ce, g1 as _g1
G1C = _ce.CID if _ce.CID in _g1.G1 else None
LAST = {}


def open_page(p):
    b = p.chromium.launch(args=ARGS); pg = b.new_page()
    import charenv
    pg.goto(charenv.URL); pg.wait_for_function('window.ready===true', timeout=60000)
    charenv.load(pg)
    return b, pg


BONE = """n => { const v = new R.THREE.Vector3(); R.bones[n].getWorldPosition(v); return v.toArray(); }"""


def state(pg, kind, i, fam, prevL, fixL=None):
    P = POSES[kind]; ph = i / N; a = 2 * math.pi * ph
    bob = BOB[kind]
    body = {k: list(v) for k, v in P['body'].items()}
    body['Spine1'] = [body['Spine1'][0] + math.sin(a) * bob * .6, body['Spine1'][1], body['Spine1'][2] + math.cos(a) * bob * .4]
    if G1C: body = _g1.add(body, _g1.reel_body(kind, i, G1C))
    pg.evaluate('resetPose()'); pg.evaluate('p => pose(p)', {**body, **GRIP, **LGRIP})
    if G1C: pg.evaluate('plant()')
    sh = pg.evaluate(BONE, 'R_UpperArm')
    rh = [sh[0] + P['rh'][0], sh[1] + P['rh'][1] + math.sin(a) * bob * .5, sh[2] + P['rh'][2]]
    r = pg.evaluate('a => ikArm("R", a[0], a[1], {reg: .003})', [rh, P['rinit']])
    rod = {**P['rod'], **FAMILY[fam], 'crank': a}
    rod['k'] = rod['k'] * (1 + .06 * math.sin(a * 2))      # the rod tip pumps a little with each turn
    pg.evaluate('o => setRod(o)', rod)
    knob = pg.evaluate('R.knob')
    if fixL is not None:   # smoothed loop: stay near the smoothed angles, only nudge the palm back onto the knob
        l = pg.evaluate('a => ikArm("L", a[0], a[1], {reg: .0015, clav: true, steps: [3, 1.5, .7, .3, .15]})', [knob, fixL])
        pg.evaluate('q => pose({L_UpperArm: q.slice(0, 3), L_Forearm: q.slice(3, 6), ...(q.length > 6 ? {L_Clavicle: q.slice(6, 9)} : {})})', l['p'])
        pg.evaluate('o => setRod(o)', rod)
        _rec(body, r, l, rod)
        return r, l
    starts = [prevL] if prevL else []
    starts += [[0, 30, -40, 0, 100, -10], [0, 20, -20, 0, 85, -5], [0, 35, -35, 0, 60, -20], [20, 10, -40, 0, 100, 0], [-20, 30, -10, 0, 70, -30]]
    best = None
    for st0 in starts:
        l = pg.evaluate('a => ikArm("L", a[0], a[1], {reg: .00005, clav: CLAV, steps: [24, 12, 6, 3, 1.5, .7, .3, .15]})'.replace('CLAV', 'true' if CLAV else 'false'), [knob, st0])
        if best is None or l['err'] < best['err'] - .3: best = l
        if best['err'] < .6: break
    l = best; pg.evaluate('q => pose({L_UpperArm: q.slice(0, 3), L_Forearm: q.slice(3, 6), ...(q.length > 6 ? {L_Clavicle: q.slice(6, 9)} : {})})', l['p'])
    pg.evaluate('o => setRod(o)', rod)   # rebuild after the final pose (rod follows the right hand)
    _rec(body, r, l, rod)
    return r, l


def _rec(body, r, l, rod):
    q = l['p']
    LAST['pose'] = {**body, **GRIP, **LGRIP, 'R_UpperArm': r['p'][:3], 'R_Forearm': r['p'][3:6], 'L_UpperArm': q[:3], 'L_Forearm': q[3:6], **({'L_Clavicle': q[6:9]} if len(q) > 6 else {})}
    LAST['rod'] = {k: (list(v) if isinstance(v, list) else v) for k, v in rod.items()}


def blend_render(pg, A, B, nums, d, meta, fam, net=None, net_from=0):
    """in-between frames from pose A to pose B (dicts {pose, rod}); u never reaches 0 or 1 (the end frames exist already)"""
    for j, num in enumerate(nums):
        u = (j + 1) / (len(nums) + 1); u = u * u * (3 - 2 * u)
        bones = set(A['pose']) | set(B['pose'])
        ps = {b: [A['pose'].get(b, [0, 0, 0])[c] + (B['pose'].get(b, [0, 0, 0])[c] - A['pose'].get(b, [0, 0, 0])[c]) * u for c in range(3)] for b in bones}
        pg.evaluate('resetPose()'); pg.evaluate('p => pose(p)', ps)
        if G1C: pg.evaluate('plant()')
        ra, rb = A['rod'], B['rod']
        ro = {'dir': [ra['dir'][c] + (rb['dir'][c] - ra['dir'][c]) * u for c in range(3)], 'bend': [ra['bend'][c] + (rb['bend'][c] - ra['bend'][c]) * u for c in range(3)],
              'k': ra['k'] + (rb['k'] - ra['k']) * u, **FAMILY[fam], 'crank': ra.get('crank', 0) if u < .5 else rb.get('crank', 0)}
        if 'butt' in ra or 'butt' in rb: ro['butt'] = ra.get('butt', rb.get('butt', .14)) + (rb.get('butt', ra.get('butt', .14)) - ra.get('butt', rb.get('butt', .14))) * u
        pg.evaluate('o => setRod(o)', ro)
        pg.evaluate('o => setNet(o)', net if (net and j >= net_from) else None)
        im, tip = shoot(pg); im.save(d + f'{num:04d}.png')
        nt = pg.evaluate(f'R.netTop ? ptScreen(R.netTop, {W}, {H}) : null')
        meta['frames'][str(num)] = {'tip': tip, 'net': nt, 'kind': (net or {}).get('kind', 0) if nt else 0, 'errL': 0}
    pg.evaluate('o => setNet(o)', None)


def solve_loop(pg, kind, fam, H_=2):
    """16 left-arm poses for one handle turn: solve continuously, keep the low harmonics of every joint angle
    (a smooth, even circle with no snaps), then nudge each frame back onto the knob"""
    prev = None; raw = []
    for rep in range(2):
        for i in range(N):
            r, l = state(pg, kind, i, fam, prev); prev = l['p']
            if rep == 1: raw.append(l['p'])
    P = np.array(raw, float); F = np.fft.rfft(P, axis=0); F[H_ + 1:] = 0; S = np.fft.irfft(F, n=N, axis=0)
    out = []
    for i in range(N):
        r, l = state(pg, kind, i, fam, None, list(S[i])); out.append(l['p'])
    jr = np.abs(np.diff(np.vstack([P, P[:1]]), axis=0)).max(); jo = np.abs(np.diff(np.vstack([np.array(out), np.array(out[:1])]), axis=0)).max()
    print(kind, 'max joint step raw %.1f smooth %.1f deg' % (jr, jo))
    return out


def shoot(pg, az=180):
    url = pg.evaluate('o => shootFix(o)', {**CAM, 'az': az})
    im = grade(Image.open(io.BytesIO(base64.b64decode(url.split(',')[1]))).convert('RGBA'))
    tip = pg.evaluate(f'R.rodTip ? ptScreen(R.rodTip, {W}, {H}) : null')
    return im, tip


if __name__ == '__main__':
    mode = sys.argv[1]
    with sync_playwright() as p:
        b, pg = open_page(p)
        if mode == 'probe':
            tiles = []
            for kind in ['retrieve', 'fight']:
                prev = None
                for i in [0, 4, 8, 12]:
                    r, l = state(pg, kind, i, 'L', prev); prev = l['p']
                    for az in ([180, 120] if i == 0 else [180]):
                        im, tip = shoot(pg, az)
                        bg = Image.new('RGBA', im.size, (50, 110, 130, 255)); bg.alpha_composite(im)
                        t = bg.crop((300, 250, 900, 1150)).resize((400, 600)); ImageDraw.Draw(t).text((4, 4), f'{kind} {i} az{az} eL{l["err"]:.1f} eR{r["err"]:.1f}', fill='white'); tiles.append(t)
            o = Image.new('RGB', (400 * len(tiles), 600)); [o.paste(t.convert('RGB'), (k * 400, 0)) for k, t in enumerate(tiles)]; o.save(sys.argv[2])
        elif mode == 'scan':
            prev = None; errs = []
            for kind in ['retrieve', 'fight']:
                prev = None
                for i in range(0, N, 2):
                    r, l = state(pg, kind, i, 'L', prev); prev = l['p']; errs.append(l['err'])
            print('scan', _os.environ.get('RX'), _os.environ.get('RY'), _os.environ.get('RZ'), _os.environ.get('TW'), 'max', round(max(errs), 1), 'mean', round(sum(errs) / len(errs), 1))
        elif mode == 'zoom':   # close-up of the hands and reel through one turn
            tiles = []; kind = sys.argv[3] if len(sys.argv) > 3 else 'retrieve'
            Ls = solve_loop(pg, kind, 'L')
            for _ in [0]:
                for i in range(0, N, 2):
                    r, l = state(pg, kind, i, 'L', None, Ls[i])
                    im, tip = shoot(pg); bg = Image.new('RGBA', im.size, (50, 110, 130, 255)); bg.alpha_composite(im)
                    k = pg.evaluate(f'ptScreen(R.knob, {W}, {H})')
                    t = bg.crop((int(k[0]) - 110, int(k[1]) - 110, int(k[0]) + 110, int(k[1]) + 110)).resize((330, 330))
                    ImageDraw.Draw(t).text((4, 4), f'{i} eL{l["err"]:.1f}', fill='white'); tiles.append(t)
            o = Image.new('RGB', (330 * len(tiles), 330)); [o.paste(t.convert('RGB'), (k * 330, 0)) for k, t in enumerate(tiles)]; o.save(sys.argv[2])
        elif mode == 'render':
            import charenv; fam = sys.argv[2]; d = charenv.out() + f'anim/{fam}R/'; os.makedirs(d, exist_ok=True)
            meta = {'scale': SCALE, 'frames': {}}
            pg.evaluate('resetPose()'); pg.evaluate('o => setRod(o)', None); im, _ = shoot(pg); im.save(d + 'ref.png')   # standing, for feet/centre
            for kind, base in [('retrieve', 125), ('fight', 141)]:
                Ls = solve_loop(pg, kind, fam)
                for i in range(N):
                    r, l = state(pg, kind, i, fam, None, Ls[i])
                    im, tip = shoot(pg); im.save(d + f'{base + i:04d}.png'); meta['frames'][str(base + i)] = {'tip': tip, 'net': None, 'kind': 0, 'errL': round(l['err'], 2)}
            # 157-164: after the cast lands, raise the rod and bring the left hand up to the reel handle (into frame 125)
            r0, l0 = None, None
            prev = None
            for rep in range(2):
                for i in range(N):
                    r0, l0 = state(pg, 'retrieve', i, fam, prev); prev = l0['p']
                    if rep == 1 and i == 0: break
                if rep == 1: break
            P0 = state_at(113, fam); Pt = POSES['retrieve']
            end = {**{k: list(v) for k, v in Pt['body'].items()}, 'R_UpperArm': r0['p'][:3], 'R_Forearm': r0['p'][3:6], 'L_UpperArm': l0['p'][:3], 'L_Forearm': l0['p'][3:6], **({'L_Clavicle': l0['p'][6:9]} if len(l0['p']) > 6 else {})}
            rod_end = {**Pt['rod'], **FAMILY[fam], 'crank': 0}
            for j in range(8):
                u = (j + 1) / 9; u = u * u * (3 - 2 * u)
                bones = set(P0['pose']) | set(end)
                ps = {b: [P0['pose'].get(b, [0, 0, 0])[c] + (end.get(b, P0['pose'].get(b, [0, 0, 0]))[c] - P0['pose'].get(b, [0, 0, 0])[c]) * u for c in range(3)] for b in bones if not b.startswith('L_Finger')}
                fing = {k: [LREL.get(k, [0, 0, 0])[c] * (1 - u) + LGRIP.get(k, [0, 0, 0])[c] * u for c in range(3)] for k in set(LREL) | set(LGRIP)}
                pg.evaluate('resetPose()'); pg.evaluate('p => pose(p)', {**ps, **GRIP, **fing})
                ro = {'dir': [P0['rod']['dir'][c] + (rod_end['dir'][c] - P0['rod']['dir'][c]) * u for c in range(3)],
                      'bend': [P0['rod']['bend'][c] + (rod_end['bend'][c] - P0['rod']['bend'][c]) * u for c in range(3)],
                      'k': P0['rod']['k'] + (rod_end['k'] - P0['rod']['k']) * u, **FAMILY[fam], 'crank': 0}
                pg.evaluate('o => setRod(o)', ro)
                im, tip = shoot(pg); im.save(d + f'{157 + j:04d}.png'); meta['frames'][str(157 + j)] = {'tip': tip, 'net': None, 'kind': 0, 'errL': 0}
            if G1C:   # 2026-12-25 D 方案 transitions into / out of the reel sets (no cross-faded double figure in the game)
                def base(n):
                    st = state_at(n, fam); return {'pose': st['pose'], 'rod': st['rod'], 'net': st['net']}
                Lf = solve_loop(pg, 'fight', fam); state(pg, 'fight', 0, fam, None, Lf[0]); F0 = {'pose': dict(LAST['pose']), 'rod': dict(LAST['rod'])}
                Lr = solve_loop(pg, 'retrieve', fam); state(pg, 'retrieve', N - 1, fam, None, Lr[N - 1]); R15 = {'pose': dict(LAST['pose']), 'rod': dict(LAST['rod'])}
                b71, b41, b1 = base(71), base(41), base(1)
                blend_render(pg, F0, b71, [165, 166, 167, 168], d, meta, fam, net=b71['net'], net_from=2)   # crank fight -> reach for the net
                blend_render(pg, b41, F0, [169, 170, 171, 172], d, meta, fam)                              # strike -> both hands on the reel
                blend_render(pg, R15, b1, [173, 174, 175, 176], d, meta, fam)                              # wound in -> standing
            json.dump(meta, open(d + 'meta.json', 'w')); print('done', fam, max(v['errL'] for v in meta['frames'].values()))
        b.close()
