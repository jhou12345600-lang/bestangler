// Outfit builder for the five 2026-12-19 characters (官方 select.rar cards) on Rocketbox avatars.
// Everything is built on the avatar's own skeleton, so it moves with every pose of the shared keyframes:
//   shell()  – a garment made from a band of the body's own triangles pushed out along their normals (vest, tank, shorts…)
//   skirt()  – a flared tube skinned to the pelvis and thighs
//   hat()    – rigid lathe hats on the head bone (cap, cowboy, straw sun hat)
//   tail()   – a rigid tapered ponytail on the head bone
//   hairFrom() – transplant another avatar's hair cards (re-skinned by bone name), optional gather into a ponytail / cut
//   dropTris() – remove triangles (e.g. a painted bun) by material + UV box
import * as THREE from 'three';
const R = new Proxy({}, { get: (_, k) => window.R[k], set: (_, k, v) => { window.R[k] = v; return true; } });
const nm = n => n.replace('mixamorig', '').replace(/^Bip01[ _]/, '');

export function mainMesh() { let m = null; R.model.traverse(o => { if (o.isSkinnedMesh && !o.userData.extra && (!m || o.geometry.attributes.position.count > m.geometry.attributes.position.count)) m = o; }); return m; }

function ensureIndex(g) {
  if (!g.index) { const n = g.attributes.position.count, a = new Uint32Array(n); for (let i = 0; i < n; i++) a[i] = i; g.setIndex(new THREE.BufferAttribute(a, 1)); }
  return g.index.array;
}
// material index of each triangle
function triMats(g) {
  const idx = ensureIndex(g), nt = idx.length / 3, out = new Int16Array(nt).fill(0);
  for (const gr of (g.groups.length ? g.groups : [{ start: 0, count: idx.length, materialIndex: 0 }]))
    for (let t = gr.start / 3; t < (gr.start + gr.count) / 3; t++) out[t] = gr.materialIndex;
  return out;
}
function matIndexByName(mesh, re) {
  const ms = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
  const names = mesh.userData.matNames || ms.map(m => m.name);
  return names.map((n, i) => re.test(n) ? i : -1).filter(i => i >= 0);
}
// rest (bind) pose world positions of all vertices
export function restWorld(mesh) {
  if (mesh.userData.rest) return mesh.userData.rest;
  window.resetPose(); R.model.updateMatrixWorld(true);
  const n = mesh.geometry.attributes.position.count, out = new Float32Array(n * 3), v = new THREE.Vector3();
  for (let i = 0; i < n; i++) { mesh.getVertexPosition(i, v); v.applyMatrix4(mesh.matrixWorld); out[i * 3] = v.x; out[i * 3 + 1] = v.y; out[i * 3 + 2] = v.z; }
  return (mesh.userData.rest = out);
}
export function boneIndex(mesh) {
  if (mesh.userData.bi) return mesh.userData.bi;
  const m = {}; mesh.skeleton.bones.forEach((b, i) => m[nm(b.name)] = i); return (mesh.userData.bi = m);
}
// summed skin weight of vertex i on bones whose short name matches re
function wOn(mesh, i, re) {
  const si = mesh.geometry.attributes.skinIndex, sw = mesh.geometry.attributes.skinWeight, bones = mesh.skeleton.bones; let s = 0;
  for (let k = 0; k < 4; k++) { const w = sw.getComponent(i, k); if (w > 0 && re.test(nm(bones[si.getComponent(i, k)].name))) s += w; }
  return s;
}
export function bonePos(name) { const v = new THREE.Vector3(); R.bones[name].getWorldPosition(v); return v; }

// body landmarks in the rest pose (cm, world): used to place every garment
export function landmarks() {
  window.resetPose(); R.model.updateMatrixWorld(true);
  const L = {}; for (const b of ['Pelvis', 'Spine', 'Spine1', 'Spine2', 'Neck', 'Head', 'L_UpperArm', 'R_UpperArm', 'L_Forearm', 'R_Forearm', 'L_Hand', 'R_Hand', 'L_Thigh', 'R_Thigh', 'L_Calf', 'R_Calf', 'L_Foot', 'R_Foot', 'L_Clavicle', 'R_Clavicle']) if (R.bones[b]) L[b] = bonePos(b).toArray();
  const mesh = mainMesh(), rw = restWorld(mesh); let top = -1e9, bot = 1e9;
  for (let i = 1; i < rw.length; i += 3) { top = Math.max(top, rw[i]); bot = Math.min(bot, rw[i]); }
  L.top = top; L.bot = bot; R.L = L; return L;
}

