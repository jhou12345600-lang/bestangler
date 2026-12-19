"""The five 2026-12-19 characters (官方 select.rar cards) built on Rocketbox avatars.
build(pg, cid): load the avatar into render7.html and dress it (hat, hair, garments) — every render script uses it,
so all five share the same keyframes (動作完全同步).
python3 char7.py prev CID OUT.png   -> front / back / side views + three fishing poses"""
import base64, io, json, os, sys
from PIL import Image

ROOT = '/home/claude/char3d/'
C7 = ROOT + 'c7/'

# fish logo for caps / hats (a small bass, like the cards)
LOGO_JS = """(c) => { const T = window.THREE; const cv = document.createElement('canvas'); cv.width = 256; cv.height = 110; const x = cv.getContext('2d');
  x.fillStyle = c.bg || 'rgba(0,0,0,0)'; x.fillRect(0, 0, 256, 110);
  x.fillStyle = c.fish || '#5f7a3a'; x.beginPath(); x.ellipse(118, 56, 80, 30, 0, 0, Math.PI * 2); x.fill();
  x.beginPath(); x.moveTo(190, 56); x.lineTo(240, 22); x.lineTo(232, 56); x.lineTo(240, 92); x.closePath(); x.fill();
  x.beginPath(); x.moveTo(90, 28); x.lineTo(150, 12); x.lineTo(170, 32); x.closePath(); x.fill();
  x.fillStyle = c.belly || '#c9c28a'; x.beginPath(); x.ellipse(110, 70, 62, 12, 0, 0, Math.PI * 2); x.fill();
  x.fillStyle = '#222'; x.beginPath(); x.arc(60, 48, 5, 0, Math.PI * 2); x.fill();
  x.strokeStyle = c.line || '#2f3d1c'; x.lineWidth = 5; x.beginPath(); x.ellipse(118, 56, 80, 30, 0, 0, Math.PI * 2); x.stroke();
  const t = new T.CanvasTexture(cv); t.colorSpace = T.SRGBColorSpace; return t; }"""

