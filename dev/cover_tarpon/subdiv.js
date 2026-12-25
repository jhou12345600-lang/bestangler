// Loop subdivision for non-indexed skinned BufferGeometry (keeps uv seams, averages skin weights)
export function loopSubdivide(THREE, geo, levels = 1, smooth = 1.0) {
  let g = geo.index ? geo.toNonIndexed() : geo;
  for (let L = 0; L < levels; L++) g = once(THREE, g, smooth);
  weldNormals(g); return g;
}
function once(THREE, g, smooth) {
  const P = g.attributes.position.array, UV = g.attributes.uv ? g.attributes.uv.array : null;
  const SI = g.attributes.skinIndex.array, SW = g.attributes.skinWeight.array;
  const nc = P.length / 3, nt = nc / 3;
  const key = i => `${Math.round(P[i*3]*1e4)},${Math.round(P[i*3+1]*1e4)},${Math.round(P[i*3+2]*1e4)}`;
  const vmap = new Map(), cv = new Int32Array(nc), vpos = [], vskin = [];
  for (let i = 0; i < nc; i++) { const k = key(i); let v = vmap.get(k); if (v === undefined) { v = vpos.length; vmap.set(k, v); vpos.push([P[i*3], P[i*3+1], P[i*3+2]]); vskin.push(skinOf(SI, SW, i)); } cv[i] = v; }
  const nv = vpos.length; const ek = (a, b) => a < b ? a * nv + b : b * nv + a;
  const edges = new Map(); const nbr = Array.from({ length: nv }, () => new Set());
  for (let t = 0; t < nt; t++) for (let j = 0; j < 3; j++) { const a = cv[t*3+j], b = cv[t*3+(j+1)%3], c = cv[t*3+(j+2)%3]; if (a === b) continue;
    const k = ek(a, b); let e = edges.get(k); if (!e) { e = { a, b, opp: [] }; edges.set(k, e); } e.opp.push(c); nbr[a].add(b); nbr[b].add(a); }
  const bnd = new Uint8Array(nv); const bn = Array.from({ length: nv }, () => []);
  for (const e of edges.values()) if (e.opp.length !== 2) { bnd[e.a] = 1; bnd[e.b] = 1; bn[e.a].push(e.b); bn[e.b].push(e.a); }
  const np = vpos.map((p, v) => { let q;
    if (bnd[v]) { const b = bn[v]; if (b.length !== 2) q = p; else q = p.map((x, i) => .75 * x + .125 * (vpos[b[0]][i] + vpos[b[1]][i])); }
    else { const n = nbr[v].size, beta = n === 3 ? 3 / 16 : 3 / (8 * n); const s = [0, 0, 0]; for (const u of nbr[v]) for (let i = 0; i < 3; i++) s[i] += vpos[u][i]; q = p.map((x, i) => (1 - n * beta) * x + beta * s[i]); }
    return p.map((x, i) => x + (q[i] - x) * smooth); });
  const epos = new Map();
  for (const [k, e] of edges) { const A = vpos[e.a], B = vpos[e.b]; let q; const lin = A.map((x, i) => .5 * (x + B[i]));
    if (e.opp.length === 2) { const C = vpos[e.opp[0]], D = vpos[e.opp[1]]; q = A.map((x, i) => .375 * (x + B[i]) + .125 * (C[i] + D[i])); } else q = lin;
    epos.set(k, lin.map((x, i) => x + (q[i] - x) * smooth)); }
  const out = { p: [], uv: [], si: [], sw: [] };
  const push = (pos, uv, sk) => { out.p.push(...pos); if (UV) out.uv.push(...uv); out.si.push(...sk[0]); out.sw.push(...sk[1]); };
  for (let t = 0; t < nt; t++) {
    const c = [0, 1, 2].map(j => t * 3 + j), v = c.map(i => cv[i]);
    const uv = c.map(i => UV ? [UV[i*2], UV[i*2+1]] : [0, 0]);
    const cp = v.map(x => np[x]), ck = v.map(x => vskin[x]);
    const m = [0, 1, 2].map(j => { const a = j, b = (j + 1) % 3; return { p: epos.get(ek(v[a], v[b])) || cp[a].map((x, i) => .5 * (x + cp[b][i])), uv: [.5 * (uv[a][0] + uv[b][0]), .5 * (uv[a][1] + uv[b][1])], k: mixSkin(ck[a], ck[b]) }; });
    const C = j => [cp[j], uv[j], ck[j]], M = j => [m[j].p, m[j].uv, m[j].k];
    for (const tri of [[C(0), M(0), M(2)], [M(0), C(1), M(1)], [M(2), M(1), C(2)], [M(0), M(1), M(2)]]) for (const x of tri) push(...x);
  }
  const ng = new THREE.BufferGeometry();
  ng.setAttribute('position', new THREE.Float32BufferAttribute(out.p, 3));
  if (UV) ng.setAttribute('uv', new THREE.Float32BufferAttribute(out.uv, 2));
  ng.setAttribute('skinIndex', new THREE.Uint16BufferAttribute(out.si, 4));
  ng.setAttribute('skinWeight', new THREE.Float32BufferAttribute(out.sw, 4));
  return ng;
}
function skinOf(SI, SW, i) { return [[SI[i*4], SI[i*4+1], SI[i*4+2], SI[i*4+3]], [SW[i*4], SW[i*4+1], SW[i*4+2], SW[i*4+3]]]; }
function mixSkin(a, b) { const m = new Map(); for (const s of [a, b]) for (let j = 0; j < 4; j++) if (s[1][j] > 0) m.set(s[0][j], (m.get(s[0][j]) || 0) + s[1][j] * .5);
  const arr = [...m.entries()].sort((x, y) => y[1] - x[1]).slice(0, 4); const tot = arr.reduce((s, x) => s + x[1], 0) || 1;
  const I = [0, 0, 0, 0], W = [0, 0, 0, 0]; arr.forEach((x, j) => { I[j] = x[0]; W[j] = x[1] / tot; }); return [I, W]; }
export function weldNormals(g) {
  const P = g.attributes.position.array, n = P.length / 3; const acc = new Map(); const key = i => `${Math.round(P[i*3]*1e4)},${Math.round(P[i*3+1]*1e4)},${Math.round(P[i*3+2]*1e4)}`;
  const fn = []; for (let t = 0; t < n / 3; t++) { const a = t*9; const ux = P[a+3]-P[a], uy = P[a+4]-P[a+1], uz = P[a+5]-P[a+2], vx = P[a+6]-P[a], vy = P[a+7]-P[a+1], vz = P[a+8]-P[a+2];
    const nx = uy*vz-uz*vy, ny = uz*vx-ux*vz, nz = ux*vy-uy*vx; fn.push([nx, ny, nz]); }
  for (let i = 0; i < n; i++) { const k = key(i), f = fn[(i / 3) | 0]; const s = acc.get(k) || [0, 0, 0]; s[0] += f[0]; s[1] += f[1]; s[2] += f[2]; acc.set(k, s); }
  const N = new Float32Array(n * 3); for (let i = 0; i < n; i++) { const s = acc.get(key(i)), f = fn[(i / 3) | 0];
    let d = s[0]*f[0]+s[1]*f[1]+s[2]*f[2]; let v = d > 0 ? s : f; const l = Math.hypot(...v) || 1; N[i*3] = v[0]/l; N[i*3+1] = v[1]/l; N[i*3+2] = v[2]/l; }
  g.setAttribute('normal', new THREE.BufferAttribute(N, 3)); }