// --------------------------------------------------------------- canvas textures
function canvasTex(w, h, draw, rep = [1, 1]) {
  const c = document.createElement('canvas'); c.width = w; c.height = h; const x = c.getContext('2d'); draw(x, w, h);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(rep[0], rep[1]); t.anisotropy = 8; return t;
}
const rnd = (a, b) => a + Math.random() * (b - a);
function noise(x, w, h, n, a, light = '255,255,255', dark = '0,0,0', s = 2) { for (let i = 0; i < n; i++) { x.fillStyle = `rgba(${Math.random() < .5 ? light : dark},${Math.random() * a})`; x.fillRect(Math.random() * w, Math.random() * h, s, s); } }
export const TEX = {
  // canvas (fishing vest): u = around the body (0 = back centre), v = up the torso
  vest: (o) => canvasTex(1024, 512, (x, w, h) => {
    x.fillStyle = o.color; x.fillRect(0, 0, w, h); noise(x, w, h, 26000, .07);
    x.strokeStyle = 'rgba(0,0,0,.10)'; for (let i = 0; i < w; i += 3) { x.beginPath(); x.moveTo(i, 0); x.lineTo(i, h); x.stroke(); }
    const pk = (cx, cy, pw, ph) => {   // a flap pocket
      x.fillStyle = o.pocket || o.color; x.fillRect(cx - pw / 2, cy - ph / 2, pw, ph);
      x.strokeStyle = 'rgba(30,20,10,.55)'; x.lineWidth = 3; x.strokeRect(cx - pw / 2, cy - ph / 2, pw, ph);
      x.setLineDash([6, 5]); x.strokeStyle = 'rgba(255,240,210,.35)'; x.lineWidth = 2; x.strokeRect(cx - pw / 2 + 6, cy - ph / 2 + 6, pw - 12, ph - 12); x.setLineDash([]);
      x.fillStyle = 'rgba(0,0,0,.18)'; x.fillRect(cx - pw / 2, cy - ph / 2, pw, ph * .3);
      x.strokeStyle = 'rgba(30,20,10,.5)'; x.lineWidth = 2; x.beginPath(); x.moveTo(cx - pw / 2, cy - ph / 2 + ph * .3); x.lineTo(cx + pw / 2, cy - ph / 2 + ph * .3); x.stroke();
    };
    // front panels (u ≈ .25–.45 and .55–.75), big pockets low, small ones on the chest
    for (const c of [.36, .64]) { pk(c * w, h * .74, 150, 120); pk(c * w, h * .36, 110, 90); }
    // back: a yoke seam and a big rear pocket
    x.strokeStyle = 'rgba(30,20,10,.4)'; x.lineWidth = 3; x.beginPath(); x.moveTo(0, h * .3); x.lineTo(w * .2, h * .3); x.moveTo(w * .8, h * .3); x.lineTo(w, h * .3); x.stroke();
    // binding on the hem
    const hemY = h * (1 - (o.hemV ?? .06));
    x.fillStyle = o.trim || 'rgba(60,40,20,.6)'; x.fillRect(0, hemY - 16, w, 16);
    // cut-outs (alpha): below the hem, and the open front widening into a V at the neck; binding along the opening
    x.globalCompositeOperation = 'destination-out'; x.fillRect(0, hemY, w, h - hemY);
    x.beginPath(); for (let yy = 0; yy <= h; yy += 4) { const v = 1 - yy / h, a = (o.open ?? .035) + Math.max(0, v - (o.vAt ?? .74)) * (o.vk ?? .42); x.lineTo(w * (.5 - a), yy); }
    for (let yy = h; yy >= 0; yy -= 4) { const v = 1 - yy / h, a = (o.open ?? .035) + Math.max(0, v - (o.vAt ?? .74)) * (o.vk ?? .42); x.lineTo(w * (.5 + a), yy); } x.closePath(); x.fill();
    x.globalCompositeOperation = 'source-over'; if (o.zip) { x.fillStyle = 'rgba(35,25,15,.9)'; x.fillRect(w * .5 - 5, 0, 10, hemY); x.fillStyle = 'rgba(160,150,130,.8)'; for (let yy = 4; yy < hemY; yy += 10) x.fillRect(w * .5 - 3, yy, 6, 4); } x.strokeStyle = o.trim || 'rgba(60,40,20,.6)'; x.lineWidth = 12;
    for (const sg of [-1, 1]) { x.beginPath(); for (let yy = 0; yy <= hemY; yy += 4) { const v = 1 - yy / h, a = (o.open ?? .035) + Math.max(0, v - (o.vAt ?? .74)) * (o.vk ?? .42); x.lineTo(w * (.5 + sg * (a + .006)), yy); } x.stroke(); }
  }),
  plaid: (o) => canvasTex(512, 512, (x, w, h) => {
    x.fillStyle = o.base; x.fillRect(0, 0, w, h);
    const band = (c, a, pos, sz, vert) => { x.fillStyle = `rgba(${c},${a})`; if (vert) x.fillRect(pos, 0, sz, h); else x.fillRect(0, pos, w, sz); };
    for (const [c, a, p, s] of o.bands) { for (let k = 0; k < 2; k++) { band(c, a, p + k * 256, s, true); band(c, a, p + k * 256, s, false); } }
    noise(x, w, h, 12000, .06);
  }, o.rep || [6, 4]),
  rib: (o) => canvasTex(256, 256, (x, w, h) => {   // a ribbed knit (tank top)
    x.fillStyle = o.color; x.fillRect(0, 0, w, h);
    for (let i = 0; i < w; i += 4) { x.fillStyle = `rgba(255,255,255,${o.hi || .05})`; x.fillRect(i, 0, 1.5, h); }
    noise(x, w, h, 4000, .05);
  }, [10, 3]),
  denim: (o) => canvasTex(512, 512, (x, w, h) => {
    x.fillStyle = o.color || '#3d5f8c'; x.fillRect(0, 0, w, h);
    for (let i = -h; i < w; i += 3) { x.strokeStyle = `rgba(255,255,255,${rnd(.02, .08)})`; x.beginPath(); x.moveTo(i, 0); x.lineTo(i + h, h); x.stroke(); }
    noise(x, w, h, 20000, .08);
    if (o.fray) { for (let i = 0; i < 260; i++) { x.strokeStyle = `rgba(235,235,225,${rnd(.4, .9)})`; x.lineWidth = rnd(1, 2.4); const px = Math.random() * w; x.beginPath(); x.moveTo(px, 0); x.lineTo(px + rnd(-3, 3), rnd(8, 30)); x.stroke(); } }
  }, o.rep || [3, 1]),
  floral: (o) => canvasTex(512, 512, (x, w, h) => {   // the red-orange floral print of 格羅麗亞's top
    const g = x.createLinearGradient(0, 0, w, h); g.addColorStop(0, '#c4281f'); g.addColorStop(.5, '#d4342a'); g.addColorStop(1, '#b8241c'); x.fillStyle = g; x.fillRect(0, 0, w, h);
    const flower = (cx, cy, r, col) => { x.fillStyle = col; for (let k = 0; k < 5; k++) { const a = k / 5 * Math.PI * 2; x.beginPath(); x.ellipse(cx + Math.cos(a) * r * .55, cy + Math.sin(a) * r * .55, r * .45, r * .25, a, 0, Math.PI * 2); x.fill(); } x.fillStyle = '#ffd27a'; x.beginPath(); x.arc(cx, cy, r * .2, 0, Math.PI * 2); x.fill(); };
    for (let i = 0; i < 46; i++) flower(Math.random() * w, Math.random() * h, rnd(14, 30), ['rgba(240,150,90,.85)', 'rgba(120,20,20,.7)', 'rgba(250,215,170,.8)', 'rgba(230,90,60,.7)'][i % 4]);
    noise(x, w, h, 6000, .06);
  }, [3, 2]),
  // a sleeveless top on cyl uv (u: 0 = back centre, .5 = front; v: 0 = hem, 1 = neck): cut away above the neckline except two straps
  cutTop: (base, o) => { const src = base.image, c = document.createElement('canvas'); c.width = src.width; c.height = src.height; const x = c.getContext('2d');
    x.drawImage(src, 0, 0); const w = c.width, h = c.height;
    // the base canvas is a tile: repeat it to fill (repeat handled here because the cut is in garment space)
    const rx = o.rep ? o.rep[0] : 1, ry = o.rep ? o.rep[1] : 1;
    if (rx > 1 || ry > 1) { const t = document.createElement('canvas'); t.width = w; t.height = h; const tx = t.getContext('2d'); for (let i = 0; i < rx; i++) for (let j = 0; j < ry; j++) tx.drawImage(src, i * w / rx, j * h / ry, w / rx, h / ry); x.clearRect(0, 0, w, h); x.drawImage(t, 0, 0); }
    x.globalCompositeOperation = 'destination-out';
    const lineAt = u => { const fr = Math.cos((u - .5) * Math.PI * 2);   // 1 at the front, -1 at the back
      return fr > 0 ? (o.front ?? .62) + (1 - fr) * ((o.side ?? .9) - (o.front ?? .62)) : (o.back ?? .7) + (1 + fr) * ((o.side ?? .9) - (o.back ?? .7)); };
    const strap = u => (o.straps || []).some(su => Math.abs(((u - su + 1.5) % 1) - .5) < (o.strapW || .025));
    for (let px = 0; px < w; px++) { const u = px / w; if (strap(u)) continue; const v = lineAt(u); x.fillRect(px, 0, 1, (1 - v) * h); }
    if (o.hemV) x.fillRect(0, h * (1 - o.hemV), w, h * o.hemV + 1);
    x.globalCompositeOperation = 'source-over';
    if (o.trim) { x.fillStyle = o.trim; for (let px = 0; px < w; px++) { const u = px / w; if (strap(u)) continue; const v = lineAt(u); x.fillRect(px, (1 - v) * h, 1, 5); } }
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = THREE.RepeatWrapping; t.wrapT = THREE.ClampToEdgeWrapping; t.anisotropy = 8; return t; },
  // leather (belts, holsters, boots): o.color, o.buckle (belt buckle at the front, u .5), o.laces (boot laces at the front)
  leather: (o) => canvasTex(1024, 256, (x, w, h) => {
    const g = x.createLinearGradient(0, 0, 0, h); g.addColorStop(0, o.color); g.addColorStop(.5, o.color2 || o.color); g.addColorStop(1, o.color); x.fillStyle = g; x.fillRect(0, 0, w, h);
    noise(x, w, h, 26000, .09); noise(x, w, h, 900, .18, '255,230,200', '0,0,0', 4);
    if (o.stitch) { x.strokeStyle = o.stitch; x.setLineDash([6, 5]); x.lineWidth = 2; for (const yy of [h * .14, h * .86]) { x.beginPath(); x.moveTo(0, yy); x.lineTo(w, yy); x.stroke(); } x.setLineDash([]); }
    if (o.loops) for (let k = 0; k < o.loops; k++) { const px = (k + .5) / o.loops * w; x.fillStyle = 'rgba(0,0,0,.25)'; x.fillRect(px - 9, 0, 18, h); }
    if (o.buckle) { const px = w * .5; x.fillStyle = o.buckle; x.fillRect(px - 34, h * .08, 68, h * .84); x.fillStyle = o.color; x.fillRect(px - 22, h * .26, 44, h * .48); x.fillStyle = 'rgba(255,255,255,.45)'; x.fillRect(px - 34, h * .08, 68, 6); x.fillStyle = o.buckle; x.fillRect(px - 3, h * .2, 6, h * .6); }
    if (o.laces) { const px = w * .5; x.strokeStyle = o.laces; x.lineWidth = 5; for (let yy = h * .08; yy < h * .86; yy += h * .09) { x.beginPath(); x.moveTo(px - 30, yy); x.lineTo(px + 30, yy + h * .07); x.moveTo(px + 30, yy); x.lineTo(px - 30, yy + h * .07); x.stroke(); }
      x.fillStyle = 'rgba(0,0,0,.35)'; for (let yy = h * .08; yy < h * .9; yy += h * .09) for (const sx of [-34, 34]) { x.beginPath(); x.arc(px + sx, yy, 4, 0, Math.PI * 2); x.fill(); } }
    if (o.sole) { x.fillStyle = o.sole; x.fillRect(0, h - h * .07, w, h * .07); }
  }),
  shoe: (o) => canvasTex(512, 256, (x, w, h) => {   // v: 0 = sole … 1 = top of the shoe
    x.fillStyle = o.color; x.fillRect(0, 0, w, h); noise(x, w, h, 9000, .08);
    x.fillStyle = o.sole; x.fillRect(0, h - h * .1, w, h * .1);
    x.strokeStyle = o.stitch || 'rgba(255,255,255,.3)'; x.setLineDash([4, 4]); x.lineWidth = 2; x.beginPath(); x.moveTo(0, h * .86); x.lineTo(w, h * .86); x.stroke(); x.setLineDash([]);
    x.fillStyle = 'rgba(0,0,0,.25)'; x.fillRect(0, 0, w, 6);
  }),
  straw: () => canvasTex(512, 512, (x, w, h) => {
    x.fillStyle = '#d9b77a'; x.fillRect(0, 0, w, h);
    for (let y = 0; y < h; y += 6) for (let xx = 0; xx < w; xx += 12) { x.fillStyle = `rgba(${(y / 6 + xx / 12) % 2 ? '255,240,200' : '120,85,35'},${rnd(.12, .28)})`; x.fillRect(xx, y, 11, 5); }
    noise(x, w, h, 9000, .1, '255,245,215', '90,60,20');
  }, [8, 2]),
  felt: (o) => canvasTex(512, 256, (x, w, h) => { x.fillStyle = o.color; x.fillRect(0, 0, w, h); noise(x, w, h, 18000, o.n || .07);
    if (o.seams) { x.strokeStyle = o.seam || 'rgba(40,25,10,.55)'; x.lineWidth = 3; for (let k = 0; k < o.seams; k++) { const px = k / o.seams * w; x.beginPath(); x.moveTo(px, 0); x.lineTo(px, h); x.stroke(); }
      x.setLineDash([5, 4]); x.strokeStyle = 'rgba(255,240,215,.22)'; x.lineWidth = 1.5; for (let k = 0; k < o.seams; k++) { for (const d of [-5, 5]) { const px = k / o.seams * w + d; x.beginPath(); x.moveTo(px, 0); x.lineTo(px, h); x.stroke(); } } x.setLineDash([]); } }, o.rep || [1, 1]),
  hair: (o) => canvasTex(128, 512, (x, w, h) => {
    x.fillStyle = o.color; x.fillRect(0, 0, w, h);
    for (let i = 0; i < 380; i++) { x.strokeStyle = `rgba(${Math.random() < .5 ? o.hi || '255,255,255' : '0,0,0'},${rnd(.05, .22)})`; x.lineWidth = rnd(.6, 1.8); const px = Math.random() * w; x.beginPath(); x.moveTo(px, 0); x.bezierCurveTo(px + rnd(-6, 6), h * .3, px + rnd(-6, 6), h * .7, px + rnd(-4, 4), h); x.stroke(); }
  }, [3, 1]),
};

