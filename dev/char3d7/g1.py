"""2026-12-25 D 方案：girl1 bodies (giloria, ruolan, kaori, heroine) — shared corrections and the per-character acting layer.
FOOT: the girl1 foot is modelled on tiptoe (toes pointing down, the sole toward a low camera); the ankle is turned up by FOOT
degrees in the bind pose, and a heel block under each heel brings the heel down to the ground (boots / wedge sandals)."""
G1 = ('giloria', 'ruolan', 'kaori', 'heroine')
FOOT = 24
HEEL = {'giloria': '#5e3b22', 'ruolan': '#161414', 'kaori': '#5d3d27', 'heroine': '#c9a676'}

def setup(pg, cid):
    pg.evaluate("""a => { const T = R.THREE;
      for (const n of ['L_Foot', 'R_Foot']) { const b = R.bones[n]; if (!b.userData.q0) b.userData.q0 = b.quaternion.clone();
        b.userData.q0 = b.userData.q0.clone().multiply(new T.Quaternion().setFromEuler(new T.Euler(0, 0, a * Math.PI / 180))); b.quaternion.copy(b.userData.q0); }
      R.model.updateMatrixWorld(true); }""", FOOT)
    r = pg.evaluate('o => addHeels(o)', {'color': HEEL[cid], 'rough': .45 if cid == 'ruolan' else .62})
    pg.evaluate('plantRef()')
    return r

import math
# ---------------- acting layer: whole-body motion added on top of the shared arm keyframes ----------------
# rig axes (probe 2026-12-25): Thigh z+ = hip flexion, Calf z- = knee flexion, Foot z+ = toe up; Spine1/Spine2 z+ = bend
# forward, y = side bend, x = twist; Head z+ = nod down. Thighs hang from Spine (Biped), so the legs get their own bend and
# the upper body leans from Spine1 up; plant() keeps the feet on the boards.
STYLE = {   # knee: how much she sinks under load; open: shoulder / twist range of the cast; cock: idle weight on one leg (+R/-L)
    'giloria': {'knee': 1.0, 'open': 1.25, 'cock': 1.0, 'breath': 1.0, 'head': 1.0},
    'ruolan': {'knee': 1.35, 'open': .75, 'cock': 0.0, 'breath': .8, 'head': .7},
    'kaori': {'knee': .9, 'open': 1.0, 'cock': -.45, 'breath': 1.15, 'head': 1.2},
    'heroine': {'knee': 1.0, 'open': .9, 'cock': .35, 'breath': .9, 'head': .9},
}


def legs(a, side='both', lift=0.0):
    """knees bent by a degrees (thigh a, knee 2a, ankle a keeps the sole flat)"""
    out = {}
    for s in ('L', 'R'):
        k = a if side in ('both', s) else 0
        if k: out.update({f'{s}_Thigh': [0, 0, k], f'{s}_Calf': [0, 0, -2 * k], f'{s}_Foot': [0, 0, k - lift * (s == side)]})
    return out


def add(*ds):
    out = {}
    for d in ds:
        for k, v in d.items():
            o = out.get(k, [0, 0, 0]); out[k] = [o[i] + v[i] for i in range(3)]
    return out


def ss(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)


def env(n, pts):
    """piecewise smooth envelope through (frame, value) points"""
    if n <= pts[0][0]: return pts[0][1]
    for (a, va), (b, vb) in zip(pts, pts[1:]):
        if a <= n <= b: return va + (vb - va) * ss((n - a) / (b - a) if b > a else 1)
    return pts[-1][1]


def idle_body(t, S):
    """t: 0..1 around the standing loop (frame 1 == frame 32): breathing from the chest, weight on one leg, eyes on the float"""
    w = math.sin(2 * math.pi * t)
    c = S['cock']; side = 'L' if c > 0 else 'R'   # cock>0: weight on the right leg, the left knee relaxed
    d = add({'Spine2': [0, 0, -1.3 * S['breath'] * w], 'Neck': [0, 0, .6 * S['breath'] * w], 'Head': [0, .6 * math.sin(2 * math.pi * t + 1), 4 * S['head']],
             'Spine1': [0, 1.8 * c + .5 * w, 0]},
            legs(7 * abs(c), side) if c else {})
    return d


def fight_body(load, S, sway=0.0):
    """load 0..1: hips back, both knees take the weight, the chest leans away from the fish, eyes follow the line"""
    k = (6 + 10 * load) * S['knee']
    return add(legs(k), {'Spine1': [-4 * load + 3 * sway, -2 * sway, -6 * load], 'Spine2': [0, 0, -3 * load], 'Head': [0, 2 * sway, 3 + 2 * load]})


