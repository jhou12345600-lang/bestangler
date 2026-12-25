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

ARMS = "W(/UpperArm|Forearm|Hand|Finger/) < .1"
LOWER_FOREARM = "W(/Forearm/) > .3 && W(/Hand|Finger/) < .85 && Math.abs(p[0] - L.Pelvis[0]) > (Math.abs(L.L_Forearm[0]) + Math.abs(L.L_Hand[0])) / 2 - 3"
# 2026-12-20: the five use the full-body GLB models from 角色.zip (Rocketbox Bip01 rig, same rest skeleton as the FBX bases, PBR colour materials);
# they are posed by the same keyframes as the boy / girl, so every action stays in step with the game. The earlier outfit recipes stay in
# char7_anime_backup.py / char7_realistic_backup.py.
GLB_DROP = 'Fishing_rod|Spinning_reel|Reel_crank|RodGrip|RodTip'
CHARS_GLB = {cid: {'model': f'glb/{cid}.glb', 'glbScale': 100, 'drop': GLB_DROP, 'steps': []} for cid in ['johnson', 'giloria', 'anthony', 'ruolan', 'kaori']}
# skin / face / eyes / hair triangles get the Rocketbox colour+normal maps back (face = the official full-body art, projected)
_RB = {'johnson': ('Delivery_Male_01', 'm112'), 'giloria': ('Sports_Female_01', 'f021'), 'anthony': ('Gardener_Male_01', 'm106'), 'ruolan': ('Sports_Female_01', 'f021'), 'kaori': ('Female_Adult_08', 'f008')}
for _c, (_d, _p) in _RB.items():
    CHARS_GLB[_c]['skin'] = {'fbx': f'rb/{_d}/{_d}.fbx', 'body': (f'c7/{_c}/body.png' if _c != 'johnson' else f'rb/{_d}/{_p}_body_color.png'), 'bodyN': f'rb/{_d}/{_p}_body_normal.png',
                             'footBoot': {'giloria': {'y': 12, 'color': '#4a2f1d'}, 'ruolan': {'y': 12, 'color': '#121214'}}.get(_c),
                             'head': f'c7/{_c}/head_face.png', 'headN': f'c7/{_c}/head_face_n.png', 'clothTex': _c == 'johnson'}