// --------------------------------------------------------------- garments from the body's own triangles
// o.keep(p, wOn, i): vertex predicate (p = rest world [x,y,z]); a triangle is kept when all three vertices pass.
// o.off: push-out distance (cm); o.mat: material; o.uv: 'cyl' (around the body, measured from the back centre) or 'orig'
export function shell(o) {
  const mesh = mainMesh(), g = mesh.geometry, idx = ensureIndex(g), tm = triMats(g), rw = restWorld(mesh);
  const mats = o.mats ? o.mats.flatMap(r => matIndexByName(mesh, r)) : matIndexByName(mesh, /body/i);
  const W = (i, re) => wOn(mesh, i, re);
  const pass = new Int8Array(g.attributes.position.count).fill(-1);
  const ok = i => { if (pass[i] < 0) pass[i] = o.keep([rw[i * 3], rw[i * 3 + 1], rw[i * 3 + 2]], re => wOn(mesh, i, re), i) ? 1 : 0; return pass[i] === 1; };
  const tris = [];
  for (let t = 0; t < idx.length / 3; t++) { if (!mats.includes(tm[t])) continue; const a = idx[t * 3], b = idx[t * 3 + 1], c = idx[t * 3 + 2]; if (o.loose ? (ok(a) + ok(b) + ok(c) >= o.loose && o.hard([rw[a * 3], rw[a * 3 + 1], rw[a * 3 + 2]], re => wOn(mesh, a, re)) && o.hard([rw[b * 3], rw[b * 3 + 1], rw[b * 3 + 2]], re => wOn(mesh, b, re)) && o.hard([rw[c * 3], rw[c * 3 + 1], rw[c * 3 + 2]], re => wOn(mesh, c, re))) : (ok(a) && ok(b) && ok(c))) tris.push(a, b, c); }
  // compact vertices
  const map = new Map(), verts = []; for (const v of tris) if (!map.has(v)) { map.set(v, verts.length); verts.push(v); }
  const ng = new THREE.BufferGeometry(), P = g.attributes.position, N = g.attributes.normal, UV = g.attributes.uv, SI = g.attributes.skinIndex, SW = g.attributes.skinWeight;
  const pos = new Float32Array(verts.length * 3), nor = new Float32Array(verts.length * 3), uv = new Float32Array(verts.length * 2), si = new Float32Array(verts.length * 4), sw = new Float32Array(verts.length * 4);
  const cx = o.cx ?? R.L.Spine[0], cz = o.cz ?? R.L.Spine[2], y0 = o.y0 ?? R.L.Pelvis[1], y1 = o.y1 ?? R.L.Neck[1];
  verts.forEach((v, k) => {
    const off = typeof o.off === 'function' ? o.off([rw[v * 3], rw[v * 3 + 1], rw[v * 3 + 2]]) : o.off;
    for (let d = 0; d < 3; d++) { pos[k * 3 + d] = P.getComponent(v, d) + N.getComponent(v, d) * off; nor[k * 3 + d] = N.getComponent(v, d); }
    if (o.uv === 'cyl') {
      const px = rw[v * 3] - cx, pz = rw[v * 3 + 2] - cz;
      uv[k * 2] = (Math.atan2(px, -pz) / (2 * Math.PI) + 1 + (o.seamFront ? .5 : 0)) % 1; uv[k * 2 + 1] = (rw[v * 3 + 1] - y0) / (y1 - y0);
    } else if (o.uv === 'planar') { uv[k * 2] = (rw[v * 3] - cx) / 40 + .5; uv[k * 2 + 1] = (rw[v * 3 + 1] - y0) / (y1 - y0); }
    else { uv[k * 2] = UV.getX(v); uv[k * 2 + 1] = UV.getY(v); }
    for (let d = 0; d < 4; d++) { si[k * 4 + d] = SI.getComponent(v, d); sw[k * 4 + d] = SW.getComponent(v, d); }
  });
  ng.setAttribute('position', new THREE.BufferAttribute(pos, 3)); ng.setAttribute('normal', new THREE.BufferAttribute(nor, 3)); ng.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  ng.setAttribute('skinIndex', new THREE.BufferAttribute(si, 4)); ng.setAttribute('skinWeight', new THREE.BufferAttribute(sw, 4));
  // triangles across the u seam: give their low-u corners a copy at u + 1 (the textures repeat in u)
  let ix = tris.map(v => map.get(v)), P2 = pos, N2 = nor, U2 = uv, SI2 = si, SW2 = sw;
  if (o.uv === 'cyl') {
    const extra = [], dup = new Map();
    for (let t = 0; t < ix.length; t += 3) {
      const us = [0, 1, 2].map(j => uv[ix[t + j] * 2]); if (Math.max(...us) - Math.min(...us) < .5) continue;
      for (let j = 0; j < 3; j++) { const k = ix[t + j]; if (uv[k * 2] >= .5) continue; if (!dup.has(k)) { dup.set(k, verts.length + extra.length); extra.push(k); } ix[t + j] = dup.get(k); }
    }
    if (extra.length) {
      const n0 = verts.length, n = n0 + extra.length;
      const grow = (a, d) => { const b = new Float32Array(n * d); b.set(a); extra.forEach((k, e) => { for (let q = 0; q < d; q++) b[(n0 + e) * d + q] = a[k * d + q]; }); return b; };
      P2 = grow(pos, 3); N2 = grow(nor, 3); U2 = grow(uv, 2); SI2 = grow(si, 4); SW2 = grow(sw, 4);
      extra.forEach((k, e) => { U2[(n0 + e) * 2] += 1; });
      ng.setAttribute('position', new THREE.BufferAttribute(P2, 3)); ng.setAttribute('normal', new THREE.BufferAttribute(N2, 3)); ng.setAttribute('uv', new THREE.BufferAttribute(U2, 2));
      ng.setAttribute('skinIndex', new THREE.BufferAttribute(SI2, 4)); ng.setAttribute('skinWeight', new THREE.BufferAttribute(SW2, 4));
    }
  }
  ng.setIndex(ix);
  return addSkinned(ng, o.mat, o.name);
}
function addSkinned(geo, mat, name) {
  const mesh = mainMesh();
  const sm = new THREE.SkinnedMesh(geo, mat); sm.name = name || 'extra'; sm.userData.extra = true; sm.castShadow = sm.receiveShadow = true; sm.frustumCulled = false;
  mesh.parent.add(sm); sm.position.copy(mesh.position); sm.quaternion.copy(mesh.quaternion); sm.scale.copy(mesh.scale);
  sm.bind(mesh.skeleton, mesh.bindMatrix); R.extras.push(sm); return sm;
}

// --------------------------------------------------------------- skirt: rings from the waist down, skinned to pelvis + thighs
export function skirt(o) {
  const mesh = mainMesh(), bi = boneIndex(mesh), L = R.L, rw = restWorld(mesh);
  const yTop = o.yTop, yBot = o.yBot, RS = 48, RH = 14;
  // the body's radius around the hips at each height (from the rest vertices), so the skirt sits on the hips
  const cx = L.Pelvis[0], cz = L.Pelvis[2];
  const trunk = new Uint8Array(rw.length / 3); for (let i = 0; i < trunk.length; i++) trunk[i] = wOn(mesh, i, /UpperArm|Forearm|Hand|Finger/) < .05 ? 1 : 0;
  const radAt = (y, a) => {
    let best = 0; const dx = Math.sin(a), dz = Math.cos(a);
    for (let i = 0; i < rw.length; i += 3) {
      if (!trunk[i / 3] || Math.abs(rw[i + 1] - y) > 1.6) continue; const px = rw[i] - cx, pz = rw[i + 2] - cz, along = px * dx + pz * dz, perp = Math.abs(px * dz - pz * dx);
      if (along > 0 && perp < 5) best = Math.max(best, along);
    }
    return best;
  };
  const pos = [], si = [], sw = [], uv = [], ix = [];
  const inv = new THREE.Matrix4().copy(mesh.matrixWorld).invert();
  const lt = bi['L_Thigh'], rt = bi['R_Thigh'], pv = bi['Pelvis'];
  const r0 = []; for (let j = 0; j < RS; j++) r0.push(radAt(yTop, j / RS * Math.PI * 2) + (o.ease || .6));
  for (let k = 0; k <= RH; k++) {
    const t = k / RH, y = yTop + (yBot - yTop) * t;
    for (let j = 0; j <= RS; j++) {
      const a = j / RS * Math.PI * 2, jj = j % RS;
      const pleat = o.pleats ? Math.max(0, Math.cos(a * o.pleats)) * .6 * t : 0;
      const r = Math.max(r0[jj] + (o.flare || 6) * Math.pow(t, 1.15), radAt(Math.min(y, yTop - 2), a) + 2.2 + (o.flare || 6) * .35 * t) + pleat;
      const v = new THREE.Vector3(cx + Math.sin(a) * r, y, cz + Math.cos(a) * r).applyMatrix4(inv);
      pos.push(v.x, v.y, v.z);
      // weights: the top ring follows the pelvis; lower down, the side over each leg follows that thigh
      const side = Math.sin(a);   // +x = the character's left
      const wl = Math.max(0, side) * t * .85, wr = Math.max(0, -side) * t * .85, front = Math.max(0, Math.cos(a)) * t * .25;
      const wLeg = Math.min(.85, wl + front * .5), wReg = Math.min(.85, wr + front * .5), wp = Math.max(.15, 1 - wLeg - wReg);
      const s = wp + wLeg + wReg; si.push(pv, lt, rt, 0); sw.push(wp / s, wLeg / s, wReg / s, 0);
      uv.push(j / RS * (o.repU || 6), t * (o.repV || 1.2));
    }
  }
  for (let k = 0; k < RH; k++) for (let j = 0; j < RS; j++) { const a = k * (RS + 1) + j, b = a + 1, c = a + RS + 1, d = c + 1; ix.push(a, c, b, b, c, d); }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setAttribute('skinIndex', new THREE.Uint16BufferAttribute(si, 4)); g.setAttribute('skinWeight', new THREE.Float32BufferAttribute(sw, 4));
  g.setIndex(ix); g.computeVertexNormals();
  return addSkinned(g, o.mat, 'skirt');
}

