from fbxparse import *
import numpy as np, json
top=parse('/home/claude/raw/girl1/girl1.fbx'); g=find(top,'Geometry')[0]
V=find(g,'Vertices')[0]['props'][0].reshape(-1,3); PVI=find(g,'PolygonVertexIndex')[0]['props'][0].copy()
U=find(g,'UV')[0]['props'][0].reshape(-1,2).copy(); UI=find(g,'UVIndex')[0]['props'][0]
polys=[];cur=[]
for i,x in enumerate(PVI):
    if x<0: cur.append((int(~x),i)); polys.append(cur); cur=[]
    else: cur.append((int(x),i))
PU0RAW=np.array([U[UI[i]] for i in range(len(PVI))])   # per polygon-vertex uv
PU=np.clip(PU0RAW,0.004,0.996)   # uvs past the atlas edge wrapped onto the face / background
def ratio(p):
    vs=np.array([V[a] for a,_ in p]); us=np.array([PU[i] for _,i in p])
    return max(np.linalg.norm(us-np.roll(us,1,0),axis=1))/max(max(np.linalg.norm(vs-np.roll(vs,1,0),axis=1)),1e-6)
R=np.array([ratio(p) for p in polys]); med=np.median(R); bad=R>4*med
print('bad',bad.sum())
# vertex -> polys
vp={}
for pi,p in enumerate(polys):
    for a,_ in p: vp.setdefault(a,[]).append(pi)
# islands of good polys: union by shared UV index
par=list(range(len(polys)))
def f(x):
    while par[x]!=x: par[x]=par[par[x]]; x=par[x]
    return x
uvi_p={}
for pi,p in enumerate(polys):
    if bad[pi]: continue
    for _,i in p: uvi_p.setdefault(int(UI[i]),[]).append(pi)
for lst in uvi_p.values():
    for q in lst[1:]: par[f(q)]=f(lst[0])
good=~bad; PU2=PU.copy(); rounds=0
while bad.any():
    progress=0; rounds+=1
    for pi in np.nonzero(bad)[0]:
        p=polys[pi]; nb=set()
        for a,_ in p: nb.update(q for q in vp[a] if good[q])
        if not nb: continue
        # island with most shared vertices
        cnt={}
        for q in nb:
            sh=len(set(a for a,_ in polys[q])&set(a for a,_ in p)); cnt[f(q)]=cnt.get(f(q),0)+sh
        isl=max(cnt,key=cnt.get)
        # neighbourhood pairs (3D, uv) from that island: neighbours and their neighbours
        ring=set(q for q in nb if f(q)==isl)
        for q in list(ring):
            for a,_ in polys[q]: ring.update(r for r in vp[a] if good[r] and f(r)==isl)
        pts=[];uvs=[]; vuv={}
        for q in ring:
            for a,i in polys[q]: pts.append(V[a]); uvs.append(PU2[i]); 
        for q in nb:
            if f(q)!=isl: continue
            for a,i in polys[q]: vuv.setdefault(a,PU2[i])
        pts=np.array(pts); uvs=np.array(uvs)
        vs=np.array([V[a] for a,_ in p]); n=np.cross(vs[1]-vs[0],vs[2]-vs[0]); n/=np.linalg.norm(n)+1e-9
        t1=np.cross(n,[0,1,0] if abs(n[1])<.9 else [1,0,0]); t1/=np.linalg.norm(t1); t2=np.cross(n,t1)
        X=np.c_[pts@t1,pts@t2,np.ones(len(pts))]
        if len(pts)<3: continue
        A,res,rk,_=np.linalg.lstsq(X,uvs,rcond=None)
        for a,i in p:
            PU2[i]=vuv[a] if a in vuv else np.array([V[a]@t1,V[a]@t2,1])@A
        bad[pi]=False; good[pi]=True; par[pi]=isl; progress+=1
    if not progress: break
R2=np.array([max(np.linalg.norm(np.array([PU2[i] for _,i in p])-np.roll(np.array([PU2[i] for _,i in p]),1,0),axis=1))/max(max(np.linalg.norm(np.array([V[a] for a,_ in p])-np.roll(np.array([V[a] for a,_ in p]),1,0),axis=1)),1e-6) for p in polys])
print('rounds',rounds,'left bad',bad.sum(),'after: >4x',(R2>4*med).sum(),'uv range',PU2.min(0),PU2.max(0))
# per-triangle (fan) uv in loader order
tri=[]
for p in polys:
    for k in range(1,len(p)-1): tri+= [PU2[p[0][1]],PU2[p[k][1]],PU2[p[k+1][1]]]
tri0=[]
for p in polys:
    for k in range(1,len(p)-1): tri0+= [PU[p[0][1]],PU[p[k][1]],PU[p[k+1][1]]]
np.save('uv_tri_fixed.npy',np.array(tri)); np.save('uv_tri_orig.npy',np.array(tri0))
json.dump([bool(x) for x in (R>4*med)],open('badpolys.json','w'))
# map to three.js FBXLoader vertex order by position matching within each polygon
r=json.load(open('/tmp/girl_geo.json')); P3=np.array(r['pos']).reshape(-1,3); UV3=np.array(r['uv']).reshape(-1,2)
out=np.zeros_like(UV3); o=0; err=0
for p in polys:
    n=(len(p)-2)*3
    for j in range(o,o+n):
        dd=[np.linalg.norm(V[a]-P3[j]) for a,_ in p]; k=int(np.argmin(dd))
        # among equal positions choose the one whose ORIGINAL uv equals three's uv
        cands=[kk for kk in range(len(p)) if dd[kk]<1e-3]
        if len(cands)>1:
            k=min(cands,key=lambda kk: np.abs(PU[p[kk][1]]-UV3[j]).sum())
        if np.abs(PU[p[k][1]]-UV3[j]).max()>1e-4: err+=1
        out[j]=PU2[p[k][1]]
    o+=n
print('mapped',o,len(P3),'uv mismatches vs loader',err)
np.save('uv_three_fixed.npy',out.astype(np.float32))
