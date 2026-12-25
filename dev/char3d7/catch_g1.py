"""D 方案 漁獲展示 for the girl1 girls: a played performance instead of one still.
30 frames at 12 fps, front camera fixed (same scale as the old still): 0-17 once — she brings the gripper up from the waist,
looks down at the fish, then up at the player with her own expression and gesture — then 18-29 loop (breathing, a blink).
Each frame records the gripper jaw and the feet (ground contact) in the same pixels, so the game puts her feet on the boards
and hangs the fish from the jaw with one transform.   CHAR7=<id> python3 catch_g1.py  -> out7/<id>/catch/NNNN.png + catch.json"""
import base64, io, json, os, sys, math
from playwright.sync_api import sync_playwright
from PIL import Image
import charenv, g1
from final import ARGS, GRIP, CATCH_POSE, grade
CID = charenv.CID; S = g1.STYLE[CID]
OUT = charenv.out() + 'catch/'; os.makedirs(OUT, exist_ok=True)
FW, FH = 900, 1500
CAM = {'w': FW, 'h': FH, 'az': 8, 'el': 4, 'dist': 1000, 'fov': 13.5, 'ty': 88}
N, ENTRY = 30, 18
def ss(t): t = max(0., min(1., t)); return t * t * (3 - 2 * t)
def lerp3(a, b, t): return [a[i] + (b[i] - a[i]) * t for i in range(3)]
LOW = {'R_UpperArm': [-5, -15, -18], 'R_Forearm': [0, -20, -28]}
HANG = {'L_UpperArm': [0, 30, -15], 'L_Forearm': [0, 0, -8]}
def frame(i):
    """pose, expression and extras of frame i"""
    up = ss(i / 6)                       # gripper up: 0-6
    look = ss((i - 3) / 4) * (1 - ss((i - 10) / 4))   # eyes down on the fish: 3-14
    p = {'R_UpperArm': lerp3(LOW['R_UpperArm'], CATCH_POSE['R_UpperArm'], up), 'R_Forearm': lerp3(LOW['R_Forearm'], CATCH_POSE['R_Forearm'], up), **HANG, **GRIP}
    br = math.sin(2 * math.pi * ((i - ENTRY) % 12) / 12) if i >= ENTRY else 0
    p = g1.add(p, g1.idle_body(.0, S), {'Head': [-10 * look, 4 * look, 12 * look], 'Spine2': [0, 0, -1.2 * br * S['breath']], 'Neck': [0, 0, .5 * br]})
    expr = 'relaxed' if i < 3 else 'focus' if i < 8 else 'happy'
    ik = None
    if CID == 'giloria':   # confident: the free hand goes to the hip, chin up a touch
        h = ss((i - 11) / 5); ik = ('hip', h)
        p = g1.add(p, {'Head': [0, -3 * h, -3 * h], 'Spine1': [0, -2 * h, 0]})
        if i >= ENTRY and (i - ENTRY) == 7: expr = 'blink'
    elif CID == 'ruolan':  # composed: a short nod, a restrained smile
        nod = math.sin(math.pi * max(0., min(1., (i - 12) / 5)))
        p = g1.add(p, {'Head': [0, 0, 9 * nod]})
        expr = 'relaxed' if i < 3 else 'focus' if i < 12 else 'relief' if i < 15 else 'happy'
        if i >= ENTRY and (i - ENTRY) == 5: expr = 'blink'
    elif CID == 'kaori':   # bright: lifts the fish a little higher, a quick wink at the player
        lift = ss((i - 12) / 3) * (1 - ss((i - 17) / 3) * .5)
        p = g1.add(p, {'R_UpperArm': [0, 0, -6 * lift], 'Head': [0, 6 * lift, -2 * lift], 'Spine1': [0, 2 * lift, 0]})
        if 14 <= i <= 16: expr = 'wink'
        if i >= 17: expr = 'relaxed'      # the loop: a closed smile (no mouth held open), a blink
        if i >= ENTRY and (i - ENTRY) == 8: expr = 'blink'
    else:                  # heroine: unhurried — turns a little side-on to show the fish, a soft smile
        t = ss((i - 11) / 6)
        p = g1.add(p, {'Spine1': [-7 * t, 0, 0], 'Spine2': [-3 * t, 0, 0], 'Head': [6 * t, 0, 0]})
        expr = 'relaxed' if i < 3 else 'focus' if i < 9 else 'relief' if i < 13 else 'happy'
        if i >= ENTRY and (i - ENTRY) == 6: expr = 'blink'
    return p, expr, ik
with sync_playwright() as pw:
    b = pw.chromium.launch(args=ARGS); pg = b.new_page()
    pg.goto(charenv.URL); pg.wait_for_function('window.ready===true', timeout=60000); charenv.load(pg)
    meta = {'n': N, 'entry': ENTRY, 'fps': 12, 'frames': []}
    for i in range(N):
        p, expr, ik = frame(i)
        pg.evaluate('resetPose()'); pg.evaluate('p => pose(p)', p); pg.evaluate('plant()')
        if ik and ik[1] > 0:
            hip = pg.evaluate("""() => { const v = new R.THREE.Vector3(); R.bones.L_Thigh.getWorldPosition(v); return [v.x + 9, v.y + 6, v.z + 3]; }""")
            hand0 = pg.evaluate('palm("L").toArray()')
            tgt = [hand0[k] + (hip[k] - hand0[k]) * ik[1] for k in range(3)]
            pg.evaluate('a => ikArm("L", a[0], a[1], {reg: .002})', [tgt, HANG['L_UpperArm'] + HANG['L_Forearm']])
        print(pg.evaluate('u => setFaceTex(u)', None if expr == 'relaxed' else f'girl/{CID}_tex_{expr}.png'), end=' ')
        pg.evaluate('gripInFist(.5, .2, .15)')
        url = pg.evaluate('o => shootFix(o)', CAM)
        im = grade(Image.open(io.BytesIO(base64.b64decode(url.split(',')[1]))).convert('RGBA')); im.save(OUT + f'{i:04d}.png')
        tip = pg.evaluate(f'objScreen(R.gripTip, {FW}, {FH})')
        feet = pg.evaluate(f'contactPts().map(p => ptScreen(p.toArray(), {FW}, {FH}))')
        ys = [f[1] for f in feet]; fy = max(ys)
        meta['frames'].append({'tip': [round(tip[0], 1), round(tip[1], 1)], 'feet': [round(sum(f[0] for f in feet) / len(feet), 1), round(fy, 1)], 'expr': expr})
    json.dump(meta, open(OUT + 'catch.json', 'w'), indent=0)
    print('\ncatch', CID, N, meta['frames'][0], meta['frames'][-1]); b.close()