// --------------------------------------------------------------- rigid head attachments
function skull() {
  const mesh = mainMesh(), rw = restWorld(mesh); let top = -1e9;
  for (let i = 1; i < rw.length; i += 3) top = Math.max(top, rw[i]);
  const pts = []; for (let i = 0; i < rw.length; i += 3) if (rw[i + 1] > top - 14) pts.push([rw[i], rw[i + 1], rw[i + 2]]);
  const c = [pts.reduce((a, p) => a + p[0], 0) / pts.length, top, pts.reduce((a, p) => a + p[2], 0) / pts.length];
  // skull half-width / depth at 6 cm under the top
  let w = 0, dmin = 1e9, dmax = -1e9; for (const p of pts) if (p[1] < top - 4 && p[1] > top - 9) { w = Math.max(w, Math.abs(p[0] - c[0])); dmin = Math.min(dmin, p[2]); dmax = Math.max(dmax, p[2]); }
  return { c, w, d0: dmin, d1: dmax };
}
function attachHead(obj, pos) {
  window.resetPose(); R.model.updateMatrixWorld(true);
  obj.position.set(pos[0], pos[1], pos[2]); R.model.add(obj); R.model.updateMatrixWorld(true); R.bones.Head.attach(obj); R.extras.push(obj); return obj;
}
const lathe = (pts, seg = 64) => new THREE.LatheGeometry(pts.map(([x, y]) => new THREE.Vector2(x, y)), seg);
export function hat(o) {
  const S = skull(); R.skull = S;
  const s = o.scale || Math.max(.85, S.w / 9.2) * (o.sw || 1), grp = new THREE.Group(); grp.name = 'hat';
  const M = (map, color, rough = .9) => new THREE.MeshStandardMaterial({ map, color: map ? 0xffffff : color, roughness: rough, side: THREE.DoubleSide });
  if (o.kind === 'cowboy') {
    // pinched crown + brim curled up at the sides (built flat, the sides then bent up)
    const crown = lathe([[0, 14.6], [5.5, 14.2], [8.4, 12.8], [9.6, 7], [10.2, 1.2], [10.4, 0]].map(([x, y]) => [x * s, y * s]));
    const cm = M(o.tex, o.color); const cr = new THREE.Mesh(crown, cm); cr.scale.set(1, 1, 1.12); grp.add(cr);
    // the crease along the top
    const cpos = crown.attributes.position; for (let i = 0; i < cpos.count; i++) { const x = cpos.getX(i), y = cpos.getY(i), z = cpos.getZ(i); if (y > 10 * s) cpos.setY(i, y - Math.max(0, 1 - Math.abs(x) / (4 * s)) * (y - 10 * s) * .55); } crown.computeVertexNormals();
    const brim = new THREE.RingGeometry(9.9 * s, 19 * s, 72, 4); brim.rotateX(-Math.PI / 2);
    const bp = brim.attributes.position; for (let i = 0; i < bp.count; i++) { const x = bp.getX(i), z = bp.getZ(i), r = Math.hypot(x, z), side = Math.abs(x) / Math.max(r, 1e-3); const out = Math.max(0, (r - 12 * s) / (7 * s)); bp.setY(i, (Math.pow(side, 2.2) * (o.curl ?? 4.2) * out * out - (1 - side) * .8 * out) * s); bp.setZ(i, z * 1.08); }
    brim.computeVertexNormals(); grp.add(new THREE.Mesh(brim, M(o.tex, o.color)));
    const band = new THREE.Mesh(new THREE.CylinderGeometry(10.25 * s, 10.45 * s, 2.2 * s, 64, 1, true), M(null, o.band || '#5a3b22', .7)); band.scale.set(1, 1, 1.12); band.position.y = 1.4 * s; grp.add(band);
  } else if (o.kind === 'cap') {
    // baseball cap: a dome with six panel seams, a button, and a visor at the front (+z); an opening at the back for a ponytail
    const dome = new THREE.SphereGeometry(10.2 * s, 64, 24, 0, Math.PI * 2, 0, Math.PI * .5); dome.scale(1, o.domeH || .78, 1.12);
    const dm = new THREE.Mesh(dome, M(o.tex, o.color)); grp.add(dm);
    const btn = new THREE.Mesh(new THREE.SphereGeometry(.9 * s, 12, 8), M(null, o.seam || '#3c2a18')); btn.position.y = 10.1 * (o.domeH || .78) * s; grp.add(btn);
    const visor = new THREE.CylinderGeometry(10.6 * s, 10.6 * s, .5 * s, 40, 1, false, -Math.PI * .38, Math.PI * .76);
    const vp = visor.attributes.position; for (let i = 0; i < vp.count; i++) { const x = vp.getX(i), z = vp.getZ(i); const r = Math.max(1e-3, Math.hypot(x, z)); const k = 1 + 0.75 * Math.max(0, z / r); vp.setX(i, x * (1 + .05)); vp.setZ(i, z * k * 1.12); vp.setY(i, vp.getY(i) - Math.max(0, z) / (10.6 * s) * 1.6 * s); }
    visor.computeVertexNormals(); const vm = new THREE.Mesh(visor, M(o.tex, o.visor || o.color)); vm.position.y = .2 * s; grp.add(vm);
    if (o.logo) { const lg = new THREE.Mesh(new THREE.PlaneGeometry(6 * s, 2.6 * s), new THREE.MeshStandardMaterial({ map: o.logo, transparent: true, roughness: .8 })); lg.position.set(0, 4.8 * s * (o.domeH || .78) / .78, 10.6 * s * (o.logoOut || 1)); lg.rotation.x = -.42; grp.add(lg); }
  } else if (o.kind === 'visor') {
    // only the bill of a cap (the crown is the avatar's own knit cap, repainted): a stiff curved bill at the forehead
    const bill = new THREE.CylinderGeometry(o.r || 9.6, o.r || 9.6, .55, 48, 1, false, -Math.PI * .36, Math.PI * .72);
    const vp = bill.attributes.position; for (let i = 0; i < vp.count; i++) { const x = vp.getX(i), z = vp.getZ(i); const r = Math.max(1e-3, Math.hypot(x, z)); const k = 1 + (o.reach || .85) * Math.max(0, z / r); vp.setZ(i, z * k); vp.setY(i, vp.getY(i) - Math.max(0, z) / (o.r || 9.6) * (o.droop || 1.3)); }
    bill.computeVertexNormals(); const bm = new THREE.Mesh(bill, M(o.tex, o.visor || o.color)); grp.add(bm);
    // under-side a little darker
    const under = new THREE.Mesh(bill.clone(), M(null, o.under || '#4a3322')); under.position.y = -.3; grp.add(under);
    if (o.logo) { const lg = new THREE.Mesh(new THREE.PlaneGeometry(5.2, 2.3), new THREE.MeshStandardMaterial({ map: o.logo, transparent: true, roughness: .8, polygonOffset: true, polygonOffsetFactor: -2 })); lg.position.set(0, (o.logoY || 4.2), (o.logoZ || 9.4)); lg.rotation.x = -(o.logoTilt || .3); grp.add(lg); }
  } else if (o.kind === 'straw') {
    // sun hat: low round crown, a wide soft brim drooping a little, a cream ribbon with a bow on the left side
    const crown = lathe([[0, 9.2], [5, 9], [8.6, 8], [9.8, 4], [10.4, 0]].map(([x, y]) => [x * s, y * s]));
    grp.add(new THREE.Mesh(crown, M(o.tex)));
    const brim = new THREE.RingGeometry(10.1 * s, 24 * s, 80, 5); brim.rotateX(-Math.PI / 2);
    const bp = brim.attributes.position; for (let i = 0; i < bp.count; i++) { const x = bp.getX(i), z = bp.getZ(i), r = Math.hypot(x, z), out = Math.max(0, (r - 11 * s) / (13 * s)); bp.setY(i, (-2.6 * out * out + Math.sin(Math.atan2(z, x) * 3) * .5 * out) * s); bp.setZ(i, z * 1.06); }
    brim.computeVertexNormals(); grp.add(new THREE.Mesh(brim, M(o.tex)));
    const rib = new THREE.Mesh(new THREE.CylinderGeometry(9.95 * s, 10.3 * s, 2.6 * s, 64, 1, true), M(null, o.ribbon || '#f2ead4', .7)); rib.position.y = 1.6 * s; rib.scale.z = 1.06; grp.add(rib);
    const bow = new THREE.Group(); const bm = M(null, o.ribbon || '#f2ead4', .7);
    for (const sg of [-1, 1]) { const lp = new THREE.Mesh(new THREE.SphereGeometry(2.4 * s, 16, 10), bm); lp.scale.set(1.3, .8, .35); lp.position.set(sg * 2.6 * s, 0, 0); bow.add(lp); const tl = new THREE.Mesh(new THREE.BoxGeometry(1.4 * s, 6 * s, .25 * s), bm); tl.position.set(sg * 1.4 * s, -3.6 * s, 0); tl.rotation.z = sg * .3; bow.add(tl); }
    bow.add(new THREE.Mesh(new THREE.SphereGeometry(1.1 * s, 10, 8), bm));
    bow.position.set(10.3 * s, 1.8 * s, 1.5 * s); bow.rotation.y = Math.PI / 2 - .2; grp.add(bow);
  }
  if (o.kind !== 'straw' && o.logo && o.kind === 'cowboy') { const lg = new THREE.Mesh(new THREE.PlaneGeometry(6 * s, 2.6 * s), new THREE.MeshStandardMaterial({ map: o.logo, transparent: true, roughness: .8 })); lg.position.set(0, 9.5 * s, 9.4 * s * 1.12); lg.rotation.x = -.18; grp.add(lg); }
  grp.traverse(m => { if (m.isMesh) { m.castShadow = true; m.receiveShadow = true; } });
  grp.rotation.set((o.tilt || 0) * Math.PI / 180, 0, (o.roll || 0) * Math.PI / 180);
  return attachHead(grp, [S.c[0] + (o.dx || 0), S.c[1] + (o.dy || 0), (S.d0 + S.d1) / 2 + (o.dz || 0)]);
}
// a tapered tube hanging from a point on the back of the head (ponytail)
export function tail(o) {
  const S = R.skull || skull();
  const pts = []; const N = 12;
  for (let i = 0; i <= N; i++) { const t = i / N; pts.push(new THREE.Vector3(Math.sin(t * 2.2) * (o.sway || .4), -t * o.len, -Math.sin(t * Math.PI * .5) * (o.out || 3) - t * (o.back || 1))); }
  const curve = new THREE.CatmullRomCurve3(pts), TS = 24, RS = 14;
  const geo = new THREE.TubeGeometry(curve, TS, 1, RS, false);
  const p = geo.attributes.position;
  for (let i = 0; i < p.count; i++) {
    const u = Math.floor(i / (RS + 1)) / TS, c = curve.getPointAt(u);
    const r = (o.r0 || 2) * Math.pow(1 - u, .8) + (o.r1 || .3) * u + (u < .12 ? (.12 - u) * 6 : 0) * .4;   // a little fuller where it is tied
    const dx = p.getX(i) - c.x, dy = p.getY(i) - c.y, dz = p.getZ(i) - c.z;
    p.setXYZ(i, c.x + dx * r * 1.25, c.y + dy * r, c.z + dz * r);
  }
  geo.computeVertexNormals();
  const m = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ map: o.tex, color: o.tex ? 0xffffff : o.color, roughness: .8 }));
  const grp = new THREE.Group(); grp.add(m);
  if (o.tie) { const t = new THREE.Mesh(new THREE.TorusGeometry((o.r0 || 2) * 1.05, .4, 8, 20), new THREE.MeshStandardMaterial({ color: o.tie, roughness: .6 })); t.rotation.x = Math.PI / 2; t.position.set(0, -.8, -.15); grp.add(t); }
  grp.rotation.x = (o.tilt || 0) * Math.PI / 180;
  return attachHead(grp, [S.c[0] + (o.dx || 0), S.c[1] + (o.dy || -12), S.d0 + (o.dz || 1)]);
}