CHARS = {
    # 強森：棕色鱸魚棒球帽、黑髮、紅格子襯衫（袖子捲起）、卡其釣魚背心、黑色露指手套、橄欖綠工作褲（側口袋）、咖啡色皮靴
    # 強森（照原版選角卡）：咖啡色棒球帽＋鱸魚徽章（取自卡片）、黑髮低馬尾、紅格子襯衫袖子捲起、白色內衣、卡其棕多口袋背心、
    # 橄欖綠露指手套＋腕帶、藍色牛仔褲；卡片看不到的靴子照全身圖（咖啡色工作靴）。動漫卡通渲染（色塊陰影＋描邊）
    'johnson': {'model': 'rb/Delivery_Male_01/Delivery_Male_01.fbx', 'prefix': 'm112', 'tex': {'head': 'c7/johnson/head_anime.png', 'headN': 'c7/johnson/head_anime_n.png'},
                'toon': {'width': .5, 'ink': '#22150e', 'steps': [.6, .82, 1]}, 'headScale': [.85, 1.0, .94],
                'steps': [
                    ('paint', {'mat': 'body', 'rules': [
                        {'where': "p[1] < L.bot + 26", 'px': "v < 95", 'hsv': {'h': 24, 's': 165, 'vmul': 1.7, 'vadd': 28}},
                        {'where': LOWER_FOREARM, 'fill': [214, 160, 124], 'noise': 4, 'flat': True},
                        {'where': f"p[1] > L.Pelvis[1] - 12 && !({LOWER_FOREARM})", 'px': "(h < 18 || h > 345) && s > 80", 'hsv': {'smul': .8, 'vmul': .78}},
                    ]}),
                    ('vest', {'color': '#7e6446', 'pocket': '#77603f', 'trim': 'rgba(55,40,22,.85)', 'off': 1.4, 'open': .006, 'vAt': .84, 'vk': .3, 'zip': True}),
                    ('gloves', {'color': '#5a5d33', 'off': .28}),
                    ('cuffs', {'off': .9, 'w': 4.5}),
                    ('fringe', {'y': 3.5, 'span': 118, 'n': 40, 'len': [3.5, 7.5], 'r': [1.1, 1.8], 'color': '#121212', 'seed': 7}),
                    ('tail', {'len': 13, 'r0': 1.7, 'r1': .35, 'out': 1.8, 'back': .8, 'dy': -16.2, 'dz': 1.6, 'tilt': 8, 'color': '#0f0e0d', 'hair': '#141210'}),
                    ('bracelet', {'sides': ['L', 'R'], 'color': '#4a4a2a', 'r': 3.3, 't': .55, 'at': .9}),
                    ('hat', {'kind': 'cap', 'color': '#7d5b3d', 'seam': '#4a3322', 'logoUrl': 'c7/johnson/badge.png', 'dy': -10.4, 'dz': -.6, 'tilt': -8, 'sw': 1.06, 'domeH': .96, 'logoOut': 1.04}),
                ]},
    # 格羅麗亞：白色牛仔帽（咖啡色帽帶、鱸魚標誌）、金色長髮、紅橘花紋綁帶短上衣、牛仔短褲、咖啡色皮帶、左大腿皮套、皮手環、咖啡色綁帶長靴
    'giloria': {'model': 'rb/Sports_Female_01/Sports_Female_01.fbx', 'prefix': 'f021', 'tex': {'head': 'c7/giloria/head_anime.png', 'headN': 'c7/giloria/head_anime_n.png', 'body': 'c7/giloria/body.png'},
                'toon': {'width': .5, 'ink': '#22150e', 'steps': [.6, .82, 1]},
                'steps': [
                    ('drop', {'mat': 'head', 'where': 'p[2] < H[2] - 9.5 && p[1] > H[1] + 1'}),
                    ('hair', {'model': 'rb/Female_Adult_15/Female_Adult_15.fbx', 'tex': 'c7/giloria/hair.png', 'volTex': 'c7/giloria/hairvol.png', 'volBoxes': [[.33, 0, 1, .19], [.69, .19, 1, .36], [.1, .13, .33, .35]], 'cut': 9, 'scale': .97, 'noFront': 1.5}),
                    ('top', {'tex': 'floral', 'off': .5, 'hemY': 22, 'front': .6, 'back': .66, 'side': .74, 'straps': [.41, .59, .89, .11], 'strapW': .014, 'trim': 'rgba(170,40,30,.9)'}),
                    ('shorts', {'color': '#34507a', 'off': .6, 'top': 12, 'leg': 15}),
                    ('belt', {'y': 9.5, 'h': 4, 'off': 1.15, 'color': '#6e4527', 'color2': '#7c5030', 'buckle': '#c2a978'}),
                    ('holster', {'side': 'L', 'down': 9, 'w': 6, 'h': 11, 'd': 3.2, 'color': '#5b3a22', 'strap': None, 'turn': .3}),
                    ('holster', {'side': 'R', 'down': 18, 'w': 5.5, 'h': 12, 'd': 3.4, 'color': '#3f2a1a', 'strap': '#33231a', 'turn': -.3, 'straps': [2.5]}),
                    ('bracelet', {'sides': ['L', 'R'], 'color': '#6b4428', 'r': 2.8, 't': .4}),
                    ('boots', {'h': 44, 'off': .85, 'color': '#7a4a28', 'color2': '#86552f', 'laces': '#3a2414', 'sole': '#2a1a10', 'smooth': {'h': 8, 'it': 200}}),
                    ('hat', {'kind': 'cowboy', 'color': '#efe9dc', 'band': '#6b4426', 'logoUrl': 'c7/giloria/badge.png', 'dy': -8.4, 'dz': .2, 'tilt': -5, 'sw': 1.0}),
                ]},
    # 安東尼：黑色牛仔帽、灰白頭髮與鬍子、黑色襯衫、米色釣魚背心、咖啡色皮帶、黑色牛仔褲、黑色皮靴
    'anthony': {'model': 'rb/Gardener_Male_01/Gardener_Male_01.fbx', 'prefix': 'm106', 'tex': {'body': 'c7/anthony/body.png', 'head': 'c7/anthony/head_anime.png', 'headN': 'c7/anthony/head_anime_n.png', 'opacity': 'c7/anthony/opacity.png'},
                'toon': {'width': .5, 'ink': '#22150e', 'steps': [.6, .82, 1]}, 'headScale': [.92, 1.0, .96],
                'steps': [
                    ('paint', {'mat': 'body', 'rules': [
                        {'where': "p[1] < L.bot + 42", 'px': "h < 45 && s > 60", 'hsv': {'s': 18, 'vmul': .42}},
                        {'where': f"p[1] < L.Pelvis[1] + 6 && p[1] > L.bot + 30 && {ARMS}", 'px': "h > 170 && h < 260", 'hsv': {'s': 20, 'vmul': .62}},
                    ]}),
                    ('hood', {'color': '#17171a', 'cord': '#cfcfcf'}),
                    ('vest', {'color': '#c9b48b', 'pocket': '#bfa97e', 'trim': 'rgba(95,75,45,.8)', 'off': 1.5}),
                    ('belt', {'y': 9, 'h': 4, 'off': 1.6, 'color': '#5a3a22', 'color2': '#664328', 'buckle': '#a8a8a0'}),
                    ('holster', {'side': 'R', 'down': 7, 'w': 5.5, 'h': 13, 'd': 3.6, 'color': '#3a2618', 'strap': None, 'turn': -.15}),
                    ('bracelet', {'sides': ['R'], 'color': '#2e2016', 'r': 3.4, 't': .9, 'at': .84}),
                    ('hat', {'kind': 'cowboy', 'color': '#1d1c1b', 'band': '#6a4a2c', 'dy': -7.8, 'dz': .3, 'tilt': -5, 'sw': 1.0}),
                ]},
    # 張若蘭：米色鱸魚棒球帽、紅色高馬尾、黑色背心、咖啡色皮帶、咖啡格紋短裙、黑色露指手套、左大腿皮套與綁帶、黑色綁帶長靴
    'ruolan': {'model': 'rb/Sports_Female_01/Sports_Female_01.fbx', 'prefix': 'f021', 'tex': {'head': 'c7/ruolan/head_anime.png', 'headN': 'c7/ruolan/head_anime_n.png', 'body': 'c7/ruolan/body.png'},
               'toon': {'width': .5, 'ink': '#22150e', 'steps': [.6, .82, 1]},
                'steps': [
                   ('top', {'tex': 'rib', 'color': '#18181a', 'hi': .05, 'off': .5, 'hemY': 8, 'front': .95, 'back': .9, 'side': .8, 'straps': [.37, .63, .87, .13], 'strapW': .05, 'neckY': -1, 'trim': 'rgba(10,10,12,1)'}),
                   ('hair', {'model': 'rb/Female_Adult_15/Female_Adult_15.fbx', 'tex': 'c7/ruolan/hair.png', 'volTex': 'c7/ruolan/hairvol.png', 'volBoxes': [[.33, 0, 1, .19], [.69, .19, 1, .36], [.1, .13, .33, .35]], 'cut': -2, 'nape': [2, -3.5], 'tuck': [9, -6.5], 'volCut': 2, 'scale': .97, 'capCut': 8.5, 'capSlope': .37, 'noFront': 1.5}),
                   ('skirt', {'top': 10, 'len': 22, 'flare': 9, 'pleats': 18, 'ease': 1.6, 'base': '#5f5236',
                              'bands': [['28,24,14', .55, 20, 26], ['200,175,120', .35, 70, 6], ['28,24,14', .4, 140, 12], ['120,60,30', .3, 200, 5]]}),
                   ('belt', {'y': 10, 'h': 3.6, 'off': 2.4, 'color': '#5f3d22', 'color2': '#6b4628', 'buckle': '#9a9a92'}),
                   ('gloves', {'color': '#1c1c1e', 'off': .28}),
                   ('holster', {'side': 'R', 'down': 28, 'w': 6.5, 'h': 11, 'd': 3.6, 'color': '#1f1f21', 'strap': '#18181a', 'turn': -.25, 'straps': [3.2, -1.2]}),
                   ('boots', {'h': 40, 'off': .85, 'color': '#1c1c1e', 'color2': '#26262a', 'laces': '#5a5a5e', 'sole': '#0e0e10', 'smooth': {'h': 8, 'it': 200}}),
                   ('crown', {'color': '#b8a37b', 'seam': 'rgba(100,82,55,.6)', 'off': 1.9, 'rim': 9.5, 'slope': .37, 'bun': True}),
                   ('hat', {'kind': 'visor', 'color': '#b8a37b', 'under': '#8c7a5a', 'logoUrl': 'c7/ruolan/badge.png', 'r': 9.2, 'reach': .85, 'dy': -9.3, 'dz': -.4, 'tilt': -4, 'logoY': 5.2, 'logoZ': 13.2, 'logoTilt': .55}),
                   ('pony', {'color': '#8e1c22', 'hi': '255,120,120', 'y': 7.5, 'z': -1.2, 'len': 56, 'r0': 3.4, 'r1': .6, 'out': .8, 'flat': 1.05, 'gap': .4}),
               ]},
    # 藤原香織：草帽（米白緞帶蝴蝶結）、棕色長髮、藍色 T 恤、咖啡色皮帶、卡其短褲、咖啡色綁帶長靴
    'kaori': {'model': 'rb/Female_Adult_08/Female_Adult_08.fbx', 'prefix': 'f008', 'tex': {'body': 'c7/kaori/body.png', 'head': 'c7/kaori/head_anime.png', 'headN': 'c7/kaori/head_anime_n.png', 'opacity': 'c7/kaori/opacity.png'},
              'toon': {'width': .5, 'ink': '#22150e', 'steps': [.6, .82, 1]},
                'steps': [
                  ('paint', {'mat': 'body', 'rules': [
                      {'where': f"p[1] > L.Pelvis[1] + 12 && p[1] < L.Neck[1] - 9 && {ARMS}", 'fill': [46, 84, 150], 'noise': 3, 'keepShade': .3, 'shadeRef': 'auto', 'blurShade': 10, 'flat': True},
                      {'where': f"p[1] < L.Pelvis[1] + 9 && p[1] >= L.Pelvis[1] - 15 && {ARMS}", 'px': "h > 170 && h < 260", 'hsv': {'h': 38, 's': 85, 'vmul': 1.05, 'vadd': 45}},
                      {'where': f"p[1] < L.Pelvis[1] - 15 && p[1] > L.bot + 24 && {ARMS}", 'fillFrom': "W(/Forearm/) > .8 && W(/Hand/) < .05", 'fillMul': .86, 'noise': 3, 'keepShade': .6, 'shadeRef': 'auto', 'blurShade': 7, 'flat': True},
                  ]}),
                  ('holster', {'side': 'R', 'down': 5, 'w': 4.5, 'h': 8, 'd': 3, 'color': '#5b3a22', 'strap': None, 'turn': -.2}),
                  ('belt', {'y': 7, 'h': 3.6, 'off': 1.2, 'color': '#6e4527', 'color2': '#7c5030', 'buckle': '#c2a978'}),
                  ('boots', {'h': 24, 'off': 1.0, 'color': '#7a4a28', 'color2': '#86552f', 'laces': '#3a2414', 'sole': '#2a1a10'}),
                  ('hat', {'kind': 'straw', 'ribbon': '#f3ecd8', 'dy': -7.6, 'dz': .2, 'tilt': -8, 'sw': 1.05}),
              ]},
}

