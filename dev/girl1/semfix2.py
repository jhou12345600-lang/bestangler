exec(open('semfix.py').read())
R0=np.array([max(np.linalg.norm(np.array([PU0[i] for _,i in p])-np.roll(np.array([PU0[i] for _,i in p]),1,0),axis=1))/max(max(np.linalg.norm(np.array([V[a] for a,_ in p])-np.roll(np.array([V[a] for a,_ in p]),1,0),axis=1)),1e-6) for p in polys])
pur=np.array([Hs[pi].max() for pi in range(len(polys))])
hands=np.array([inbox(pi,PU0,15,435,115,515) or inbox(pi,PU0,225,485,305,595) for pi in range(len(polys))])
def fnorm(pi):
    vs=np.array([V[a] for a,_ in polys[pi]]); n=np.cross(vs[1]-vs[0],vs[2]-vs[0]); return n/(np.linalg.norm(n)+1e-9)
NZ=np.array([fnorm(pi)[2] for pi in range(len(polys))])
backvest=(want==2)&(cent[:,1]>4.75)&(NZ<-0.3)
hairp=(want==4)
import os
NY=np.array([fnorm(pi)[1] for pi in range(len(polys))])
SHOE=(cent[:,1]<0.62)&(NY>-0.5)
want[SHOE]=6
extra=np.zeros(len(polys),bool); FORCE=set(json.load(open('force.json'))) if os.path.exists('force.json') else set()
if os.path.exists('extra_todo.json'): extra[json.load(open('extra_todo.json'))]=True
todo=extra|SHOE|wrong|((R0>4*med)&~protect&~hands)|(((pur<0.8)|(R0>2.5*med))&(backvest|hairp))
print('todo',todo.sum())
vp={}
for pi,p in enumerate(polys):
    for a,_ in p: vp.setdefault(key(a),[]).append(pi)
# distance transform per class (pixels inside class, distance to other)
DT={k:cv2.distanceTransform((C==k).astype(np.uint8),cv2.DIST_L2,5) for k in range(1,NC)}
good=~todo; PU2=PU0.copy(); lab2=want.copy()
def fit_uv(pi,w):
    p=polys[pi]
    nb=[q for q in nbr[pi] if good[q] and lab2[q]==w] or [q for a,_ in p for q in vp[key(a)] if good[q] and lab2[q]==w]
    if not nb: return None
    ring=set(nb)
    for q in list(ring):
        for a,_ in polys[q]: ring.update(r for r in vp[key(a)] if good[r] and lab2[r]==w)
    q0=nb[0]; c0=np.mean([PU2[i] for _,i in polys[q0]],0)
    ring=[q for q in ring if np.linalg.norm(np.mean([PU2[i] for _,i in polys[q]],0)-c0)<0.2]
    pts=np.array([V[a] for q in ring for a,_ in polys[q]]); uvs=np.array([PU2[i] for q in ring for _,i in polys[q]])
    if len(pts)<4: return None
    vs=np.array([V[a] for a,_ in p]); n=np.cross(vs[1]-vs[0],vs[2]-vs[0]); n/=np.linalg.norm(n)+1e-9
    t1=np.cross(n,[0,1,0] if abs(n[1])<.9 else [1,0,0]); t1/=np.linalg.norm(t1); t2=np.cross(n,t1)
    A=np.linalg.lstsq(np.c_[pts@t1,pts@t2,np.ones(len(pts))],uvs,rcond=None)[0]
    shared={}
    for q in nb:
        for a,i in polys[q]: shared.setdefault(key(a),PU2[i])
    return np.array([shared.get(key(a), np.array([V[a]@t1,V[a]@t2,1])@A) for a,_ in p])
def purity(us,w):
    v=footprint(us); return (v==w).mean() if len(v) else 0
TEXB=cv2.GaussianBlur(cv2.imread('/home/claude/char3d/girl/body1.png').astype(np.float32),(0,0),6)
def nbcolor(pi):
    cols=[]
    for q in nbr[pi]:
        if not good[q]: continue
        u=np.mean([PU2[i] for _,i in polys[q]],0); cols.append(TEXB[min(599,max(0,int((1-u[1])*600))),min(599,max(0,int(u[0]*600)))])
    return np.mean(cols,0) if cols else None
