# Repair girl1.fbx UVs: (1) stretched polygons (2) polygons whose texture shows the wrong material / empty background
exec(open('uvfix.py').read().split("# vertex -> polys")[0])
import cv2
C=np.load('classmap.npy').copy()
yy,xx=np.mgrid[0:600,0:600]
C[(C==1)&~((xx<230)&(yy<445))]=2          # bluish black outside the jeans block = leather vest / shoes
_hsv=cv2.cvtColor(cv2.imread('/home/claude/char3d/girl/body1.png'),cv2.COLOR_BGR2HSV)
C[(xx>=57)&(xx<=228)&(yy>=540)&(yy<=596)&(C!=0)&(_hsv[...,0]<=22)&(_hsv[...,1]>55)&(_hsv[...,2]>30)&(_hsv[...,2]<165)]=6   # brown leather shoe
TH,TW=C.shape
def footprint(us):
    pts=np.array([[(u%1)*TW,(1-(v%1))*TH] for u,v in us],np.float32)
    # if a polygon wraps across the atlas edge, sample its vertices only
    if (np.ptp(us[:,0])>0.5) or (np.ptp(us[:,1])>0.5):
        return np.array([C[min(TH-1,int(y)),min(TW-1,int(x))] for x,y in pts])
    m=np.zeros((TH,TW),np.uint8); cv2.fillPoly(m,[np.round(pts).astype(np.int32)],1)
    vals=C[m>0]
    if len(vals)==0: vals=np.array([C[min(TH-1,int(y)),min(TW-1,int(x))] for x,y in pts])
    return vals
NC=7
def hist(pi,UVS):
    us=np.array([UVS[i] for _,i in polys[pi]]); v=footprint(us); return np.bincount(v,minlength=NC)/max(1,len(v))
# edge adjacency (welded by position)
key=lambda a: tuple(np.round(V[a],3))
edges={}
for pi,p in enumerate(polys):
    for k in range(len(p)):
        e=tuple(sorted([key(p[k][0]),key(p[(k+1)%len(p)][0])])); edges.setdefault(e,[]).append(pi)
nbr=[set() for _ in polys]
for l in edges.values():
    for a in l:
        for b in l:
            if a!=b: nbr[a].add(b)
def classes(UVS):
    Hs=np.array([hist(pi,UVS) for pi in range(len(polys))]); lab=Hs.argmax(1); lab[Hs[:,0]>0.45]=0; return Hs,lab
Hs,lab=classes(PU)
EYE=lambda us: ((us[:,0]%1>0.6)&(us[:,0]%1<0.74)&(1-(us[:,1]%1)>0.45)&(1-(us[:,1]%1)<0.53)).all()
flag=np.zeros(len(polys),bool); want=lab.copy()
for it in range(4):
    for pi in range(len(polys)):
        nl=[want[q] for q in nbr[pi]]
        if not nl: continue
        cnt=np.bincount(nl,minlength=NC); maj=cnt.argmax()
        us=np.array([PU[i] for _,i in polys[pi]])
        if EYE(us): continue
        if want[pi]==0 or (cnt[want[pi]]==0 and cnt[maj]>=2):
            if maj!=0: want[pi]=maj; flag[pi]=True
flag|=R>4*med
print('stretched',(R>4*med).sum(),'wrong material',(want!=lab).sum(),'total flagged',flag.sum())
np.save('flag.npy',flag); np.save('want.npy',want); np.save('lab.npy',lab)
# ---- repair: grow from good polygons of the wanted material; affine (local tangent plane -> uv) fit
vp={}
for pi,p in enumerate(polys):
    for a,_ in p: vp.setdefault(key(a),[]).append(pi)
good=~flag; PU2=PU.copy(); lab2=lab.copy()
for rnd in range(30):
    prog=0
    order=sorted(np.nonzero(~good)[0], key=lambda pi: -sum(good[q] for q in nbr[pi]))
    for pi in order:
        p=polys[pi]; w=want[pi]
        nb=[q for q in nbr[pi] if good[q] and lab2[q]==w]
        if not nb:
            nb=[q for a,_ in p for q in vp[key(a)] if good[q] and lab2[q]==w]
        if not nb: continue
        ring=set(nb)
        for q in list(ring):
            for a,_ in polys[q]: ring.update(r for r in vp[key(a)] if good[r] and lab2[r]==w)
        # keep the ring on the uv island of the closest neighbour (avoid mixing islands)
        q0=nb[0]; isl_uv=np.mean([PU2[i] for _,i in polys[q0]],0)
        ring=[q for q in ring if np.linalg.norm(np.mean([PU2[i] for _,i in polys[q]],0)-isl_uv)<0.25]
        pts=np.array([V[a] for q in ring for a,_ in polys[q]]); uvs=np.array([PU2[i] for q in ring for _,i in polys[q]])
        if len(pts)<4: continue
        vs=np.array([V[a] for a,_ in p]); n=np.cross(vs[1]-vs[0],vs[2]-vs[0]); n/=np.linalg.norm(n)+1e-9
        t1=np.cross(n,[0,1,0] if abs(n[1])<.9 else [1,0,0]); t1/=np.linalg.norm(t1); t2=np.cross(n,t1)
        X=np.c_[pts@t1,pts@t2,np.ones(len(pts))]
        A=np.linalg.lstsq(X,uvs,rcond=None)[0]
        shared={}
        for q in nb:
            for a,i in polys[q]: shared.setdefault(key(a),PU2[i])
        new=[shared.get(key(a), np.array([V[a]@t1,V[a]@t2,1])@A) for a,_ in p]
        for (a,i),u in zip(p,new): PU2[i]=u
        good[pi]=True; lab2[pi]=w; prog+=1
    if not prog: break
print('unrepaired',(~good).sum())
Hs2,labn=classes(PU2)
print('after: polys whose texture material != wanted',int(((labn!=want)&flag).sum()),'of',int(flag.sum()))
r=json.load(open('/tmp/girl_geo.json')); P3=np.array(r['pos']).reshape(-1,3); UV3=np.array(r['uv']).reshape(-1,2)
out=np.zeros_like(UV3); o=0
for p in polys:
    n=(len(p)-2)*3
    for j in range(o,o+n):
        dd=[np.linalg.norm(V[a]-P3[j]) for a,_ in p]; cands=[kk for kk in range(len(p)) if dd[kk]<1e-3]
        k=min(cands,key=lambda kk: np.abs(PU0RAW[p[kk][1]]-UV3[j]).sum())
        out[j]=PU2[p[k][1]]
    o+=n
out.astype('<f4').tofile('/home/claude/char3d/girl/uv_fixed2.bin')
fl3=np.zeros(len(P3),np.float32); o=0
for pi,p in enumerate(polys):
    n=(len(p)-2)*3; fl3[o:o+n]=flag[pi]; o+=n
fl3.astype('<f4').tofile('/home/claude/char3d/girl/flag.bin')
