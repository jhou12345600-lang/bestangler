exec(open('uvfix2.py').read().split("# ---- repair")[0])
PU0=np.load('PU_mirror.npy')
Hs,lab=classes(PU0)
cent=np.array([np.mean([V[a] for a,_ in p],0) for p in polys])
def inbox(pi,UVS,x0,y0,x1,y1):
    us=np.array([UVS[i] for _,i in polys[pi]]); px=(us[:,0]%1)*600; py=(1-(us[:,1]%1))*600
    return ((px>=x0)&(px<=x1)&(py>=y0)&(py<=y1)).all()
protect=np.array([(inbox(pi,PU0,490,265,600,525) or inbox(pi,PU0,370,275,440,312)) and cent[pi][1]>5.95 for pi in range(len(polys))])  # face, eye
print('protected',protect.sum())
want=lab.copy()
for it in range(8):
    # components of equal label
    comp=-np.ones(len(polys),int); cid=0
    for s in range(len(polys)):
        if comp[s]>=0: continue
        st=[s]; comp[s]=cid
        while st:
            x=st.pop()
            for q in nbr[x]:
                if comp[q]<0 and want[q]==want[s]: comp[q]=cid; st.append(q)
        cid+=1
    changed=0
    for c in range(cid):
        mem=np.nonzero(comp==c)[0]
        if len(mem)>40 or protect[mem].any(): continue
        bl=[want[q] for x in mem for q in nbr[x] if comp[q]!=c]
        if not bl: continue
        cnt=np.bincount(bl,minlength=NC); maj=cnt.argmax()
        if maj!=want[mem[0]] and maj!=0 and cnt[maj]>=0.5*len(bl):
            want[mem]=maj; changed+=len(mem)
        elif want[mem[0]]==0 and maj!=0: want[mem]=maj; changed+=len(mem)
    print('iter',it,'relabelled',changed)
    if not changed: break
wrong=(want!=lab)
print('polys to retexture',wrong.sum())
np.save('sem_want.npy',want); np.save('sem_wrong.npy',wrong)