CHARS_OUTFIT = CHARS          # the previous (rebuilt-from-Rocketbox) versions
CHARS = dict(CHARS_GLB)
# 2026-12-25 girl1.rar: the original game's girl angler model (re-rigged on Bip01 by retarget.html) for every female character
CHARS['girl3d'] = {'model': 'glb/girl3d.glb', 'glbScale': 100, 'drop': GLB_DROP, 'steps': []}

def tex_url(cid, p): return p if p.startswith('c7/') or p.startswith('rb/') else p


def build(pg, cid):
    c = CHARS[cid]
    pg.evaluate('o => setup(o)', {'model': c['model'], 'prefix': c.get('prefix'), 'tex': c.get('tex', {}), 'glbScale': c.get('glbScale'), 'drop': c.get('drop'), 'skin': c.get('skin')})
    if c.get('scale'):   # body height relative to the others, as in the official full-body art
        pg.evaluate('f => { R.model.scale.multiplyScalar(f); R.model.updateMatrixWorld(true); }', c['scale'])
    pg.evaluate('O.landmarks()')
    for kind, o in c['steps']:
        STEP[kind](pg, o)
    if c.get('headScale'):   # anime proportions: a slimmer face (everything on the head follows the bone)
        pg.evaluate('s => { R.bones.Head.scale.set(s[0], s[1], s[2]); R.model.updateMatrixWorld(true); }', c['headScale'])
    if c.get('toon'):   # the original game's anime look: flat cel tones + ink outline, no PBR relief
        pg.evaluate('o => O.toonify(o)', c['toon'])
    else:
        s_finish(pg)
    pg.evaluate('resetPose()')
    import g1
    if cid in g1.G1: g1.setup(pg, cid)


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
    if o.get('logoUrl'):   # a badge image (e.g. cut straight from the original card)
        import base64
        o = dict(o, logoData='data:image/png;base64,' + base64.b64encode(open(os.path.join(ROOT, o['logoUrl']), 'rb').read()).decode())
    pg.evaluate("""async o => { let badge = null; if (o.logoData) { const im = new Image(); im.src = o.logoData; await im.decode(); badge = new THREE.Texture(im); badge.colorSpace = THREE.SRGBColorSpace; badge.needsUpdate = true; }
      const S = O.landmarks && null; const lg = badge || (o.logo ? (""" + LOGO_JS + """)(o.logo) : null);
      const opts = Object.assign({}, o, { logo: lg, logoData: null, tex: o.kind === 'straw' ? O.TEX.straw() : O.TEX.felt({ color: o.color, n: .06, seams: o.kind === 'cap' ? 6 : 0, seam: o.seam, rep: o.kind === 'cap' ? [1, 1] : [4, 2] }) });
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
        // the back may reach up the nape (big low-poly triangles there would otherwise leave a hole); the texture's own neckline cut trims it
        keep: (p, W) => { const back = o.backUp && p[2] < L.Neck[2] - 1; return p[1] >= y0 - 1 && p[1] <= y1 + (back ? o.backUp : 1) && W(/UpperArm|Forearm|Hand|Finger/) < .35 && W(/Head/) < .2 && (o.neckY == null || back || W(/Neck/) < .3 || p[1] < y1 - 1); },
        mat: new THREE.MeshStandardMaterial({ map: tex, roughness: o.rough || .85, side: THREE.DoubleSide, alphaTest: .5 }) });
      O.fillHoles(R.extras[R.extras.length - 1], 40); }""", o)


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