CHARS = {
    # 強森：棕色鱸魚棒球帽、黑髮綁小馬尾、紅格子襯衫、卡其釣魚背心、綠色露指手套、牛仔褲
    'johnson': {'model': 'rb/Delivery_Male_01/Delivery_Male_01.fbx', 'prefix': 'm112', 'tex': {'head': 'c7/johnson/head.png'},
                'steps': [
                    ('vest', {'color': '#84694a', 'pocket': '#7d6243', 'trim': 'rgba(60,40,22,.8)', 'off': 1.4}),
                    ('gloves', {'color': '#5b6b3c', 'off': .28}),
                    ('hat', {'kind': 'visor', 'color': '#7b5435', 'under': '#4d3422', 'logo': {'fish': '#5f7a3a'}, 'r': 9.8, 'reach': .9, 'dy': -9.6, 'dz': -.6, 'tilt': -4, 'logoY': 4.4, 'logoZ': 9.9, 'logoTilt': .45}),
                    ('tail', {'len': 8.5, 'r0': 1.45, 'r1': .3, 'out': 1.6, 'back': .8, 'dy': -16.2, 'dz': 1.6, 'tilt': 6, 'color': '#0f0e0d', 'hair': '#141210'}),
                ]},
    # 安東尼：黑色牛仔帽、灰白頭髮與鬍子、黑色連帽衫、米色釣魚背心
    'anthony': {'model': 'rb/Gardener_Male_01/Gardener_Male_01.fbx', 'prefix': 'm106', 'tex': {'body': 'c7/anthony/body.png', 'head': 'c7/anthony/head.png', 'opacity': 'c7/anthony/opacity.png'},
                'steps': [
                    ('vest', {'color': '#c9b48b', 'pocket': '#bfa97e', 'trim': 'rgba(95,75,45,.8)', 'off': 1.5}),
                    ('hat', {'kind': 'cowboy', 'color': '#1d1c1b', 'band': '#6a4a2c', 'dy': -7.8, 'dz': .3, 'tilt': -5, 'sw': 1.0}),
                ]},
    # 格羅麗亞：白色牛仔帽（鱸魚標誌、咖啡色帽帶）、金色及肩髮、紅橘花紋綁帶短上衣、牛仔短褲
    'giloria': {'model': 'rb/Sports_Female_01/Sports_Female_01.fbx', 'prefix': 'f021', 'tex': {'head': 'c7/giloria/head.png', 'body': 'c7/giloria/body.png'},
                'steps': [
                    ('drop', {'mat': 'head', 'where': 'p[2] < H[2] - 9.5 && p[1] > H[1] + 1'}),
                    ('dropuv', {'mat': 'body', 'box': [.27, .165, .73, .25]}),
                    ('dropcups', {'box': [.27, 0, .73, .166], 'dy': 12}),
                    ('hair', {'model': 'rb/Female_Adult_15/Female_Adult_15.fbx', 'tex': 'c7/giloria/hair.png', 'volTex': 'c7/giloria/hairvol.png', 'volBoxes': [[.33, 0, 1, .19], [.69, .19, 1, .36], [.1, .13, .33, .35]], 'cut': 20, 'scale': .97, 'noFront': 1.5}),
                    ('top', {'tex': 'floral', 'off': .5, 'hemY': 22, 'front': .6, 'back': .66, 'side': .74, 'straps': [.41, .59, .89, .11], 'strapW': .014, 'trim': 'rgba(170,40,30,.9)'}),
                    ('shorts', {'color': '#4a6f9e', 'off': .6, 'top': 12, 'leg': 15}),
                    ('shoes', {'h': 22, 'off': .7, 'color': '#7a4a28', 'sole': '#2a1a10', 'stitch': 'rgba(230,200,150,.5)', 'rough': .55}),
                    ('hat', {'kind': 'cowboy', 'color': '#efe9dc', 'band': '#6b4426', 'logo': {'fish': '#6b8a45'}, 'dy': -8.4, 'dz': .2, 'tilt': -5, 'sw': 1.0}),
                ]},
    # 張若蘭：米色鱸魚棒球帽、紅色長馬尾、黑色背心、咖啡格紋短裙、黑色露指手套
    'ruolan': {'model': 'rb/Sports_Female_01/Sports_Female_01.fbx', 'prefix': 'f021', 'tex': {'head': 'c7/ruolan/head.png', 'body': 'c7/ruolan/body.png'},
               'steps': [
                   ('dropuv', {'mat': 'body', 'box': [.27, .165, .73, .25]}),
                    ('dropcups', {'box': [.27, 0, .73, .166], 'dy': 12}),
                   ('hair', {'model': 'rb/Female_Adult_15/Female_Adult_15.fbx', 'tex': 'c7/ruolan/hair.png', 'volTex': 'c7/ruolan/hairvol.png', 'volBoxes': [[.33, 0, 1, .19], [.69, .19, 1, .36], [.1, .13, .33, .35]], 'gather': .6, 'scale': .97, 'capCut': 8.5, 'capSlope': .37, 'noFront': 1.5}),
                   ('top', {'tex': 'rib', 'color': '#18181a', 'hi': .05, 'off': .45, 'hemY': 8, 'front': .8, 'back': .8, 'side': .8, 'straps': [.37, .63, .87, .13], 'strapW': .05, 'neckY': -1, 'trim': 'rgba(10,10,12,1)'}),
                   ('skirt', {'top': 10, 'len': 25, 'flare': 9, 'pleats': 18, 'ease': 1.6, 'base': '#6d4e33',
                              'bands': [['30,22,14', .55, 20, 26], ['210,180,120', .35, 70, 6], ['30,22,14', .4, 140, 12], ['150,40,30', .25, 200, 5]]}),
                   ('gloves', {'color': '#1c1c1e', 'off': .28}),
                   ('shoes', {'h': 9, 'off': .7, 'color': '#efefec', 'sole': '#3a3a3c', 'stitch': 'rgba(60,60,70,.35)', 'rough': .7}),
                   ('crown', {'color': '#b8a37b', 'seam': 'rgba(100,82,55,.6)', 'off': 1.9, 'rim': 9.5, 'slope': .37, 'bun': True}),
                   ('hat', {'kind': 'visor', 'color': '#cdb994', 'under': '#8c7a5a', 'logo': {'fish': '#6b5a3a'}, 'r': 9.2, 'reach': .85, 'dy': -9.3, 'dz': -.4, 'tilt': -4, 'logoY': 4.6, 'logoZ': 9.6, 'logoTilt': .5}),
               ]},
    # 藤原香織：草帽（米白緞帶蝴蝶結）、棕色長髮、藍色 T 恤
    'kaori': {'model': 'rb/Female_Adult_08/Female_Adult_08.fbx', 'prefix': 'f008', 'tex': {'body': 'c7/kaori/body.png', 'head': 'c7/kaori/head.png', 'opacity': 'c7/kaori/opacity.png'},
              'steps': [
                  ('hat', {'kind': 'straw', 'ribbon': '#f3ecd8', 'dy': -7.6, 'dz': .2, 'tilt': -8, 'sw': 1.05}),
              ]},
}