// --------------------------------------------------------------- triangles off (by material + UV box)
export function dropWhere(matRe, pred) {
  const mesh = mainMesh(), rw = restWorld(mesh);
  return dropTris(matRe, null, v => pred([rw[v * 3], rw[v * 3 + 1], rw[v * 3 + 2]]));
}
export function dropTris(matRe, uvBox, vpred) {
  const mesh = mainMesh(), g = mesh.geometry, idx = ensureIndex(g), tm = triMats(g), UV = g.attributes.uv, mats = matIndexByName(mesh, matRe);
  const inBox = vpred || (v => { const u = UV.getX(v), w = UV.getY(v); return u >= uvBox[0] && u <= uvBox[2] && w >= uvBox[1] && w <= uvBox[3]; });
  const keep = [], groups = []; let cur = -1, start = 0;
  // keep order by material so groups stay contiguous
  const order = []; for (let t = 0; t < idx.length / 3; t++) order.push(t); order.sort((a, b) => tm[a] - tm[b]);
  for (const t of order) {
    const a = idx[t * 3], b = idx[t * 3 + 1], c = idx[t * 3 + 2];
    if (mats.includes(tm[t]) && inBox(a) && inBox(b) && inBox(c)) continue;
    if (tm[t] !== cur) { if (cur >= 0) groups.push({ start, count: keep.length - start, materialIndex: cur }); cur = tm[t]; start = keep.length; }
    keep.push(a, b, c);
  }
  if (cur >= 0) groups.push({ start, count: keep.length - start, materialIndex: cur });
  g.setIndex(keep); g.clearGroups(); for (const gr of groups) g.addGroup(gr.start, gr.count, gr.materialIndex);
}

// --------------------------------------------------------------- hair from another avatar
// donor hair cards (opacity material) placed around this head: matched at the Head bone, scaled by skull width,
// re-skinned by bone name. o.cut: drop cards below this height under the head bone (cm); o.gather: pull the hair under
// the back of the head together into a ponytail (0..1)
export async function hairFrom(o) {
  const { FBXLoader } = await import('three/addons/loaders/FBXLoader.js');
  const d = await new FBXLoader().loadAsync(o.model);
  let dm = null; d.traverse(x => { if (x.isSkinnedMesh && (!dm || x.geometry.attributes.position.count > dm.geometry.attributes.position.count)) dm = x; });
  R.scene.add(d); d.updateMatrixWorld(true);
  const dmats = (Array.isArray(dm.material) ? dm.material : [dm.material]).map(m => m.name);
  const hm = dmats.map((n, i) => /opacity|hair/i.test(n) ? i : -1).filter(i => i >= 0);
  const dg = dm.geometry, didx = ensureIndex(dg), dtm = triMats(dg);
  const dHead = new THREE.Vector3(); let dHeadBone = null; dm.skeleton.bones.forEach(b => { if (nm(b.name) === 'Head') dHeadBone = b; }); dHeadBone.getWorldPosition(dHead);
  const mesh = mainMesh(); window.resetPose(); R.model.updateMatrixWorld(true);
  const rHead = bonePos('Head'), bi = boneIndex(mesh), inv = new THREE.Matrix4().copy(mesh.matrixWorld).invert();
  const s = o.scale || 1, v = new THREE.Vector3();
  const headM = dmats.map((n, i) => /head/i.test(n) ? i : -1).filter(i => i >= 0), DUV = dg.attributes.uv;
  const inVol = v => { const u = DUV.getX(v), w = DUV.getY(v); return (o.volBoxes || []).some(b => u >= b[0] && u <= b[2] && w >= b[1] && w <= b[3]); };
  const tris = [], vol = [];
  for (let t = 0; t < didx.length / 3; t++) {
    const a = didx[t * 3], b = didx[t * 3 + 1], c = didx[t * 3 + 2];
    if (hm.includes(dtm[t])) tris.push(a, b, c);
    else if (headM.includes(dtm[t]) && inVol(a) && inVol(b) && inVol(c)) vol.push(a, b, c);
  }
  const nCards = tris.length; tris.push(...vol);
  const volV = new Set(vol);
  const map = new Map(), verts = []; for (const x of tris) if (!map.has(x)) { map.set(x, verts.length); verts.push(x); }
  const pos = [], uv = [], si = [], sw = [], keepV = [];
  const SI = dg.attributes.skinIndex, SW = dg.attributes.skinWeight, UV = dg.attributes.uv;
  for (const x of verts) {
    dm.getVertexPosition(x, v); v.applyMatrix4(dm.matrixWorld);
    let rel = v.clone().sub(dHead).multiplyScalar(s);
    if (o.gather && rel.y < -2) {   // gather toward the back centre line below the back of the head
      const k = Math.min(1, (-2 - rel.y) / 14) * o.gather; rel.x *= 1 - .78 * k; rel.z = rel.z * (1 - .5 * k) + (-8 * s) * .5 * k;
    }
    if (o.lift) rel.y += o.lift;
    keepV.push((o.cut == null || rel.y > -o.cut) && (o.capCut == null || rel.y < o.capCut + rel.z * (o.capSlope || .35)) && !(o.noFront && rel.y < -5 && rel.z > -o.noFront) && !(o.tuck && rel.y < o.tuck[0] && rel.z > o.tuck[1]) && !(o.nape && rel.y < o.nape[0] && rel.z < o.nape[1]) && !(o.volCut != null && volV.has(x) && rel.y < -o.volCut));
    const w = rel.add(rHead).add(new THREE.Vector3(o.dx || 0, o.dy || 0, o.dz || 0)).applyMatrix4(inv);
    pos.push(w.x, w.y, w.z); uv.push(UV.getX(x), UV.getY(x));
    const ids = [], ws = []; for (let k = 0; k < 4; k++) { const ww = SW.getComponent(x, k); if (ww <= 0) continue; const name = nm(dm.skeleton.bones[SI.getComponent(x, k)].name); const j = bi[name] ?? bi['Head']; ids.push(j); ws.push(ww); }
    while (ids.length < 4) { ids.push(0); ws.push(0); } const sum = ws.reduce((a, b) => a + b, 0) || 1;
    si.push(...ids.slice(0, 4)); sw.push(...ws.slice(0, 4).map(q => q / sum));
  }
  const ix = [], ixv = []; for (let t = 0; t < tris.length; t += 3) { const a = map.get(tris[t]), b = map.get(tris[t + 1]), c = map.get(tris[t + 2]); if (keepV[a] && keepV[b] && keepV[c]) (t < nCards ? ix : ixv).push(a, b, c); }
  R.scene.remove(d);
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setAttribute('skinIndex', new THREE.Uint16BufferAttribute(si, 4)); g.setAttribute('skinWeight', new THREE.Float32BufferAttribute(sw, 4));
  g.setIndex(ixv.concat(ix)); g.clearGroups(); g.addGroup(0, ixv.length, 0); g.addGroup(ixv.length, ix.length, 1); g.computeVertexNormals();
  const tl = new THREE.TextureLoader(), ld = async (f) => { const t = await tl.loadAsync(f); t.colorSpace = THREE.SRGBColorSpace; t.flipY = true; t.anisotropy = 8; return t; };
  const tex = await ld(o.tex), vtex = o.volTex ? await ld(o.volTex) : tex;
  const mats = [new THREE.MeshStandardMaterial({ map: vtex, side: THREE.DoubleSide, roughness: .7 }),
                new THREE.MeshStandardMaterial({ map: tex, transparent: true, alphaTest: o.alphaTest ?? .3, side: THREE.DoubleSide, roughness: .7 })];
  return addSkinned(g, mats, 'hair');
}

