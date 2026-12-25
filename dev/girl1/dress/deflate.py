# Shape fixes on the girl1 body for tops without a jacket: flatten the stand-up collar onto the neck, slim the puffed sleeves to
# the arm, and smooth the jacket's shoulder spikes (Taubin smoothing on the welded surface).  -> girl/deflate.json {corner: xyz}
import numpy as np, json
d=np.load('girl3d_mesh.npz'); P=d['P'].astype(np.float64); t=np.load('tri_info.npz'); cls,cen=t['cls'],t['cen']; nt=len(P)//3
SI,SW,names=d['SI'],d['SW'],list(d['bones'])
B={'L_UpperArm':np.array([0.15,1.411,-0.023]),'L_Forearm':np.array([0.321,1.255,-0.025]),'R_UpperArm':np.array([-0.148,1.408,-0.024]),'R_Forearm':np.array([-0.319,1.252,-0.026])}
NECK=np.array([0.002,1.46,-0.031])
dom=np.zeros(nt,int)
for i in range(nt):
    acc={}
    for k in range(3):
        for j in range(4): acc[SI[i*3+k,j]]=acc.get(SI[i*3+k,j],0)+SW[i*3+k,j]
    dom[i]=max(acc,key=acc.get)
key=np.round(P*1e5).astype(np.int64); u,inv=np.unique(key,axis=0,return_inverse=True); inv=inv.ravel()
V=np.zeros((len(u),3)); V[inv]=P; nv=len(V)
nbr=[set() for _ in range(nv)]
for i in range(nt):
    a,b,c=inv[i*3:i*3+3]; nbr[a]|={b,c}; nbr[b]|={a,c}; nbr[c]|={a,b}
nm=[names[k] for k in dom]
collar=set(); sleeve={}; shoulder=set()
for i in range(nt):
    if cls[i]!=2: continue
    vs=inv[i*3:i*3+3]
    if cen[i,1]>1.40 and abs(cen[i,0])<0.17 and nm[i] in ('Neck','Spine2','Head','L_Clavicle','R_Clavicle'): collar|=set(vs)
    if nm[i].endswith('UpperArm') or nm[i].endswith('Clavicle'):
        for v in vs: sleeve[v]=nm[i][:2]
    if cen[i,1]>1.30 and cen[i,1]<1.47 and abs(cen[i,0])>0.09 and nm[i]!='Head': shoulder|=set(vs)
V0=V.copy()
# 2 sleeves -> close to the upper arm
for v,s in sleeve.items():
    a,b=B[s+'UpperArm'],B[s+'Forearm']; a2=a+(a-b)*.3; ab=b-a2; p=V[v]
    tt=np.clip(np.dot(p-a2,ab)/np.dot(ab,ab),0,1); c=a2+ab*tt; dv=p-c; dd=np.linalg.norm(dv); rt=.037 if tt>.15 else .05
    if dd>rt: V[v]=c+dv/dd*(rt+.12*(dd-rt))
# 3 Taubin smoothing over collar + sleeves + shoulders (boundary of the region held)
headv=set()
for i in range(nt):
    if nm[i]=='Head' or cls[i]==4 or cen[i,1]>1.50: headv|=set(inv[i*3:i*3+3])
collar-=headv; shoulder-=headv
for v in list(sleeve):
    if v in headv: del sleeve[v]
region=np.array(sorted(collar|set(sleeve)|shoulder))
inreg=np.zeros(nv,bool); inreg[region]=True
# 1 collar -> down onto the neck base
for v in collar:
    p=V[v]; y=min(p[1],1.452); r=np.hypot(p[0]-NECK[0],p[2]-NECK[2]); r2=min(r,0.07)
    if r>1e-6: V[v]=[NECK[0]+(p[0]-NECK[0])*r2/r, y, NECK[2]+(p[2]-NECK[2])*r2/r]

for it in range(12):
    for lam in (.55,-.57):
        L=np.zeros_like(V)
        for v in region:
            nb=list(nbr[v]); L[v]=V[nb].mean(0)-V[v]
        V[inreg]+=lam*L[inreg]
# 4 lift the girl1 bangs a little so the eyes (painted from the card) are not cut off
bang=set()
for i in range(nt):
    if cls[i]==4 and cen[i,2]>0.03 and 1.585<cen[i,1]<1.66: bang|=set(inv[i*3:i*3+3])
for v in bang:
    y=V[v,1]
    if y<1.645: V[v,1]+=0.009*max(0,1-(y-1.60)/0.045)
moved=np.linalg.norm(V-V0,axis=1)>1e-5
out={int(j):V[inv[j]].tolist() for j in range(len(P)) if moved[inv[j]]}
print('collar',len(collar),'sleeve',len(sleeve),'shoulder',len(shoulder),'moved verts',int(moved.sum()),'corners',len(out))
json.dump(out,open('/home/claude/char3d/girl/deflate.json','w'))