def tex_url(cid, p): return p if p.startswith('c7/') or p.startswith('rb/') else p


def build(pg, cid):
    c = CHARS[cid]
    pg.evaluate('o => setup(o)', {'model': c['model'], 'prefix': c['prefix'], 'tex': c.get('tex', {})})
    pg.evaluate('O.landmarks()')
    for kind, o in c['steps']:
        STEP[kind](pg, o)
    pg.evaluate('resetPose()')


def _hairtex(pg, color, hi='255,255,255'):
    return f"O.TEX.hair({{color: '{color}', hi: '{hi}'}})"


def s_vest(pg, o):
    pg.evaluate("""o => { const L = R.L, cx = L.Spine[0], cz = L.Spine2[2];
      const ylo = L.Pelvis[1] + (o.hem ?? 7), ytop = L.Neck[1] + 1, sh = Math.abs(L.L_UpperArm[0]);
      const y0 = ylo - 4, hemV = 4 / (ytop - y0);
      O.shell({ name: 'vest', off: o.off, uv: 'cyl', cx, cz, y0, y1: ytop, mats: [/body/i, /head/i],
        keep: (p, W) => {
          if (p[1] < y0 - 2 || p[1] > ytop) return false;
          if (W(/UpperArm|Forearm|Hand|Finger/) > .3) return false;
          const ax = (Math.abs(p[0] - cx) - sh * .98) / 7.5, ay = (p[1] - (L.L_UpperArm[1] - 3)) / 12;      // round arm holes
          if (ax * ax + ay * ay < 1 || (Math.abs(p[0] - cx) > sh * .98 && p[1] > L.L_UpperArm[1] - 12)) return false;
          return true; },
        seamFront: true,
        mat: (() => { const t = O.TEX.vest(Object.assign({ hemV }, o)); t.offset.x = .5; t.wrapT = THREE.ClampToEdgeWrapping; t.needsUpdate = true;
          return new THREE.MeshStandardMaterial({ map: t, roughness: .92, side: THREE.DoubleSide, alphaTest: .5 }); })() }); }""", o)


def s_gloves(pg, o):
    pg.evaluate("""o => O.shell({ name: 'gloves', off: o.off, uv: 'orig', mats: [/body/i],
        keep: (p, W) => W(/_Hand$/) + W(/_Finger\\d$/) > .7 && W(/_Finger\\d[12]$/) < .25,
        mat: new THREE.MeshStandardMaterial({ map: O.TEX.felt({ color: o.color, n: .1 }), roughness: .85, side: THREE.DoubleSide }) })""", o)


def s_hat(pg, o):
    pg.evaluate("""o => { const S = O.landmarks && null; const lg = o.logo ? (""" + LOGO_JS + """)(o.logo) : null;
      const opts = Object.assign({}, o, { logo: lg, tex: o.kind === 'straw' ? O.TEX.straw() : O.TEX.felt({ color: o.color, n: .06, seams: o.kind === 'cap' ? 6 : 0, seam: o.seam, rep: o.kind === 'cap' ? [1, 1] : [4, 2] }) });
      O.hat(opts); }""", o)