// --------------------------------------------------------------- repaint parts of the avatar's own colour / normal maps
// rules: [{ where(p, W) per vertex (rest pose), px(r,g,b,h,s,v) optional per pixel, hsv: {h, s, smul, sadd, vmul, vadd} | fill: [r,g,b], noise, flat: true }]
// the triangles whose three corners pass `where` are rasterised in UV space; only those texels are touched.
function rgb2hsv(r, g, b) { const mx = Math.max(r, g, b), mn = Math.min(r, g, b), d = mx - mn; let h = 0; if (d) { if (mx === r) h = ((g - b) / d) % 6; else if (mx === g) h = (b - r) / d + 2; else h = (r - g) / d + 4; h *= 60; if (h < 0) h += 360; } return [h, mx ? d / mx * 255 : 0, mx]; }
function hsv2rgb(h, s, v) { s /= 255; const c = v * s, x = c * (1 - Math.abs((h / 60) % 2 - 1)), m = v - c; let r, g, b; if (h < 60) [r, g, b] = [c, x, 0]; else if (h < 120) [r, g, b] = [x, c, 0]; else if (h < 180) [r, g, b] = [0, c, x]; else if (h < 240) [r, g, b] = [0, x, c]; else if (h < 300) [r, g, b] = [x, 0, c]; else [r, g, b] = [c, 0, x]; return [r + m, g + m, b + m]; }
export function paint(matRe, rules) {
  const mesh = mainMesh(), g = mesh.geometry, idx = ensureIndex(g), tm = triMats(g), UV = g.attributes.uv, rw = restWorld(mesh);
  const mi = matIndexByName(mesh, matRe)[0], mat = mesh.material[mi];
  const canv = (img) => { const c = document.createElement('canvas'); c.width = img.width; c.height = img.height; c.getContext('2d').drawImage(img, 0, 0); return c; };
  const cc = canv(mat.map.image), nc = mat.normalMap ? canv(mat.normalMap.image) : null;
  const W = cc.width, H = cc.height, cx = cc.getContext('2d'), cd = cx.getImageData(0, 0, W, H), D = cd.data;
  const nd = nc ? nc.getContext('2d').getImageData(0, 0, W, H) : null;
  const triVerts = []; for (let t = 0; t < idx.length / 3; t++) if (tm[t] === mi) triVerts.push(idx[t * 3], idx[t * 3 + 1], idx[t * 3 + 2]);
  for (const r of rules) {
    // exact per-pixel mask: every texel of every triangle gets the rule evaluated at its own (interpolated) rest position,
    // so the edge of a painted region (a shorts hem, a rolled sleeve) is a clean line, not the jagged edge of big triangles
    const M = new Uint8Array(W * H * 4), wcache = new Map();
    const Wv = v => re => { const k = v + '|' + re.source; let x = wcache.get(k); if (x === undefined) { x = wOn(mesh, v, re); wcache.set(k, x); } return x; };
    for (let q = 0; q < triVerts.length; q += 3) {
      const a = triVerts[q], b = triVerts[q + 1], c = triVerts[q + 2];
      const ax = UV.getX(a) * W, ay = (1 - UV.getY(a)) * H, bx = UV.getX(b) * W, by = (1 - UV.getY(b)) * H, cx2 = UV.getX(c) * W, cy = (1 - UV.getY(c)) * H;
      const den = (by - cy) * (ax - cx2) + (cx2 - bx) * (ay - cy); if (Math.abs(den) < 1e-9) continue;
      const x0 = Math.max(0, Math.floor(Math.min(ax, bx, cx2)) - 1), x1 = Math.min(W - 1, Math.ceil(Math.max(ax, bx, cx2)) + 1);
      const y0 = Math.max(0, Math.floor(Math.min(ay, by, cy)) - 1), y1 = Math.min(H - 1, Math.ceil(Math.max(ay, by, cy)) + 1);
      const ex = 1.5 / Math.max(4, Math.sqrt(Math.abs(den)));   // ~1.5 px bleed past the triangle's edges (mip / seam safety)
      for (let py = y0; py <= y1; py++) for (let px = x0; px <= x1; px++) {
        const X = px + .5, Y = py + .5;
        const l1 = ((by - cy) * (X - cx2) + (cx2 - bx) * (Y - cy)) / den, l2 = ((cy - ay) * (X - cx2) + (ax - cx2) * (Y - cy)) / den, l3 = 1 - l1 - l2;
        if (l1 < -ex || l2 < -ex || l3 < -ex) continue;
        const i = py * W + px; if (M[i * 4 + 3]) continue;
        const P = [0, 1, 2].map(k => rw[a * 3 + k] * l1 + rw[b * 3 + k] * l2 + rw[c * 3 + k] * l3);
        const vmax = l1 >= l2 && l1 >= l3 ? a : (l2 >= l3 ? b : c);
        if (r.where(P, Wv(vmax), R.L)) M[i * 4 + 3] = 255;
      }
    }
    if (r.fillFrom) {   // take the colour from the avatar's own skin elsewhere (median of the texels a where-rule picks)
      const pick = []; const okS = v => r.fillFrom([rw[v * 3], rw[v * 3 + 1], rw[v * 3 + 2]], Wv(v), R.L);
      for (let q = 0; q < triVerts.length; q += 3) { const a = triVerts[q], b = triVerts[q + 1], c = triVerts[q + 2]; if (!(okS(a) && okS(b) && okS(c))) continue;
        for (let k = 0; k < 6; k++) { let l1 = Math.random(), l2 = Math.random(); if (l1 + l2 > 1) { l1 = 1 - l1; l2 = 1 - l2; } const l3 = 1 - l1 - l2;
          const u = UV.getX(a) * l1 + UV.getX(b) * l2 + UV.getX(c) * l3, w = UV.getY(a) * l1 + UV.getY(b) * l2 + UV.getY(c) * l3;
          const i = Math.min(H - 1, Math.floor((1 - w) * H)) * W + Math.min(W - 1, Math.floor(u * W)); pick.push([D[i * 4], D[i * 4 + 1], D[i * 4 + 2]]); } }
      if (pick.length) { const med = k => pick.map(p => p[k]).sort((x, y) => x - y)[pick.length >> 1]; r.fill = [med(0), med(1), med(2)]; }
      if (r.fill && r.fillMul) r.fill = r.fill.map(q => q * r.fillMul);
      r.skinSrc = r.fill;
    }
    let BL = null; if (r.fill && r.blurShade) { const bc = document.createElement('canvas'); bc.width = W; bc.height = H; const bx = bc.getContext('2d'); bx.filter = `blur(${r.blurShade}px)`; const tc = document.createElement('canvas'); tc.width = W; tc.height = H; tc.getContext('2d').putImageData(cd, 0, 0); bx.drawImage(tc, 0, 0); BL = bx.getImageData(0, 0, W, H).data; }
    if (r.fill && r.keepShade && r.shadeRef === 'auto') {   // shade relative to the region's own median brightness (keeps folds / muscle shading, not the old garment's darkness)
      const vs = []; for (let i = 0; i < W * H; i += 7) if (M[i * 4 + 3] >= 128) vs.push(Math.max(D[i * 4], D[i * 4 + 1], D[i * 4 + 2])); vs.sort((a, b) => a - b); r.shadeRef = vs[vs.length >> 1] || 150; }
    for (let i = 0; i < W * H; i++) {
      if (M[i * 4 + 3] < 128) continue;
      const R0 = D[i * 4], G0 = D[i * 4 + 1], B0 = D[i * 4 + 2]; const [h, s, v] = rgb2hsv(R0, G0, B0);
      if (r.px && !r.px(R0, G0, B0, h, s, v)) continue;
      let out;
      if (r.fill) { const vv = BL ? Math.max(BL[i * 4], BL[i * 4 + 1], BL[i * 4 + 2]) : v; const n = (Math.random() - .5) * (r.noise ?? 10), sh = r.keepShade ? 1 + (Math.min(1.25, Math.max(.6, vv / (r.shadeRef || 150))) - 1) * (r.keepShade === true ? 1 : r.keepShade) : 1; out = r.fill.map(q => q * sh + n); }
      else { const o = r.hsv; out = hsv2rgb(o.h ?? h, Math.min(255, Math.max(0, o.s != null ? o.s : s * (o.smul ?? 1))), Math.min(255, Math.max(0, v * (o.vmul ?? 1) + (o.vadd ?? 0)))); }
      D[i * 4] = Math.max(0, Math.min(255, out[0])); D[i * 4 + 1] = Math.max(0, Math.min(255, out[1])); D[i * 4 + 2] = Math.max(0, Math.min(255, out[2]));
      if (r.flat && nd) { nd.data[i * 4] = 128; nd.data[i * 4 + 1] = 128; nd.data[i * 4 + 2] = 255; }
    }
  }
  cx.putImageData(cd, 0, 0);
  const t = new THREE.CanvasTexture(cc); t.colorSpace = THREE.SRGBColorSpace; t.flipY = mat.map.flipY; t.anisotropy = 8; mat.map = t;
  if (nd) { nc.getContext('2d').putImageData(nd, 0, 0); const n = new THREE.CanvasTexture(nc); n.colorSpace = THREE.NoColorSpace; n.flipY = mat.normalMap.flipY; mat.normalMap = n; }
  mat.needsUpdate = true;
}

