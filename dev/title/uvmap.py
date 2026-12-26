"""carry girl3d.glb's repaired UVs back onto the animated girl1.fbx: triangles matched by UV set (unchanged faces), then the
repaired faces by their corner positions (positions -> FBX control points learnt from the matched faces). Saves per fan-corner UVs."""
import bpy, numpy as np, collections
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath='/home/claude/char3d/glb/girl3d.glb')
g = bpy.data.objects['Girl1_Body'].data
gli = np.zeros(len(g.loops), np.int32); g.loops.foreach_get('vertex_index', gli)
guv = np.zeros(len(g.loops) * 2, np.float32); g.uv_layers[0].data.foreach_get('uv', guv); guv = guv.reshape(-1, 2)
gco = np.zeros(len(g.vertices) * 3, np.float32); g.vertices.foreach_get('co', gco); gco = gco.reshape(-1, 3)
GU = np.zeros((len(g.vertices), 2), np.float32); GU[gli] = guv
GT = np.array([[gli[l] for l in p.loop_indices] for p in g.polygons])     # glb triangles -> glb vertex ids
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath='girl1/girl1.fbx', use_anim=True)
m = [o for o in bpy.data.objects if o.type == 'MESH'][0].data
fuv = np.zeros(len(m.loops) * 2, np.float32); m.uv_layers[0].data.foreach_get('uv', fuv); fuv = fuv.reshape(-1, 2)
fvi = np.zeros(len(m.loops), np.int32); m.loops.foreach_get('vertex_index', fvi)
FC = []
for p in m.polygons:
    ls = list(p.loop_indices)
    for i in range(1, len(ls) - 1): FC.append([ls[0], ls[i], ls[i + 1]])
FC = np.array(FC)                       # fbx fan triangles -> fbx loop ids
FP = fvi[FC]                            # -> control points
def key(uvs): return tuple(sorted(tuple(np.round(c, 4)) for c in uvs))
fk = collections.defaultdict(list)
for i, t in enumerate(FC): fk[key(fuv[t])].append(i)
gpos = lambda v: tuple(np.round(gco[v], 5))
fco = np.zeros(len(m.vertices) * 3, np.float32); m.vertices.foreach_get('co', fco); fco = fco.reshape(-1, 3)
gcen = gco[GT].mean(1); fcen = fco[FP].mean(1)
uniq = [(ti, fk[key(GU[t])][0]) for ti, t in enumerate(GT) if len(fk.get(key(GU[t]), [])) == 1]
A_ = np.c_[fcen[[u[1] for u in uniq]], np.ones(len(uniq))]; B_ = gcen[[u[0] for u in uniq]]
Tf, *_ = np.linalg.lstsq(A_, B_, rcond=None)                     # fbx bind position -> glb position (affine)
fmap = np.c_[fcen, np.ones(len(fcen))] @ Tf
print('affine fit rms', float(np.sqrt(((A_ @ Tf - B_) ** 2).sum(1).mean())), 'glb size', float(np.ptp(gco, 0).max()))
g2f = {}; used = set(); pos2cp = {}
order = sorted(range(len(GT)), key=lambda ti: len(fk.get(key(GU[GT[ti]]), [])))
for ti in order:
    t = GT[ti]; k = key(GU[t]); cands = [c for c in fk.get(k, []) if c not in used]
    if not cands: continue
    c = min(cands, key=lambda c_: np.linalg.norm(fmap[c_] - gcen[ti])); used.add(c); perm = []
    for v in t:                                 # corner order by uv
        j = int(np.argmin(np.abs(fuv[FC[c]] - GU[v]).sum(1))); perm.append(j)
    g2f[ti] = (c, perm)
    for v, j in zip(t, perm): pos2cp.setdefault(gpos(v), set()).add(int(FP[c][j]))
print('uv-matched', len(g2f), '/', len(GT))
fset = collections.defaultdict(list)
for i, cps in enumerate(FP): fset[frozenset(cps.tolist())].append(i)
for it in range(4):
    for ti, t in enumerate(GT):
        if ti in g2f: continue
        cps = [pos2cp.get(gpos(v)) for v in t]
        if any(c is None for c in cps): continue
        # try combinations (a position can map to a couple of control points: seams)
        hit = None
        for a in cps[0]:
            for b in cps[1]:
                for c3 in cps[2]:
                    for cand in fset.get(frozenset((a, b, c3)), []):
                        if cand not in used: hit = (cand, (a, b, c3)); break
        if not hit:   # by position: nearest unused fbx triangle (mapped into glb space)
            free = [c_ for c_ in range(len(FC)) if c_ not in used]
            if free:
                dd = np.linalg.norm(fmap[free] - gcen[ti], axis=1); j_ = int(np.argmin(dd))
                if dd[j_] < .02 * float(np.ptp(gco, 0).max()):
                    cand = free[j_]; tp = gco[t]; fp_ = np.c_[fco[FP[cand]], np.ones(3)] @ Tf
                    import itertools
                    best = min(itertools.permutations(range(3)), key=lambda pr: sum(np.linalg.norm(tp[i] - fp_[pr[i]]) for i in range(3)))
                    hit = (cand, tuple(int(FP[cand][best[i]]) for i in range(3)))
        if hit:
            cand, abc = hit; used.add(cand); perm = [int(np.where(FP[cand] == x)[0][0]) for x in abc]; g2f[ti] = (cand, perm)
    print('pass', it, 'matched', len(g2f))
# connectivity: a triangle with two known corners takes the unused fbx triangle on that edge; repeat
edge2f = collections.defaultdict(list)
for i, cps in enumerate(FP):
    for a, b in ((0, 1), (1, 2), (2, 0)): edge2f[frozenset((int(cps[a]), int(cps[b])))].append(i)
for it in range(30):
    n0 = len(g2f)
    for ti, t in enumerate(GT):
        if ti in g2f: continue
        cps = [pos2cp.get(gpos(v)) for v in t]
        known = [(i, c) for i, c in enumerate(cps) if c]
        if len(known) < 2: continue
        hit = None
        for (i1, c1), (i2, c2) in [(known[x], known[y]) for x in range(len(known)) for y in range(x + 1, len(known))]:
            for a in c1:
                for b in c2:
                    for cand in edge2f.get(frozenset((a, b)), []):
                        if cand in used: continue
                        rest = [int(x) for x in FP[cand] if x not in (a, b)]
                        if len(rest) != 1: continue
                        k3 = 3 - i1 - i2; abc = [None] * 3; abc[i1] = a; abc[i2] = b; abc[k3] = rest[0]
                        hit = (cand, abc); break
                    if hit: break
                if hit: break
            if hit: break
        if hit:
            cand, abc = hit; used.add(cand); perm = [int(np.where(FP[cand] == x)[0][0]) for x in abc]; g2f[ti] = (cand, perm)
            for v, x in zip(t, abc): pos2cp.setdefault(gpos(v), set()).add(int(x))
    if len(g2f) == n0: break
print('after connectivity', len(g2f))
NU = fuv[FC].copy()                      # default: the fbx's own uv per fan corner
for ti, (c, perm) in g2f.items():
    for v, j in zip(GT[ti], perm): NU[c, j] = GU[v]
np.save('/home/claude/work/title/fan_uv.npy', NU); np.save('/home/claude/work/title/fan_tri.npy', FC)
print('unmatched fbx triangles', len(FC) - len(used))
for i, img in enumerate(bpy.data.images): pass