def s_tail(pg, o):
    pg.evaluate("o => O.tail(Object.assign({}, o, { tex: O.TEX.hair({ color: o.hair || o.color }), tie: o.tie || '#111' }))", o)


def s_drop(pg, o):
    pg.evaluate("o => O.dropWhere(new RegExp(o.mat, 'i'), p => { const H = R.L.Head; return eval(o.where); })", o)


def s_dropuv(pg, o):
    pg.evaluate("o => O.dropTris(new RegExp(o.mat, 'i'), o.box)", o)


def s_dropcups(pg, o):
    # the bikini's halter ties (part of the cup island) above the bust
    pg.evaluate("""o => { const m = O.mainMesh(), UV = m.geometry.attributes.uv, rw = O.restWorld(m), y = R.L.Spine2[1] + o.dy;
      O.dropTris(/body/i, null, v => { const u = UV.getX(v), w = UV.getY(v); return u >= o.box[0] && u <= o.box[2] && w >= o.box[1] && w <= o.box[3] && rw[v * 3 + 1] > y; }); }""", o)


def s_hair(pg, o):
    pg.evaluate("o => O.hairFrom(o)", o)


def s_top(pg, o):
    """sleeveless top (tank / cami) from the torso, cut by the neckline texture"""
    pg.evaluate("""o => { const L = R.L, cx = L.Spine[0], cz = L.Spine1[2];
      const y0 = L.Pelvis[1] + o.hemY - 4, y1 = L.Neck[1] + (o.neckY ?? 2); o = Object.assign({ hemV: 4 / (y1 - y0) }, o);
      const base = o.tex === 'floral' ? O.TEX.floral({}) : O.TEX.rib({ color: o.color, hi: o.hi });
      const tex = O.TEX.cutTop(base, Object.assign({ rep: o.tex === 'floral' ? [3, 2] : [10, 3] }, o)); tex.offset.x = .5;
      O.shell({ name: 'top', off: o.off, uv: 'cyl', cx, cz, y0, y1, seamFront: false, mats: [/body/i, /head/i],
        keep: (p, W) => p[1] >= y0 - 1 && p[1] <= y1 + 1 && W(/UpperArm|Forearm|Hand|Finger/) < .35 && W(/Head/) < .2 && (o.neckY == null || W(/Neck/) < .3),
        mat: new THREE.MeshStandardMaterial({ map: tex, roughness: o.rough || .85, side: THREE.DoubleSide, alphaTest: .5 }) }); }""", o)


def s_shorts(pg, o):
    pg.evaluate("""o => { const L = R.L, cx = L.Pelvis[0], cz = L.Pelvis[2];
      const y1 = L.Pelvis[1] + o.top, y0 = L.Pelvis[1] - o.leg;
      O.shell({ name: 'shorts', off: o.off, uv: 'cyl', cx, cz, y0, y1,
        keep: (p, W) => p[1] >= y0 && p[1] <= y1 && W(/UpperArm|Forearm|Hand|Finger/) < .2,
        mat: new THREE.MeshStandardMaterial({ map: O.TEX.denim({ color: o.color, fray: true, rep: [4, 1] }), roughness: .9, side: THREE.DoubleSide }) }); }""", o)


def s_skirt(pg, o):
    pg.evaluate("""o => { const L = R.L; O.skirt({ yTop: L.Pelvis[1] + o.top, yBot: L.Pelvis[1] - o.len, flare: o.flare, pleats: o.pleats, ease: o.ease, repU: 5, repV: 1.4,
        mat: new THREE.MeshStandardMaterial({ map: O.TEX.plaid({ base: o.base, bands: o.bands, rep: [1, 1] }), roughness: .9, side: THREE.DoubleSide }) }); }""", o)