def s_paint(pg, o):
    """repaint parts of the avatar's own maps; rule fields are JS source: where = '(p, W) => …', px = '(r,g,b,h,s,v) => …'"""
    pg.evaluate("""o => O.paint(new RegExp(o.mat, 'i'), o.rules.map(r => Object.assign({}, r, {
        where: new Function('p', 'W', 'L', 'return ' + r.where),
        px: r.px ? new Function('r', 'g', 'b', 'h', 's', 'v', 'return ' + r.px) : null,
        fillFrom: r.fillFrom ? new Function('p', 'W', 'L', 'return ' + r.fillFrom) : null })))""", o)


def s_belt(pg, o):
    pg.evaluate("""o => { const L = R.L, y0 = L.Pelvis[1] + o.y, y1 = y0 + o.h, cx = L.Pelvis[0], cz = L.Pelvis[2];
      const t = O.TEX.leather({ color: o.color, color2: o.color2, stitch: 'rgba(240,210,160,.45)', buckle: o.buckle || '#b8a170', loops: 6 }); t.wrapT = THREE.ClampToEdgeWrapping;
      O.shell({ name: 'belt', off: o.off, uv: 'cyl', cx, cz, y0, y1, mats: [/body/i],
        keep: (p, W) => p[1] >= y0 - .5 && p[1] <= y1 + .5 && W(/UpperArm|Forearm|Hand|Finger/) < .1,
        mat: new THREE.MeshStandardMaterial({ map: t, bumpMap: t, bumpScale: 1.2, roughness: .55, side: THREE.DoubleSide }) }); }""", o)


