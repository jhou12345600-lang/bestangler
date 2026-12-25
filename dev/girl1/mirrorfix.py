exec(open('mirror.py').read())
# continuity score: share of corners whose uv is also used at that position by an adjacent polygon
def scores(UVS):
    pos_uv={}
    for pi,p in enumerate(polys):
        for a,i in p: pos_uv.setdefault(key(a),[]).append((pi,tuple(np.round(UVS[i],4))))
    sc=np.zeros(len(polys))
    for pi,p in enumerate(polys):
        ok=0
        for a,i in p:
            u=tuple(np.round(UVS[i],4))
            if any(q!=pi and uu==u for q,uu in pos_uv[key(a)]): ok+=1
        sc[pi]=ok/len(p)
    return sc
PU2=PU.copy()
def corr(pi,j):
    # corner k of pi -> corner of j at mirrored position
    out=[]
    for a,i in polys[pi]:
        m=V[a]*np.array([-1,1,1]); d=[np.linalg.norm(V[b]-m) for b,_ in polys[j]]; out.append(polys[j][int(np.argmin(d))][1])
    return out
def badness(pi,UVS,sc):
    us=np.array([UVS[i] for _,i in polys[pi]]); vs=np.array([V[a] for a,_ in polys[pi]])
    st=max(np.linalg.norm(us-np.roll(us,1,0),axis=1))/max(max(np.linalg.norm(vs-np.roll(vs,1,0),axis=1)),1e-6)
    return (st>4*med)*2 + (1-sc[pi])
copied=0
for it in range(6):
    sc=scores(PU2); n=0
    for pi in range(len(polys)):
        j=mir[pi]
        if j<0: continue
        a=sorted([tuple(np.round(PU2[i],4)) for _,i in polys[pi]]); b=sorted([tuple(np.round(PU2[i],4)) for _,i in polys[j]])
        if a==b: continue
        ba,bb=badness(pi,PU2,sc),badness(j,PU2,sc)
        if ba>bb+0.3:
            for (x,i),k in zip(polys[pi],corr(pi,j)): PU2[i]=PU2[k]
            n+=1
    copied+=n; print('iter',it,'copied',n)
    if n==0: break
sc=scores(PU2)
R2=np.array([max(np.linalg.norm(np.array([PU2[i] for _,i in p])-np.roll(np.array([PU2[i] for _,i in p]),1,0),axis=1))/max(max(np.linalg.norm(np.array([V[a] for a,_ in p])-np.roll(np.array([V[a] for a,_ in p]),1,0),axis=1)),1e-6) for p in polys])
print('total copied',copied,'stretched left',(R2>4*med).sum(),'low continuity (<0.5)',(sc<0.5).sum())
np.save('PU_mirror.npy',PU2)
r=json.load(open('/tmp/girl_geo.json')); P3=np.array(r['pos']).reshape(-1,3); UV3=np.array(r['uv']).reshape(-1,2)
out=np.zeros_like(UV3); o=0
for p in polys:
    n_=(len(p)-2)*3
    for jj in range(o,o+n_):
        dd=[np.linalg.norm(V[a]-P3[jj]) for a,_ in p]; cands=[kk for kk in range(len(p)) if dd[kk]<1e-3]
        k=min(cands,key=lambda kk: np.abs(PU0RAW[p[kk][1]]-UV3[jj]).sum())
        out[jj]=PU2[p[k][1]]
    o+=n_
out.astype('<f4').tofile('/home/claude/char3d/girl/uv_fixed3.bin')