CUR=[None]
def shove(us,w):
    # move the uv footprint into a region of the wanted material that is large enough, matching the neighbours' tone
    px=np.c_[(us[:,0]%1)*600,(1-(us[:,1]%1))*600]; c=px.mean(0); rad=np.max(np.linalg.norm(px-c,axis=1))+2
    ok=DT[w]>=rad
    if not ok.any(): ok=DT[w]>=DT[w].max()*0.8
    ys,xs=np.nonzero(ok)
    nc=nbcolor(CUR[0]) if CUR[0] is not None else None
    if nc is not None:
        cost=np.linalg.norm(TEXB[ys,xs]-nc,axis=1)+0.02*np.sqrt((xs-c[0])**2+(ys-c[1])**2)
        k=int(np.argmin(cost))
    else: k=np.argmin((xs-c[0])**2+(ys-c[1])**2)
    d=np.array([xs[k]-c[0],ys[k]-c[1]]); px2=px+d
    return np.c_[px2[:,0]/600,1-px2[:,1]/600]
def stretch(pi,us):
    vs=np.array([V[a] for a,_ in polys[pi]])
    return max(np.linalg.norm(us-np.roll(us,1,0),axis=1))/max(max(np.linalg.norm(vs-np.roll(vs,1,0),axis=1)),1e-6)
def planar(pi):
    vs=np.array([V[a] for a,_ in polys[pi]]); n=np.cross(vs[1]-vs[0],vs[2]-vs[0]); n/=np.linalg.norm(n)+1e-9
    t1=np.cross(n,[0,1,0] if abs(n[1])<.9 else [1,0,0]); t1/=np.linalg.norm(t1); t2=np.cross(n,t1)
    us=np.c_[vs@t1,vs@t2]*med; return us-us.mean(0)+np.array([0.5,0.5])
stats={'fit':0,'shove':0,'none':0}
for rnd in range(40):
    prog=0
    for pi in sorted(np.nonzero(~good)[0], key=lambda pi: -sum(good[q] for q in nbr[pi])):
        w=want[pi]; CUR[0]=pi; us=fit_uv(pi,w)
        if us is not None and ((extra[pi] and pi in FORCE) or SHOE[pi]) and purity(us,w)<0.9: us=None if False else shove(planar(pi),w)
        if us is None:
            if rnd<3: continue
            us=np.array([PU2[i] for _,i in polys[pi]]); vs=np.array([V[a] for a,_ in polys[pi]])
            # planar projection at the median texel density
            n=np.cross(vs[1]-vs[0],vs[2]-vs[0]); n/=np.linalg.norm(n)+1e-9
            t1=np.cross(n,[0,1,0] if abs(n[1])<.9 else [1,0,0]); t1/=np.linalg.norm(t1); t2=np.cross(n,t1)
            us=np.c_[vs@t1,vs@t2]*med; us=us-us.mean(0)+np.array([0.5,0.5])
            us=shove(us,w); stats['none']+=1
        elif purity(us,w)<0.8 or stretch(pi,us)>2.5*med:
            us=planar(pi); us=shove(us,w); stats['shove']+=1
        else: stats['fit']+=1
        for (a,i),u in zip(polys[pi],us): PU2[i]=u
        good[pi]=True; lab2[pi]=w; prog+=1
    if not prog and good.all(): break
print(stats,'left',(~good).sum())
Hs2,labn=classes(PU2)
print('retextured polys now showing the wanted material:',int((labn[todo]==want[todo]).sum()),'/',int(todo.sum()))
np.save('PU_sem.npy',PU2)
r=json.load(open('/tmp/girl_geo.json')); P3=np.array(r['pos']).reshape(-1,3); UV3=np.array(r['uv']).reshape(-1,2)
out=np.zeros_like(UV3); o=0
for p in polys:
    n_=(len(p)-2)*3
    for jj in range(o,o+n_):
        dd=[np.linalg.norm(V[a]-P3[jj]) for a,_ in p]; cands=[kk for kk in range(len(p)) if dd[kk]<1e-3]
        k=min(cands,key=lambda kk: np.abs(PU0RAW[p[kk][1]]-UV3[jj]).sum())
        out[jj]=PU2[p[k][1]]
    o+=n_
out.astype('<f4').tofile('/home/claude/char3d/girl/uv_fixed4.bin')