def s_boots(pg, o):
    """lace-up boots from the sole to just under the knee"""
    pg.evaluate("""o => { const L = R.L, ground = L.bot, top = ground + o.h;
      for (const side of ['L', 'R']) {
        // the shaft's top edge is cut by the texture (a clean level line), not by the leg's big triangles
        const ext = 8, frac = o.h / (o.h + ext), lt = O.TEX.leather({ color: o.color, color2: o.color2, laces: o.laces, sole: o.sole, stitch: 'rgba(240,210,160,.3)' });
        const t = O.TEX.cutTop(lt, { front: frac, back: frac, side: frac, rep: [1, 1], trim: 'rgba(30,18,10,.55)' }); t.wrapT = THREE.ClampToEdgeWrapping; t.offset.x = 0;
        const sideOK = p => Math.sign(p[0] - L.Pelvis[0]) === (side === 'L' ? 1 : -1);
        O.shell({ name: 'boot' + side, off: o.smooth ? (p => p[1] < ground + o.smooth.h ? o.off + .8 : o.off) : o.off, uv: 'cyl', cx: L[side + '_Calf'][0], cz: L[side + '_Calf'][2] + 2, y0: ground, y1: top + ext,
          keep: (p, W) => p[1] <= top && sideOK(p) && W(/UpperArm|Forearm|Hand|Finger/) < .1 && (W(new RegExp(side + '_(Foot|Toe|Calf)')) > .45),
          loose: 1, hard: (p, W) => p[1] <= top + ext && sideOK(p) && W(/UpperArm|Forearm|Hand|Finger/) < .1 && W(new RegExp(side + '_(Foot|Toe|Calf|Thigh)')) > .6,
          mat: new THREE.MeshStandardMaterial({ map: t, bumpMap: t, bumpScale: 1.4, roughness: o.rough ?? .5, side: THREE.DoubleSide, alphaTest: .5 }) });
        // bare-foot avatars: melt the toes into one boot toe-cap (shrink-free smoothing of the foot only)
        if (o.smooth) O.smoothShell(R.extras[R.extras.length - 1], p => p[1] < ground + o.smooth.h, o.smooth.it || 24);
      } }""", o)