// --------------------------------------------------------------- rigid props on any bone (holsters, bracelets, buckles)
export function attachBone(bone, obj, pos, rot) {
  window.resetPose(); R.model.updateMatrixWorld(true);
  obj.position.set(pos[0], pos[1], pos[2]); if (rot) obj.rotation.set(rot[0], rot[1], rot[2]);
  R.model.add(obj); R.model.updateMatrixWorld(true); R.bones[bone].attach(obj); R.extras.push(obj); return obj;
}
// the body's surface point along a ray from a bone, at a height (rest pose), for placing props on the skin
export function surfaceAt(y, dir, cx, cz, filter) {
  // low-poly limbs have few vertices at any one height: widen the slab until the ray finds the skin
  const mesh = mainMesh(), rw = restWorld(mesh), dx = Math.sin(dir), dz = Math.cos(dir);
  for (const tol of [1.5, 3, 5, 8, 12]) {
    let best = 0;
    for (let i = 0; i < rw.length; i += 3) {
      if (Math.abs(rw[i + 1] - y) > tol) continue; if (filter && !filter(i / 3)) continue;
      const px = rw[i] - cx, pz = rw[i + 2] - cz, along = px * dx + pz * dz, perp = Math.abs(px * dz - pz * dx);
      if (along > 0 && perp < 3 + tol * .4) best = Math.max(best, along);
    }
    if (best > 0) return [cx + dx * best, y, cz + dz * best];
  }
  return [cx, y, cz];
}
// an elliptical band (strap, garter) round a limb at height y, sized from the skin, skinned rigidly to a bone
export function band(bone, filter, cx, cz, y, h, off, mat) {
  const xs = [surfaceAt(y, Math.PI / 2, cx, cz, filter)[0], surfaceAt(y, -Math.PI / 2, cx, cz, filter)[0]];
  const zs = [surfaceAt(y, 0, cx, cz, filter)[2], surfaceAt(y, Math.PI, cx, cz, filter)[2]];
  const mx = (xs[0] + xs[1]) / 2, mz = (zs[0] + zs[1]) / 2, rx = Math.abs(xs[0] - xs[1]) / 2 + off, rz = Math.abs(zs[0] - zs[1]) / 2 + off;
  const g = new THREE.CylinderGeometry(1, 1, h, 40, 1, true); g.scale(rx, 1, rz);
  const m = new THREE.Mesh(g, mat); m.castShadow = m.receiveShadow = true;
  // a thin rim top and bottom so the strap has thickness
  for (const sy of [-h / 2, h / 2]) { const t = new THREE.Mesh(new THREE.TorusGeometry(1, .16 / Math.max(rx, rz), 6, 40), mat); t.rotation.x = Math.PI / 2; t.scale.set(rx, rz, 1); t.position.y = sy; m.add(t); }
  return attachBone(bone, m, [mx, y, mz]);
}
// close small holes in a shell (the avatar's own mesh has gaps, e.g. between bikini cups): boundary loops shorter than maxLen get a fan
export function fillHoles(sm, maxLen) {
  const g = sm.geometry, P = g.attributes.position; let ix = Array.from(g.index.array); const n = P.count;
  const key = i => P.getX(i).toFixed(3) + ',' + P.getY(i).toFixed(3) + ',' + P.getZ(i).toFixed(3);
  const grp = new Map(), rep = new Int32Array(n); for (let i = 0; i < n; i++) { const k = key(i); if (!grp.has(k)) grp.set(k, i); rep[i] = grp.get(k); }
  const ec = new Map(); const E = (a, b) => a + '_' + b;
  for (let t = 0; t < ix.length; t += 3) for (let j = 0; j < 3; j++) { const a = rep[ix[t + j]], b = rep[ix[t + (j + 1) % 3]]; ec.set(E(a, b), (ec.get(E(a, b)) || 0) + 1); }
  const next = new Map(); for (const [k, c] of ec) { const [a, b] = k.split('_').map(Number); if (!ec.has(E(b, a))) next.set(b, a); }   // boundary edge a->b has no twin: walk the hole b->a
  const seen = new Set(), loops = [];
  for (const s0 of next.keys()) { if (seen.has(s0)) continue; const L = []; let v = s0, guard = 0; while (v !== undefined && !seen.has(v) && guard++ < 500) { seen.add(v); L.push(v); v = next.get(v); } if (v === s0 && L.length >= 3) loops.push(L); }
  const attrs = Object.keys(g.attributes); const extra = {}; for (const a of attrs) extra[a] = Array.from(g.attributes[a].array);
  let added = 0, nv = n; const len = (a, b) => Math.hypot(P.getX(a) - P.getX(b), P.getY(a) - P.getY(b), P.getZ(a) - P.getZ(b));
  for (const L of loops) {
    let per = 0; for (let i = 0; i < L.length; i++) per += len(L[i], L[(i + 1) % L.length]); if (per > maxLen) continue;
    for (const a of attrs) { const it = g.attributes[a].itemSize, arr = extra[a];
      if (a === 'skinIndex' || a === 'skinWeight') { for (let q = 0; q < it; q++) arr.push(arr[L[0] * it + q]); continue; }
      for (let q = 0; q < it; q++) { let s = 0; for (const v of L) s += arr[v * it + q]; arr.push(s / L.length); } }
    for (let i = 0; i < L.length; i++) ix.push(L[i], L[(i + 1) % L.length], nv);
    nv++; added++;
  }
  if (!added) return 0;
  for (const a of attrs) { const A = g.attributes[a]; g.setAttribute(a, new THREE.BufferAttribute(new Float32Array(extra[a]), A.itemSize)); }
  g.setIndex(ix); return added;
}
// Laplacian smoothing of a shell's vertices (welded by position so seam copies move together)
export function smoothShell(sm, pred, iters, keepVol) {
  const g = sm.geometry, P = g.attributes.position, ix = g.index.array, n = P.count;
  const key = i => P.getX(i).toFixed(3) + ',' + P.getY(i).toFixed(3) + ',' + P.getZ(i).toFixed(3);
  const grp = new Map(), rep = new Int32Array(n); for (let i = 0; i < n; i++) { const k = key(i); if (!grp.has(k)) grp.set(k, i); rep[i] = grp.get(k); }
  const nb = new Map(); const add = (a, b) => { a = rep[a]; b = rep[b]; if (a === b) return; if (!nb.has(a)) nb.set(a, new Set()); nb.get(a).add(b); };
  for (let t = 0; t < ix.length; t += 3) { const a = ix[t], b = ix[t + 1], c = ix[t + 2]; add(a, b); add(b, a); add(b, c); add(c, b); add(a, c); add(c, a); }
  const pos = new Float32Array(P.array), sel = [], wv = new THREE.Vector3(); sm.updateMatrixWorld(true);
  for (const r of new Set(rep)) { wv.set(pos[r * 3], pos[r * 3 + 1], pos[r * 3 + 2]).applyMatrix4(sm.matrixWorld); if (pred([wv.x, wv.y, wv.z])) sel.push(r); }
  for (let it = 0; it < iters; it++) {
    const lam = it % 2 ? -.53 : .5;   // Taubin: shrink-free smoothing
    const nxt = new Float32Array(pos);
    for (const r of sel) { const ns = nb.get(r); if (!ns) continue; let sx = 0, sy = 0, sz = 0; for (const q of ns) { sx += pos[q * 3]; sy += pos[q * 3 + 1]; sz += pos[q * 3 + 2]; } const c = ns.size;
      nxt[r * 3] += lam * (sx / c - pos[r * 3]); nxt[r * 3 + 1] += lam * (sy / c - pos[r * 3 + 1]); nxt[r * 3 + 2] += lam * (sz / c - pos[r * 3 + 2]); }
    pos.set(nxt);
  }
  for (let i = 0; i < n; i++) { const r = rep[i]; P.setXYZ(i, pos[r * 3], pos[r * 3 + 1], pos[r * 3 + 2]); }
  P.needsUpdate = true; g.computeVertexNormals();
  // the avatar mesh is unwelded (every triangle has its own corners): average normals over welded corners for smooth shading
  const Nn = g.attributes.normal, acc = new Map();
  for (let i = 0; i < n; i++) { const r = rep[i]; const a = acc.get(r) || [0, 0, 0]; a[0] += Nn.getX(i); a[1] += Nn.getY(i); a[2] += Nn.getZ(i); acc.set(r, a); }
  for (let i = 0; i < n; i++) { const a = acc.get(rep[i]), l = Math.hypot(a[0], a[1], a[2]) || 1; Nn.setXYZ(i, a[0] / l, a[1] / l, a[2] / l); }
  Nn.needsUpdate = true;
}
export function legFilter(side) { const mesh = mainMesh(); return i => wOn(mesh, i, new RegExp(side + '_(Thigh|Calf)')) > .5; }

