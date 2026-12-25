"""D 方案 turning frames for the girl1 girls: from walking side-on to standing with the rod (back view), and back.
turnL: az 80 -> 180 (the unmirrored walk = walking left), turnR: az 280 -> 180 (walking right). 6 frames each: the hips and
shoulders come round, the stride closes, the free right hand takes the rod up from along the leg. Rendered with the walk
strip's camera (scale SBW) so the first frame matches the walk and the last the standing frame.
CHAR7=<id> python3 turn_g1.py -> out7/<id>/turn.png (2 rows: L, R) + turn.json"""
import base64, io, json, math, os
from playwright.sync_api import sync_playwright
from PIL import Image
import charenv, g1
import walk2 as WK
from anim_boy import state_at
CID = charenv.CID; OUT = charenv.out()
T = 6; W, H = 640, 1000
SHOOT2 = """o => { const T = R.THREE; R.renderer.setSize(o.w, o.h, false);
  const cam = new T.PerspectiveCamera(13.5, o.w / o.h, 10, 4000); const az = o.az * Math.PI / 180, el = o.el * Math.PI / 180, d = 1000;
  const tg = new T.Vector3(R.rest.c.x, R.rest.min + R.rest.h * .5, R.rest.c.z);
  cam.position.set(tg.x + Math.sin(az) * Math.cos(el) * d, tg.y + Math.sin(el) * d, tg.z + Math.cos(az) * Math.cos(el) * d); cam.lookAt(tg); R.cam = cam;
  R.renderer.render(R.scene, cam);
  const pts = contactPts().map(p => { const v = p.clone().project(cam); return [(v.x * .5 + .5) * o.w, (-v.y * .5 + .5) * o.h]; });
  const h = R.bones.R_Hand, v = new T.Vector3(); h.getWorldPosition(v); v.project(cam);
  return { url: R.renderer.domElement.toDataURL('image/png'), feet: pts, hand: [(v.x * .5 + .5) * o.w, (-v.y * .5 + .5) * o.h] }; }"""
def ss(t): t = max(0., min(1., t)); return t * t * (3 - 2 * t)
with sync_playwright() as p:
    b = p.chromium.launch(args=WK.ARGS); pg = b.new_page()
    pg.goto(charenv.URL); pg.wait_for_function('window.ready===true', timeout=60000); charenv.load(pg)
    # the walk strip's framing (walk2 SHOOT sets R.rest on its first call, at phase 0)
    pg.evaluate('resetPose()'); pg.evaluate('p => pose(p)', WK.pose_at(0)); pg.evaluate(WK.SHOOT, {'w': W, 'h': H, 'az': 80})
    idle = state_at(1, 'H')
    rows, info = {}, {}
    for side, az0 in (('L', 80), ('R', 280)):
        frames = []
        for k in range(T):
            u = ss((k + 1) / (T + 1)) if k < T - 1 else 1.0
            wp = WK.pose_at(.5 if side == 'L' else 0)   # feet passing: the stride is closing
            bones = set(wp) | set(idle['pose'])
            ps = {bn: [wp.get(bn, [0, 0, 0])[c] * (1 - u) + idle['pose'].get(bn, [0, 0, 0])[c] * u for c in range(3)] for bn in bones}
            ps = g1.add(ps, {'Spine1': [(1 if side == 'L' else -1) * 12 * math.sin(math.pi * u), 0, 0], 'Head': [(1 if side == 'L' else -1) * 10 * math.sin(math.pi * min(1, u * 1.4)), 0, 0]})
            pg.evaluate('resetPose()'); pg.evaluate('p => pose(p)', ps); pg.evaluate('plant()')
            if u > .4:   # the rod comes up in the right hand as she squares up (held upright, never swung through)
                pg.evaluate('o => setRod(o)', dict(idle['rod']))
            else: pg.evaluate('o => setRod(o)', None)
            az = az0 + (180 - az0) * u; el = 12 + 2 * u
            r = pg.evaluate(SHOOT2, {'w': W, 'h': H, 'az': az, 'el': el})
            im = WK.grade(Image.open(io.BytesIO(base64.b64decode(r['url'].split(',')[1]))).convert('RGBA'))
            fy = max(q[1] for q in r['feet']); fx = sum(q[0] for q in r['feet']) / len(r['feet'])
            frames.append((im, fx, fy))
        pg.evaluate('o => setRod(o)', None)
        rows[side] = frames
    b.close()
allf = [f for s in rows.values() for f in s]
bb = [f[0].getchannel('A').getbbox() for f in allf]
box = (min(x[0] for x in bb) - 4, min(x[1] for x in bb) - 4, max(x[2] for x in bb) + 4, max(x[3] for x in bb) + 2)
fw, fh = box[2] - box[0], box[3] - box[1]
strip = Image.new('RGBA', (fw * T, fh * 2))
for j, side in enumerate(('L', 'R')):
    for k, (im, fx, fy) in enumerate(rows[side]): strip.paste(im.crop(box), (k * fw, j * fh))
strip.save(OUT + 'turn.png')
json.dump({'n': T, 'fw': fw, 'fh': fh, 'cx': {s: [round(f[1] - box[0], 1) for f in rows[s]] for s in rows}, 'fy': {s: [round(f[2] - box[1], 1) for f in rows[s]] for s in rows}}, open(OUT + 'turn.json', 'w'))
prev = strip.resize((strip.width // 3, strip.height // 3)); bg = Image.new('RGBA', prev.size, (90, 130, 160, 255)); bg.alpha_composite(prev); bg.save('/tmp/turn.png')
print('turn', CID, fw, fh)