def s_holster(pg, o):
    """a leather pouch on a thigh strap"""
    pg.evaluate("""o => { const L = R.L, side = o.side, cx = L[side + '_Thigh'][0], cz = L[side + '_Thigh'][2], y = L.Pelvis[1] - o.down;
      const ang = (side === 'L' ? 1 : -1) * Math.PI / 2 + (o.turn || 0);
      const p = O.surfaceAt(y, ang, cx, cz, O.legFilter(side));
      const grp = new THREE.Group(); const lt = O.TEX.leather({ color: o.color, stitch: 'rgba(240,210,160,.4)' });
      const M = c => new THREE.MeshStandardMaterial({ map: lt, color: c || 0xffffff, bumpMap: lt, bumpScale: 1, roughness: .55 });
      const box = new THREE.Mesh(new THREE.BoxGeometry(o.w, o.h, o.d), M()); grp.add(box);
      const flap = new THREE.Mesh(new THREE.BoxGeometry(o.w + .4, o.h * .35, o.d + .4), M(0xcccccc)); flap.position.y = o.h * .33; grp.add(flap);
      const snap = new THREE.Mesh(new THREE.CylinderGeometry(.45, .45, .3, 12), new THREE.MeshStandardMaterial({ color: 0xc9b07a, metalness: .7, roughness: .3 })); snap.rotation.x = Math.PI / 2; snap.position.set(0, o.h * .2, o.d / 2 + .3); grp.add(snap);
      grp.traverse(m => { if (m.isMesh) { m.castShadow = m.receiveShadow = true; } });
      const out = new THREE.Vector3(Math.sin(ang), 0, Math.cos(ang));
      grp.lookAt(out); const pos = new THREE.Vector3(...p).addScaledVector(out, o.d / 2 + .6);
      O.attachBone(side + '_Thigh', grp, pos.toArray(), [grp.rotation.x, grp.rotation.y, grp.rotation.z]);
      if (o.strap) {   // the strap round the thigh, just above and below the pouch
        const t = O.TEX.leather({ color: o.strap, stitch: 'rgba(200,200,200,.25)' }); const sm = new THREE.MeshStandardMaterial({ map: t, color: 0xdddddd, roughness: .5, side: THREE.DoubleSide });
        for (const dy of o.straps || [o.h * .3, -o.h * .3]) O.band(side + '_Thigh', O.legFilter(side), cx, cz, y + dy, 2.2, .35, sm);
      } }""", o)


def s_bracelet(pg, o):
    pg.evaluate("""o => { for (const side of o.sides) {
      const fa = R.bones[side + '_Forearm'], hd = R.bones[side + '_Hand']; resetPose(); R.model.updateMatrixWorld(true);
      const a = new THREE.Vector3(), b = new THREE.Vector3(); fa.getWorldPosition(a); hd.getWorldPosition(b);
      const p = a.clone().lerp(b, o.at || .88), dir = b.clone().sub(a).normalize();
      const ring = new THREE.Mesh(new THREE.TorusGeometry(o.r || 2.9, o.t || .35, 8, 28), new THREE.MeshStandardMaterial({ color: o.color, roughness: .45, metalness: o.metal || 0 }));
      ring.quaternion.setFromUnitVectors(new THREE.Vector3(0, 0, 1), dir); ring.castShadow = true;
      O.attachBone(side + '_Forearm', ring, p.toArray(), [ring.rotation.x, ring.rotation.y, ring.rotation.z]);
    } }""", o)


def s_pony(pg, o):
    pg.evaluate("""o => { const L = R.L, H = L.Head, t = O.TEX.hair({ color: o.color, hi: o.hi }); t.repeat.set(2, 1);
      O.ponytail({ y0: H[1] + o.y, z0: (R.skull ? R.skull.d0 : H[2] - 10) + o.z, len: o.len, r0: o.r0, r1: o.r1, out: o.out, flat: o.flat, gap: o.gap,
        mat: new THREE.MeshStandardMaterial({ map: t, bumpMap: t, bumpScale: 1, roughness: .55, side: THREE.DoubleSide }) }); }""", o)