def body(n, cid):
    S = STYLE[cid]
    if 1 <= n <= 32: return idle_body((n - 1) / 31, S)
    if 33 <= n <= 56:   # 揚竿: an instant drop of the hips and a lean back, then she comes back up
        e = env(n, [(33, 0), (35, 1), (41, 1), (48, .35), (56, 0)])
        return add(fight_body(e, S), idle_body(0, S) if n > 50 else {})
    if 57 <= n <= 63:
        ph = (n - 57) / 6; return fight_body(.75 + .2 * math.sin(2 * math.pi * ph), S, math.sin(2 * math.pi * ph) * .6)
    if 64 <= n <= 70:   # 大魚中鉤: yanked forward, a step of weight onto the front, then she fights it back
        e = env(n, [(64, 0), (67, 1), (70, 0)])
        return add(fight_body(.8, S), {'Spine1': [0, 0, 14 * e], 'Spine2': [0, 0, 6 * e], 'Head': [0, 0, 4 * e]}, legs(6 * e))
    if 71 <= n <= 85:   # 撈魚: still braced, reach down with the net, lift, then the load comes off
        if n <= 77:
            reach = env(n, [(71, 0), (73, 1), (74, 1), (76, .3), (77, 0)])
            return add(fight_body(env(n, [(71, .8), (75, .6), (77, .45)]), S), {'Spine1': [6 * reach, 4 * reach, 8 * reach]}, legs(5 * reach))
        u = env(n, [(77, 0), (81, 1), (85, 1)])
        return add(fight_body(.45 * (1 - u), S), {'Head': [0, 4 * u, 9 * u * S['head']], 'Spine1': [3 * u, 0, 3 * u]}, idle_body(.25 * u, S) if u > .99 else {})
    if 86 <= n <= 124:  # 拋竿: load onto the back foot, turn the hips and chest, drive forward, follow through, settle
        o = S['open']
        back = env(n, [(86, 0), (90, .6), (93, 1), (95, .2), (97, 0)])
        fwd = env(n, [(93, 0), (96, 1), (100, .8), (110, .25), (124, 0)])
        twist = env(n, [(86, 0), (92, -1), (95, .2), (97, 1), (104, .4), (124, 0)])
        return add(legs(8 * back * S['knee'], 'R'), legs(6 * fwd * S['knee'], 'L'), legs(3 * back),
                   {'Spine1': [10 * o * twist, 0, -5 * back + 8 * fwd * o], 'Spine2': [5 * o * twist, 0, -3 * back + 4 * fwd],
                    'Head': [-6 * o * twist, 0, 3 + 3 * fwd]})
    return {}


def reel_body(kind, i, cid, N=16):
    S = STYLE[cid]; a = 2 * math.pi * i / N
    if kind == 'fight': return add(legs((12 + 2 * math.sin(a)) * S['knee']), {'Spine2': [0, 0, -3]})
    return add(legs(4 * S['knee']), {'Spine2': [0, 0, -.8 * math.sin(a)]})


def keys(IDLE, FIGHT, P, ROD_FIGHT):
    """arm / rod / net keyframes that replace the shared ones for the girl1 bodies (anim_boy KEY):
    大魚中鉤 ends back in the fight pose (no snap from 70 to 57); 撈魚 71-85 is reach - sink - lead in - lift - unload - hold,
    the net handle keeps its length (85) and comes in by the elbow and by turning toward the camera (no shrinking pole).
    net kind 3 = the net still out of the water (the fish stays where it is)"""
    NL = 85
    held = {'dir': [.6, -.55, .4], 'len': NL, 'normal': [0, 1, 0], 'kind': 3}
    rod_up = {'dir': [-.25, 1, .1], 'bend': [.7, -.2, .6], 'k': .25}
    near = {'dir': [.45, .28, -.85], 'len': NL, 'normal': [0, 1, 0], 'kind': 2}
    low = {'dir': [.5, -.08, -.86], 'len': NL, 'normal': [0, 1, 0], 'kind': 2}
    return {
        70: (P(FIGHT, R_UpperArm=[0, 14, -26], R_Forearm=[0, 70, -4], Spine1=[0, 0, 2]), {'dir': [-.36, 1, .24], 'bend': [.9, -.25, .6], 'k': .5}, None),
        71: (P(FIGHT, L_UpperArm=[0, 34, -8], L_Forearm=[0, 8, -18]), ROD_FIGHT, held),
        72: (P(FIGHT, L_UpperArm=[0, 26, -30], L_Forearm=[0, 2, -14], Spine1=[0, 3, 2]), {'dir': [-.3, 1, .15], 'bend': [.8, -.2, .6], 'k': .4}, {'dir': [.8, -.85, .45], 'len': NL, 'normal': [0, 1, 0], 'kind': 3}),
        73: (P(FIGHT, L_UpperArm=[0, 18, -46], L_Forearm=[0, 0, -8], Spine1=[0, 5, 4]), rod_up, {'dir': [1, -.62, .78], 'len': NL, 'normal': [0, 1, 0], 'kind': 1}),
        74: (P(FIGHT, L_UpperArm=[0, 16, -48], L_Forearm=[0, 0, -6], Spine1=[0, 5, 5]), rod_up, {'dir': [1, -.66, .7], 'len': NL, 'normal': [0, 1, 0], 'kind': 1}),
        75: (P(FIGHT, L_UpperArm=[0, 30, -38], L_Forearm=[0, 0, -30], Spine1=[0, 4, 3]), rod_up, {'dir': [.95, -.25, .35], 'len': NL, 'normal': [0, 1, 0], 'kind': 2}),
        76: (P(FIGHT, L_UpperArm=[0, 42, -28], L_Forearm=[0, 0, -48], Spine1=[0, 3, 2]), rod_up, {'dir': [.75, .15, -.3], 'len': NL, 'normal': [0, 1, 0], 'kind': 2}),
        77: (P(FIGHT, L_UpperArm=[0, 48, -22], L_Forearm=[0, 0, -62], Spine1=[0, 2, 0]), {'dir': [-.2, 1, .1], 'bend': [.6, -.2, .6], 'k': .18}, near),
        81: (P(IDLE, R_UpperArm=[0, -26, 2], R_Forearm=[0, -4, -22], L_UpperArm=[0, 46, -26], L_Forearm=[0, 0, -72]), {'dir': [-.12, 1, .4], 'bend': [0, -1, .3], 'k': .08}, low),
        85: (P(IDLE, R_UpperArm=[0, -28, 4], R_Forearm=[0, -8, -22], L_UpperArm=[0, 47, -26], L_Forearm=[0, 0, -73]), {'dir': [-.1, 1, .38], 'bend': [0, -1, .3], 'k': .07}, low),
    }
