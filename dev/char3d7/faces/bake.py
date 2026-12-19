# stage 3: bake the warped art face into the head's own colour map by front projection (rest pose):
# every head texel -> its rest position -> the front camera -> warp_<cid>.png; weighted by the warp's alpha and by how much the
# surface faces the camera. The old face's normal-map relief is flattened under the new face. Optional 'shave' (beard -> skin).
# -> char3d/c7/<cid>/head_face.png, head_face_n.png
import sys, json, base64, io; sys.path.insert(0, '/home/claude/char3d')
import char7
from PIL import Image
from playwright.sync_api import sync_playwright
import os
cid = sys.argv[1]; opts = json.load(open('/home/claude/faces/opts.json')).get(cid, {})
WARP = os.environ.get('FACE_WARP', f'/home/claude/faces/warp_{cid}.png'); OUT = os.environ.get('FACE_OUT', 'head_face')
F = json.load(open(f'/home/claude/faces/front_{cid}.json')); LM = json.load(open('/home/claude/faces/lm.json'))[f'front_{cid}.png']
c = char7.CHARS[cid]; c['steps'] = []; c.pop('toon', None); c.pop('headScale', None); c['tex'] = {k: v for k, v in c['tex'].items() if k != 'headN'}
c['tex']['head'] = c['tex']['head'].replace('head_face.png', 'head.png')
if 'body' in c['tex']: c['tex']['body'] = c['tex']['body'].replace('body_face.png', 'body.png')
if c['tex'].get('body', '').endswith('johnson/body.png'): del c['tex']['body']
if opts.get('base'): c['tex']['head'] = opts['base']   # e.g. a shaved head texture
def b64(path): return 'data:image/png;base64,' + base64.b64encode(open(path, 'rb').read()).decode()
N = 1024
toW = lambda px, py: [F['cx'] + (px / N - .5) * F['S'], F['cy'] - (py / N - .5) * F['S']]
mouthY = toW(0, LM[14][1])[1]; chinY = toW(0, LM[152][1])[1]
with sync_playwright() as p:
    b, pg = char7.open_page(p, cid)
    out = pg.evaluate("""async o => {
      const img = new Image(); img.src = o.warp; await img.decode();
      const wc = document.createElement('canvas'); wc.width = img.width; wc.height = img.height; const wx = wc.getContext('2d'); wx.drawImage(img, 0, 0); const WD = wx.getImageData(0, 0, img.width, img.height).data, WN = img.width;
      resetPose(); R.model.updateMatrixWorld(true);
      const m = O.mainMesh(), g = m.geometry, rw = O.restWorld(m), UV = g.attributes.uv;
      const res = {};
      for (const which of (o.shave ? ['head', 'body'] : ['head'])) {
      const mi = m.userData.matNames.findIndex(n => new RegExp(which, 'i').test(n)), mat = m.material[mi], proj = which === 'head';
      const cv = s => { const c = document.createElement('canvas'); c.width = s.image.width; c.height = s.image.height; c.getContext('2d').drawImage(s.image, 0, 0); return c; };
      const cc = cv(mat.map), nc = cv(mat.normalMap), W = cc.width, H = cc.height;
      const cd = cc.getContext('2d').getImageData(0, 0, W, H), D = cd.data, nd = nc.getContext('2d').getImageData(0, 0, W, H), ND = nd.data;
      const idx = g.index ? g.index.array : null, groups = g.groups.length ? g.groups : [{ start: 0, count: (idx ? idx.length : g.attributes.position.count), materialIndex: 0 }];
      const vi = k => idx ? idx[k] : k; const done = new Uint8Array(W * H);
      const bones = m.skeleton.bones, SI = g.attributes.skinIndex, SWt = g.attributes.skinWeight;
      const headW = v => { let w = 0; for (let k = 0; k < 4; k++) if (/Head|Neck/.test(bones[SI.getComponent(v, k)].name)) w += SWt.getComponent(v, k); return w; };
      const sk = o.skin; let nT = 0;
      for (const gr of groups) { if (gr.materialIndex !== mi) continue;
        for (let t = gr.start; t < gr.start + gr.count; t += 3) {
          const a = vi(t), b2 = vi(t + 1), c2 = vi(t + 2);
          const P = [a, b2, c2].map(v => [rw[v * 3], rw[v * 3 + 1], rw[v * 3 + 2]]);
          const e1 = P[1].map((q, k) => q - P[0][k]), e2 = P[2].map((q, k) => q - P[0][k]);
          const nx = e1[1] * e2[2] - e1[2] * e2[1], ny = e1[2] * e2[0] - e1[0] * e2[2], nz = e1[0] * e2[1] - e1[1] * e2[0], nl = Math.hypot(nx, ny, nz) || 1;
          const facing = Math.min(1, Math.max(0, (nz / nl - .2) / .35));
          const hw = Math.min(headW(a), headW(b2), headW(c2));
          if ((facing <= 0 || !proj) && !(o.shave && hw > .3)) continue;
          const U = [a, b2, c2].map(v => [UV.getX(v) * W, (1 - UV.getY(v)) * H]);
          const den = (U[1][1] - U[2][1]) * (U[0][0] - U[2][0]) + (U[2][0] - U[1][0]) * (U[0][1] - U[2][1]); if (Math.abs(den) < 1e-9) continue;
          const x0 = Math.max(0, Math.floor(Math.min(U[0][0], U[1][0], U[2][0])) - 1), x1 = Math.min(W - 1, Math.ceil(Math.max(U[0][0], U[1][0], U[2][0])) + 1);
          const y0 = Math.max(0, Math.floor(Math.min(U[0][1], U[1][1], U[2][1])) - 1), y1 = Math.min(H - 1, Math.ceil(Math.max(U[0][1], U[1][1], U[2][1])) + 1);
          const ex = 1.5 / Math.max(4, Math.sqrt(Math.abs(den))); nT++;
          for (let py = y0; py <= y1; py++) for (let px = x0; px <= x1; px++) {
            const X = px + .5, Y = py + .5;
            const l1 = ((U[1][1] - U[2][1]) * (X - U[2][0]) + (U[2][0] - U[1][0]) * (Y - U[2][1])) / den, l2 = ((U[2][1] - U[0][1]) * (X - U[2][0]) + (U[0][0] - U[2][0]) * (Y - U[2][1])) / den, l3 = 1 - l1 - l2;
            if (l1 < -ex || l2 < -ex || l3 < -ex) continue;
            const i = py * W + px; if (done[i]) continue; done[i] = 1;
            const x = P[0][0] * l1 + P[1][0] * l2 + P[2][0] * l3, y = P[0][1] * l1 + P[1][1] * l2 + P[2][1] * l3, z = P[0][2] * l1 + P[1][2] * l2 + P[2][2] * l3;
            let r0 = D[i * 4], g0 = D[i * 4 + 1], b0 = D[i * 4 + 2];
            // beard -> skin (below the mouth, on the head / neck, darker than skin)
            if (o.shave && hw > .3 && y < o.mouthY + (o.shave.top ?? 1) && y > o.chinY - (proj ? o.shave.below : (o.shave.bodyBelow ?? 6)) && z > o.shave.z && Math.max(r0, g0, b0) - Math.min(r0, g0, b0) < (o.shave.sat ?? 60)) {
              const lum = (r0 + g0 + b0) / 3, sl = (sk[0] + sk[1] + sk[2]) / 3, k = Math.min(1, Math.max(0, (sl * .92 - lum) / (sl * .35)));
              const sh = Math.min(1.1, Math.max(.75, .8 + lum / sl * .25));
              r0 = r0 * (1 - k) + sk[0] * sh * k; g0 = g0 * (1 - k) + sk[1] * sh * k; b0 = b0 * (1 - k) + sk[2] * sh * k;
              if (proj) { ND[i * 4] = ND[i * 4] * (1 - k) + 128 * k; ND[i * 4 + 1] = ND[i * 4 + 1] * (1 - k) + 128 * k; ND[i * 4 + 2] = ND[i * 4 + 2] * (1 - k) + 255 * k; }
            }
            const sx = Math.round(((x - o.cx) / o.S + .5) * WN), sy = Math.round((.5 - (y - o.cy) / o.S) * WN);
            let wgt = 0, fr = 0, fg = 0, fb = 0;
            if (proj && sx >= 0 && sy >= 0 && sx < WN && sy < WN) { const j = (sy * WN + sx) * 4; wgt = WD[j + 3] / 255 * facing; fr = WD[j]; fg = WD[j + 1]; fb = WD[j + 2]; }
            D[i * 4] = r0 * (1 - wgt) + fr * wgt; D[i * 4 + 1] = g0 * (1 - wgt) + fg * wgt; D[i * 4 + 2] = b0 * (1 - wgt) + fb * wgt;
            const fl = wgt * (o.flat ?? .8); ND[i * 4] = ND[i * 4] * (1 - fl) + 128 * fl; ND[i * 4 + 1] = ND[i * 4 + 1] * (1 - fl) + 128 * fl; ND[i * 4 + 2] = ND[i * 4 + 2] * (1 - fl) + 255 * fl;
          }
        } }
      cc.getContext('2d').putImageData(cd, 0, 0); nc.getContext('2d').putImageData(nd, 0, 0);
      res[which] = { c: cc.toDataURL('image/png'), n: nc.toDataURL('image/png'), nT, W, H }; }
      return res; }""",
      {'warp': b64(WARP), 'cx': F['cx'], 'cy': F['cy'], 'S': F['S'], 'mouthY': mouthY, 'chinY': chinY,
       'shave': opts.get('shave'), 'skin': opts.get('skin', [200, 150, 120]), 'flat': opts.get('flat', .8)})
    b.close()
d = '/home/claude/char3d/c7/' + cid + '/'
h = out['head']
Image.open(io.BytesIO(base64.b64decode(h['c'].split(',')[1]))).convert('RGB').save(d + OUT + '.png')
Image.open(io.BytesIO(base64.b64decode(h['n'].split(',')[1]))).convert('RGB').save(d + OUT + '_n.png')
if 'body' in out: Image.open(io.BytesIO(base64.b64decode(out['body']['c'].split(',')[1]))).convert('RGB').save(d + 'body_face.png')
print(cid, 'baked', h['nT'], h['W'], h['H'], 'body' in out)