def s_pockets(pg, o):
    """cargo pockets on the outer thighs (patches of the leg surface, pushed out)"""
    pg.evaluate("""o => { const L = R.L;
      for (const side of ['L', 'R']) {
        const cx = L[side + '_Thigh'][0], cz = L[side + '_Thigh'][2], y1 = L.Pelvis[1] - o.top, y0 = y1 - o.h, sg = side === 'L' ? 1 : -1;
        const t = O.TEX.vest({ color: o.color, pocket: o.color, trim: 'rgba(40,35,20,.6)', hemV: -1, open: -1 });
        O.shell({ name: 'pocket' + side, off: o.off, uv: 'planar', cx, cz, y0, y1,
          keep: (p, W) => p[1] >= y0 && p[1] <= y1 && W(new RegExp(side + '_Thigh')) > .5 && (p[0] - cx) * sg > o.side,
          mat: new THREE.MeshStandardMaterial({ map: O.TEX.felt({ color: o.color, n: .08, seams: 0 }), roughness: .9, side: THREE.DoubleSide }) });
      } }""", o)


def s_finish(pg, o=None):
    """fabric relief on every added garment (bump from its own texture)"""
    pg.evaluate("""() => { for (const e of R.extras) e.traverse(m => { const ms = m.material ? (Array.isArray(m.material) ? m.material : [m.material]) : [];
      for (const mt of ms) if (mt.map && mt.map.isCanvasTexture && !mt.bumpMap && !mt.transparent) { mt.bumpMap = mt.map; mt.bumpScale = .8; mt.needsUpdate = true; } }); }""")


def s_cuffs(pg, o):
    """rolled-up shirt sleeves: a plaid band round each forearm where the skin starts"""
    pg.evaluate("""o => { const L = R.L;
      for (const side of ['L', 'R']) {
        const mid = (Math.abs(L[side + '_Forearm'][0]) + Math.abs(L[side + '_Hand'][0])) / 2 - 3, a = mid - o.w, cx = L[side + '_Forearm'][0], cz = L[side + '_Forearm'][2];
        const t = O.TEX.plaid({ base: '#c4262a', bands: [['20,10,10', .75, 0, 34], ['20,10,10', .55, 120, 16], ['255,255,255', .18, 60, 4]], rep: [3, 1] });
        O.shell({ name: 'cuff' + side, off: o.off, uv: 'planar', cx, cz, y0: L.Pelvis[1], y1: L.Neck[1],
          keep: (p, W) => { const d = Math.abs(p[0] - L.Pelvis[0]); return d >= a && d <= mid + .5 && W(/Forearm/) > .3 && Math.sign(p[0]) === (side === 'L' ? 1 : -1); },
          mat: new THREE.MeshStandardMaterial({ map: t, roughness: .85, side: THREE.DoubleSide }) });
      } }""", o)


def s_fringe(pg, o):
    """shaggy hair showing under a cap: tapered clumps round the back and sides of the head, from the cap's rim down"""
    pg.evaluate("""o => { resetPose(); R.model.updateMatrixWorld(true);
      const m = O.mainMesh(), rw = O.restWorld(m), L = R.L, H = L.Head, yr = H[1] + o.y;
      const bones = m.skeleton.bones, SI = m.geometry.attributes.skinIndex, SW = m.geometry.attributes.skinWeight;
      const isHead = i => { let w = 0; for (let k = 0; k < 4; k++) if (/Head/.test(bones[SI.getComponent(i, k)].name)) w += SW.getComponent(i, k); return w > .5; };
      let rnd = o.seed || 1; const R0 = () => { rnd = (rnd * 16807) % 2147483647; return rnd / 2147483647; };
      const t = O.TEX.hair({ color: o.color, hi: '90,90,95' });
      const mat = new THREE.MeshStandardMaterial({ map: t, color: 0xffffff, roughness: .6, side: THREE.DoubleSide });
      for (let k = 0; k < o.n; k++) {
        const a = (-1 + 2 * k / (o.n - 1)) * o.span * Math.PI / 180 + (R0() - .5) * .08, d = [Math.sin(a), 0, -Math.cos(a)];
        const yy = yr + (Math.abs(a) > 1.6 ? 1.5 : 0) + (R0() - .5) * 1.2;
        let best = 0; for (let i = 0; i < rw.length / 3; i++) { if (Math.abs(rw[i * 3 + 1] - yy) > 2 || !isHead(i)) continue;
          const px = rw[i * 3] - H[0], pz = rw[i * 3 + 2] - H[2], al = px * d[0] + pz * d[2], pp = Math.abs(px * d[2] - pz * d[0]); if (al > 0 && pp < 2.5) best = Math.max(best, al); }
        if (!best) continue;
        const len = o.len[0] + R0() * (o.len[1] - o.len[0]) * (Math.abs(a) < 1.2 ? 1 : .7), r = o.r[0] + R0() * (o.r[1] - o.r[0]);
        const g = new THREE.ConeGeometry(r, len, 6, 3, true); g.rotateX(Math.PI); g.translate(0, -len / 2, 0); g.scale(1.9, 1, .55);
        const ob = Math.abs(a) > 1.3 ? .15 : .4; const tip = new THREE.Vector3(d[0] * (ob + R0() * .15), -1, d[2] * (ob + R0() * .15)).normalize();
        const msh = new THREE.Mesh(g, mat); msh.castShadow = true;
        const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, -1, 0), tip);
        const yaw = new THREE.Quaternion().setFromAxisAngle(tip, -a); q.premultiply(yaw); msh.quaternion.copy(q);
        const pos = [H[0] + d[0] * (best - .2), yy, H[2] + d[2] * (best - .2)];
        O.attachBone('Head', msh, pos, [msh.rotation.x, msh.rotation.y, msh.rotation.z]);
      } }""", o)


