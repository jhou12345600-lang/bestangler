"""second UV repair pass on the fan-triangle UVs (fan_uv.npy, from uvmap.py): find triangles that still sample the texture's empty
background, or whose colour is unlike every neighbour in a tiny UV island (a hair/skin piece mapped to the wrong patch), and re-derive
their UVs by a local least-squares 3D->UV fit over good neighbouring triangles of the dominant neighbouring island."""
import bpy, numpy as np, collections, sys
from PIL import Image
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath='/home/claude/work/up1226/g/girl1.fbx', use_anim=False)
me = [o for o in bpy.data.objects if o.type == 'MESH'][0]
co = np.array([v.co for v in me.data.vertices])
fvi = np.zeros(len(me.data.loops), np.int32); me.data.loops.foreach_get('vertex_index', fvi)
FC = np.load('/home/claude/work/title/fan_tri.npy'); T = fvi[FC]; U = np.load('/home/claude/work/title/fan_uv.npy').reshape(-1, 3, 2).copy()
tex = np.array(Image.open('/home/claude/work/up1226/g/body1.bmp').convert('RGB')).astype(int)
def samp(uv):
    x = np.clip((uv[..., 0] % 1) * 600, 0, 599).astype(int); y = np.clip((1 - uv[..., 1] % 1) * 600, 0, 599).astype(int); return tex[y, x]
def pts(u): c = u.mean(0); return np.array([c] + [u[i] * .6 + c * .4 for i in range(3)] + [(u[i] + u[(i + 1) % 3]) / 2 * .8 + c * .2 for i in range(3)])
def stats():
    bgf = np.array([(samp(pts(U[t])).max(1) < 14).mean() for t in range(len(T))])
    col = np.array([samp(pts(U[t])).mean(0) for t in range(len(T))]); return bgf, col
VT = collections.defaultdict(set)
for t, tri in enumerate(T):
    for v in tri: VT[v].add(t)
NB = [set().union(*(VT[v] for v in T[t])) - {t} for t in range(len(T))]
def islands():
    E = collections.defaultdict(list)
    for t in range(len(T)):
        for i, j in ((0, 1), (1, 2), (2, 0)): E[tuple(sorted((T[t][i], T[t][j])))].append((t, i, j))
    par = list(range(len(T)))
    def f(x):
        while par[x] != x: par[x] = par[par[x]]; x = par[x]
        return x
    for l in E.values():
        if len(l) == 2:
            (t1, i1, j1), (t2, i2, j2) = l
            d1 = {T[t1][i1]: U[t1][i1], T[t1][j1]: U[t1][j1]}; d2 = {T[t2][i2]: U[t2][i2], T[t2][j2]: U[t2][j2]}
            if all(np.abs(d1[v] - d2[v]).max() < 1e-4 for v in d1): par[f(t1)] = f(t2)
    return np.array([f(t) for t in range(len(T))])
bgf, col = stats(); isl = islands(); size = collections.Counter(isl)
bad = set(np.nonzero(bgf > .3)[0])
for t in range(len(T)):     # colour outlier in a tiny island: unlike all 3D neighbours (which agree among themselves)
    if size[isl[t]] > 6 or not NB[t]: continue
    nc = col[list(NB[t])]; med = np.median(nc, 0)
    if np.abs(col[t] - med).sum() > 150 and np.median(np.abs(nc - med).sum(1)) < 70: bad.add(t)
inpatch = lambda t: all(.6 < U[t][k][0] < .74 and .47 < U[t][k][1] < .57 for k in range(3))
eye = {t for t in range(len(T)) if inpatch(t) and co[T[t]][:, 1].mean() > 6.4 and abs(co[T[t]][:, 0].mean()) < .24}   # the eyes' own patch: keep
bad |= {t for t in range(len(T)) if inpatch(t)} - eye   # temple / fingers sampling the eye patch
bad -= eye
for t in range(len(T)):   # near-black pieces inside the hair (hair-gold neighbourhood)
    if co[T[t]][:, 1].mean() > 6.0 and col[t].max() < 50 and NB[t]:
        med = np.median(col[list(NB[t])], 0)
        if med[0] > 120 and med[2] < 130: bad.add(t)
A3 = np.linalg.norm(np.cross(co[T][:, 1] - co[T][:, 0], co[T][:, 2] - co[T][:, 0]), axis=1) / 2
def a2(u): return abs((u[1][0] - u[0][0]) * (u[2][1] - u[0][1]) - (u[2][0] - u[0][0]) * (u[1][1] - u[0][1])) / 2
for t in range(len(T)):
    if t in eye: continue
    if co[T[t]][:, 1].mean() > 6.0 and (samp(pts(U[t])).max(1) < 14).any(): bad.add(t)          # head: any empty-background texel
    r = a2(U[t]) / (A3[t] + 1e-12); rn = [a2(U[n]) / (A3[n] + 1e-12) for n in NB[t]]
    if rn and r > 5 * np.median(rn): bad.add(t)                 # sliver stretched across the atlas
print('bad tris', len(bad), 'eye tris kept', len(eye))
fixed = 0
for it in range(3):
    for t in sorted(bad):
        ring = set(NB[t])
        for _ in range(4):
            good = [n for n in ring if n not in bad]
            if len(good) >= 8: break
            [ring.update(NB[n]) for n in list(ring)]
        dom = collections.Counter(isl[n] for n in good).most_common(1)
        if not dom: continue
        g = [n for n in good if isl[n] == dom[0][0]]
        P = np.array([co[v] for n in g for v in T[n]]); Q = np.array([U[n][k] for n in g for k in range(3)])
        if len(P) < 6: continue
        A = np.c_[P, np.ones(len(P))]; X, *_ = np.linalg.lstsq(A, Q, rcond=None)
        # vertices shared with the dominant island keep that island's exact UV (no new seam)
        for k, v in enumerate(T[t]):
            share = [U[n][list(T[n]).index(v)] for n in g if v in T[n]]
            U[t][k] = share[0] if share else np.r_[co[v], 1] @ X
        fixed += 1
    bad = {t for t in bad if (samp(pts(U[t])).max(1) < 14).mean() > .3 or inpatch(t) or (co[T[t]][:, 1].mean() > 6.0 and (samp(pts(U[t])).max(1) < 14).any())} - eye
print('fixed passes', fixed, 'still bg', len(bad))
np.save('fan_uv2.npy', U.reshape(-1, 2))
# sanitise: a fit that extrapolated outside the atlas -> take each corner's UV from an in-range neighbour sharing that vertex
for it in range(3):
    oob = [t for t in range(len(T)) if ((U[t] < -.005) | (U[t] > 1.005)).any()]
    for t in oob:
        nbs = [n for n in NB[t] if not ((U[n] < -.005) | (U[n] > 1.005)).any()]
        dom = collections.Counter(isl[n] for n in nbs).most_common(1)
        pref = [n for n in nbs if dom and isl[n] == dom[0][0]] + nbs
        for k, v in enumerate(T[t]):
            sh = [U[n][list(T[n]).index(v)] for n in pref if v in T[n]]
            U[t][k] = sh[0] if sh else (np.mean([U[n].mean(0) for n in pref], 0) if pref else np.clip(U[t][k], 0, 1))
print('out of range after sanitise', sum(((U[t] < -.005) | (U[t] > 1.005)).any() for t in range(len(T))))
np.save('fan_uv2.npy', U.reshape(-1, 2))