def s_crown(pg, o):
    """the crown of a cap made from the scalp itself (fits any head), with six panel seams"""
    pg.evaluate("""o => { const L = R.L, H = L.Head;
      O.shell({ name: 'crown', off: o.off, uv: 'cyl', cx: H[0], cz: H[2] + 1, y0: H[1] + o.rim - 3, y1: L.top + 1, mats: [/head/i],
        keep: p => p[1] > H[1] + o.rim + (p[2] - H[2]) * o.slope && !(o.bun && p[2] < H[2] - 9.5 && p[1] > H[1] + 1),
        mat: new THREE.MeshStandardMaterial({ map: O.TEX.felt({ color: o.color, seams: 6, seam: o.seam, n: .06 }), roughness: .9, side: THREE.DoubleSide }) }); }""", o)


def s_shoes(pg, o):
    """shoes / ankle boots made from the feet (and the lower calf for boots), with a dark sole band"""
    pg.evaluate("""o => { const L = R.L, ground = L.bot, top = ground + o.h;
      for (const side of ['L', 'R']) {
        const T = O.TEX.shoe(o);
        O.shell({ name: 'shoe' + side, off: o.off, uv: 'cyl', cx: L[side + '_Calf'][0], cz: L[side + '_Calf'][2] + 4, y0: ground, y1: top,
          keep: (p, W) => p[1] <= top && Math.sign(p[0] - L.Pelvis[0]) === (side === 'L' ? 1 : -1) && (W(new RegExp(side + '_(Foot|Toe)')) + W(new RegExp(side + '_Calf')) > .5),
          mat: new THREE.MeshStandardMaterial({ map: T, roughness: o.rough ?? .6, side: THREE.DoubleSide }) });
      } }""", o)


STEP = {'shoes': s_shoes, 'dropcups': s_dropcups, 'dropuv': s_dropuv, 'crown': s_crown, 'vest': s_vest, 'gloves': s_gloves, 'hat': s_hat, 'tail': s_tail, 'drop': s_drop, 'hair': s_hair, 'top': s_top, 'shorts': s_shorts, 'skirt': s_skirt}


def open_page(p, cid):
    from anim_boy import ARGS
    b = p.chromium.launch(args=ARGS); pg = b.new_page()
    pg.on('pageerror', lambda e: print('PAGEERR', e)); pg.on('console', lambda m: print('CONSOLE', m.text[:300]) if m.type == 'error' else None)
    pg.goto('http://localhost:8790/render7.html'); pg.wait_for_function('window.ready===true', timeout=60000)
    build(pg, cid)
    return b, pg


def preview(cid, out, poses=None):
    sys.path.insert(0, ROOT)
    from anim_boy import IDLE, GRIP, LREL, state_at
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b, pg = open_page(p, cid)
        tiles = []
        def shot(az, w=520, h=900, fov=15.5, ty=92, el=8):
            url = pg.evaluate('o => shootFix(o)', {'w': w, 'h': h, 'az': az, 'el': el, 'dist': 1000, 'fov': fov, 'ty': ty})
            return Image.open(io.BytesIO(base64.b64decode(url.split(',')[1]))).convert('RGBA')
        pg.evaluate('p => pose(p)', {**IDLE, **GRIP, **LREL})
        for az in (0, 180, 90, 225): tiles.append(shot(az))
        for n in (poses or [17, 60, 99]):
            st = state_at(n, 'C'); pg.evaluate('resetPose()'); pg.evaluate('p => pose(p)', st['pose']); pg.evaluate('o => setRod(o)', st['rod'])
            tiles.append(shot(180, 700, 1000, 22, 110, 14)); pg.evaluate('setRod(null)')
        b.close()
    W = sum(t.width for t in tiles); H = max(t.height for t in tiles)
    c = Image.new('RGB', (W, H), (70, 120, 140)); x = 0
    for t in tiles: c.paste(t, (x, 0), t); x += t.width
    c.save(out)


if __name__ == '__main__':
    if sys.argv[1] == 'prev': preview(sys.argv[2], sys.argv[3])