// --------------------------------------------------------------- a long ponytail that follows head, neck and back
export function ponytail(o) {
  const mesh = mainMesh(), bi = boneIndex(mesh), L = R.L, rw = restWorld(mesh);
  const inv = new THREE.Matrix4().copy(mesh.matrixWorld).invert();
  // back surface depth at each height near the spine
  const backZ = y => { let z = 1e9; for (let i = 0; i < rw.length; i += 3) if (Math.abs(rw[i + 1] - y) < 2 && Math.abs(rw[i]) < 6 && wOn(mesh, i / 3, /UpperArm|Forearm|Hand/) < .1) z = Math.min(z, rw[i + 2]); return z; };
  const N = 22, RS = 14, pos = [], uv = [], si = [], sw = [], ix = [];
  const y0 = o.y0, len = o.len;
  const spineY = [['Head', L.Head[1]], ['Neck', L.Neck[1]], ['Spine2', L.Spine2[1]], ['Spine1', L.Spine1[1]], ['Spine', L.Spine[1]]];
  const wts = y => { for (let k = 0; k < spineY.length - 1; k++) { const [a, ya] = spineY[k], [b, yb] = spineY[k + 1]; if (y >= yb) { const t = Math.min(1, Math.max(0, (ya - y) / (ya - yb))); return [[bi[a], 1 - t], [bi[b], t]]; } } return [[bi['Spine'], 1], [bi['Spine'], 0]]; };
  // centre line = a taut string: hangs from the head, may never be inside the back (B), and is otherwise as straight as possible
  const backZs = y => { let z = 1e9; for (let i = 0; i < rw.length; i += 3) if (Math.abs(rw[i + 1] - y) < 4 && Math.abs(rw[i]) < 7 && wOn(mesh, i / 3, /UpperArm|Forearm|Hand|Clavicle/) < .1) z = Math.min(z, rw[i + 2]); return z; };
  const B = [], ZS = [];
  for (let k = 0; k <= N; k++) { const t = k / N, y = y0 - t * len, rr = (o.r0 || 2.6) * Math.pow(1 - t, .55) + (o.r1 || .5) * t;
    B.push(y < L.Neck[1] + 2 ? backZs(y) - (o.gap || .6) - rr : 1e9); }
  const zEnd = B[N] < 1e8 ? B[N] : o.z0;
  for (let k = 0; k <= N; k++) ZS.push(Math.min(B[k], o.z0 + (zEnd - o.z0) * k / N));
  for (let it = 0; it < 400; it++) for (let k = 1; k < N; k++) ZS[k] = Math.min(B[k], (ZS[k - 1] + ZS[k + 1]) / 2);
  for (let k = 1; k <= Math.min(4, N); k++) ZS[k] = Math.min(ZS[k], o.z0 - (o.out || 2) * Math.sin(k / 4 * Math.PI / 2));   // leaves the cap going back a little
  for (let k = 0; k <= N; k++) {
    const t = k / N, y = y0 - t * len, z = ZS[k];
    const cx = Math.sin(t * 3) * (o.sway || .6), r = (o.r0 || 2.6) * Math.pow(1 - t, .55) + (o.r1 || .5) * t + (t < .06 ? .7 : 0);
    const [[b1, w1], [b2, w2]] = wts(y);
    for (let j = 0; j <= RS; j++) {
      const a = j / RS * Math.PI * 2, v = new THREE.Vector3(cx + Math.cos(a) * r * (o.flat || 1.25), y, z + Math.sin(a) * r).applyMatrix4(inv);
      pos.push(v.x, v.y, v.z); uv.push(j / RS * 3, t * 4); si.push(b1, b2, 0, 0); sw.push(w1, w2, 0, 0);
    }
  }
  for (let k = 0; k < N; k++) for (let j = 0; j < RS; j++) { const a = k * (RS + 1) + j, b = a + 1, c = a + RS + 1, d = c + 1; ix.push(a, b, c, b, d, c); }
  { // closed, rounded root (no open tube end where the tail leaves the bun / cap)
    const top = pos.length / 3, [[b1, w1], [b2, w2]] = wts(y0), cz = ZS[0], r0 = (o.r0 || 2.6) + .7;
    const v = new THREE.Vector3(0, y0 + r0 * .6, cz).applyMatrix4(inv); pos.push(v.x, v.y, v.z); uv.push(1.5, 0); si.push(b1, b2, 0, 0); sw.push(w1, w2, 0, 0);
    for (let j = 0; j < RS; j++) ix.push(top, j + 1, j);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setAttribute('skinIndex', new THREE.Uint16BufferAttribute(si, 4)); g.setAttribute('skinWeight', new THREE.Float32BufferAttribute(sw, 4)); g.setIndex(ix); g.computeVertexNormals();
  return addSkinned(g, o.mat, 'ponytail');
}

// ---- anime look: cel shading (3 flat tones) + black ink outline (inverted hull), for every mesh of the character ----
export function toonify(o = {}) {
  const steps = o.steps || [.62, .84, 1];
  const gd = new Uint8Array(steps.length * 4); steps.forEach((v, i) => { gd.set([v * 255, v * 255, v * 255, 255], i * 4); });
  const grad = new THREE.DataTexture(gd, steps.length, 1, THREE.RGBAFormat); grad.minFilter = grad.magFilter = THREE.NearestFilter; grad.generateMipmaps = false; grad.needsUpdate = true;
  const ink = new THREE.Color(o.ink || '#2a1d16'), meshes = [];
  R.model.traverse(m => { if (m.isMesh && !m.userData.outline) meshes.push(m); });
  const ws = new THREE.Vector3();
  for (const m of meshes) {
    const arr = Array.isArray(m.material) ? m.material : [m.material];
    const toon = arr.map(mt => {
      const t = new THREE.MeshToonMaterial({ map: mt.map || null, color: mt.color ? mt.color.clone() : new THREE.Color(1, 1, 1), gradientMap: grad,
        transparent: !!mt.transparent, opacity: mt.opacity ?? 1, alphaTest: mt.alphaTest || 0, side: mt.side, alphaMap: mt.alphaMap || null });
      if (mt.emissive) t.emissive = mt.emissive.clone();
      t.name = mt.name; return t; });
    m.material = Array.isArray(m.material) ? toon : toon[0];
    if (o.noOutline && o.noOutline(m)) continue;
    // outline: same geometry pushed out along its normals, back faces only, ink colour (cut-out garments keep their cut via the map's alpha)
    m.updateWorldMatrix(true, false); m.getWorldScale(ws); const sc = Math.abs(ws.x) || 1, w = (m.userData.outlineW ?? o.width ?? .22) / sc;
    const omats = arr.map(mt => { const om = new THREE.MeshBasicMaterial({ color: ink, side: THREE.BackSide, map: (mt.alphaTest || mt.transparent) ? mt.map : null, alphaTest: mt.alphaTest || (mt.transparent ? .5 : 0) });
      if (om.map) om.color = ink; om.onBeforeCompile = sh => { sh.vertexShader = sh.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n transformed += normalize(normal) * ' + w.toFixed(5) + ';'); };
      if (om.map) { om.onBeforeCompile = sh => { sh.vertexShader = sh.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n transformed += normalize(normal) * ' + w.toFixed(5) + ';');
        sh.fragmentShader = sh.fragmentShader.replace('#include <map_fragment>', '#include <map_fragment>\n diffuseColor.rgb = diffuse;'); }; }
      return om; });
    if (!m.geometry.attributes.normal) continue;
    const out = m.isSkinnedMesh ? new THREE.SkinnedMesh(m.geometry, Array.isArray(m.material) ? omats : omats[0]) : new THREE.Mesh(m.geometry, Array.isArray(m.material) ? omats : omats[0]);
    out.userData.outline = true; out.castShadow = false; out.receiveShadow = false; out.frustumCulled = false;
    if (m.isSkinnedMesh) { out.bindMode = m.bindMode; out.bind(m.skeleton, m.bindMatrix); m.parent.add(out); out.position.copy(m.position); out.quaternion.copy(m.quaternion); out.scale.copy(m.scale); }
    else m.add(out);
  }
  return meshes.length;
}