def s_hood(pg, o):
    """a hoodie's hood lying bunched behind the neck, and its two drawstrings at the front"""
    pg.evaluate("""o => { const L = R.L, N = L.Neck, S2 = L.Spine2; resetPose(); R.model.updateMatrixWorld(true);
      const m = O.mainMesh(), rw = O.restWorld(m); let zb = 1e9, zf = -1e9, xw = 0;
      for (let i = 0; i < rw.length; i += 3) if (Math.abs(rw[i + 1] - (N[1] - 3)) < 2.5 && Math.abs(rw[i]) < 9) { zb = Math.min(zb, rw[i + 2]); zf = Math.max(zf, rw[i + 2]); xw = Math.max(xw, Math.abs(rw[i])); }
      const mat = new THREE.MeshStandardMaterial({ map: O.TEX.felt({ color: o.color, n: .08 }), roughness: .9, side: THREE.DoubleSide });
      const g = new THREE.TorusGeometry(xw + 1.2, 2.6, 10, 28, Math.PI * 1.15); g.rotateX(Math.PI / 2); g.rotateY(Math.PI + Math.PI * .075 * 2); g.scale(1, .8, 1);
      const hood = new THREE.Mesh(g, mat); hood.castShadow = true;
      O.attachBone('Spine2', hood, [N[0], N[1] - 3.5, (zb + zf) / 2 - .5]);
      const cm = new THREE.MeshStandardMaterial({ color: o.cord, roughness: .6 });
      for (const sx of [-2.2, 2.2]) { const c = new THREE.Mesh(new THREE.CylinderGeometry(.25, .25, 12, 6), cm); c.castShadow = true;
        O.attachBone('Spine2', c, [N[0] + sx, N[1] - 10, zf + 1.2]); const tip = new THREE.Mesh(new THREE.CylinderGeometry(.4, .4, 1.4, 6), cm); O.attachBone('Spine2', tip, [N[0] + sx, N[1] - 16.5, zf + 1.3]); }
    }""", o)


STEP = {'hood': s_hood, 'fringe': s_fringe, 'cuffs': s_cuffs, 'paint': s_paint, 'belt': s_belt, 'boots': s_boots, 'holster': s_holster, 'bracelet': s_bracelet, 'pony': s_pony, 'pockets': s_pockets, 'finish': s_finish, 'shoes': s_shoes, 'dropcups': s_dropcups, 'dropuv': s_dropuv, 'crown': s_crown, 'vest': s_vest, 'gloves': s_gloves, 'hat': s_hat, 'tail': s_tail, 'drop': s_drop, 'hair': s_hair, 'top': s_top, 'shorts': s_shorts, 'skirt': s_skirt}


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

# 2026-12-25 girl1.rar: the girls on the original game's girl angler body (girl1, re-rigged on Bip01), each dressed after her own
# select card (女主角: the original art) — dress.html (hat / hair / belt / skirt from her GLB) + work/dress/paint.py, face.py
for _c in ('giloria', 'ruolan', 'kaori', 'heroine'):
    CHARS[_c] = {'model': f'glb/{_c}_g1.glb', 'glbScale': 100, 'drop': GLB_DROP, 'steps': []}
