import numpy as np, cv2
d=np.load('girl3d_mesh.npz'); P,UV,N,SI,SW,B=d['P'],d['UV'],d['N'],d['SI'],d['SW'],list(d['bones'])
NUV=np.load('new_uv.npy'); S=2048; nt=len(P)//3
import json, os
if os.path.exists('/home/claude/char3d/girl/deflate.json'):
    P=P.copy()
    for k,v in json.load(open('/home/claude/char3d/girl/deflate.json')).items(): P[int(k)]=v
tri=np.full((S,S),-1,np.int32); bary=np.zeros((S,S,3),np.float32)
for t in range(nt):
    uv=NUV[t*3:t*3+3]*S
    x0,y0=np.floor(uv.min(0)).astype(int)-1; x1,y1=np.ceil(uv.max(0)).astype(int)+1
    x0=max(x0,0); y0=max(y0,0); x1=min(x1,S-1); y1=min(y1,S-1)
    ys,xs=np.mgrid[y0:y1+1,x0:x1+1]; px=np.stack([xs+.5,ys+.5],-1).reshape(-1,2)
    a,b,c=uv; M=np.array([b-a,c-a]).T
    if abs(np.linalg.det(M))<1e-12: continue
    l=np.linalg.solve(M,(px-a).T).T; w=np.c_[1-l.sum(1),l]
    ins=(w>=-1e-4).all(1); q=px[ins].astype(int)
    tri[q[:,1],q[:,0]]=t; bary[q[:,1],q[:,0]]=w[ins]
cov=tri>=0
# dilate coverage by 4 px (padding) using nearest triangle with extrapolated barycentrics
for it in range(6):
    m=(tri<0); k=np.ones((3,3),np.uint8)
    dil=cv2.dilate((tri+1).astype(np.float32),k)  # takes max id; good enough for padding
    grow=m&(dil>0); ys,xs=np.nonzero(grow); tt=(dil[ys,xs]-1).astype(int)
    for y,x,t in zip(ys,xs,tt):
        uv=NUV[t*3:t*3+3]*S; a,b,c=uv; M=np.array([b-a,c-a]).T
        l=np.linalg.solve(M,np.array([x+.5,y+.5])-a); bary[y,x]=[1-l.sum(),l[0],l[1]]; tri[y,x]=t
T=np.clip(tri,0,None); w=bary
def interp(A):  # per-corner attribute (nt*3,k)
    A=A.reshape(nt,3,-1); return (A[T]*w[...,None]).sum(2)
OUV=interp(UV); POS=interp(P); NRM=interp(N)
# dominant bone per triangle
dom=np.zeros(nt,int)
for t in range(nt):
    acc={}
    for k in range(3):
        for j in range(4): acc[SI[t*3+k,j]]=acc.get(SI[t*3+k,j],0)+SW[t*3+k,j]
    dom[t]=max(acc,key=acc.get)
PART=dom[T]; PART[tri<0]=-1
tex=cv2.imread('/home/claude/char3d/girl/body1_fix.png'); TS=tex.shape[0]
mx=(OUV[...,0]*TS-.5).astype(np.float32); my=(OUV[...,1]*TS-.5).astype(np.float32)
base=cv2.remap(tex,mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
C=np.load('/home/claude/work/girl/classmap.npy').copy(); yy,xx=np.mgrid[0:600,0:600]; C[(C==1)&~((xx<230)&(yy<445))]=2
CL=C[np.clip((OUV[...,1]*600).astype(int),0,599),np.clip((OUV[...,0]*600).astype(int),0,599)]
base[tri<0]=0
cv2.imwrite('base2048.png',base)
np.savez_compressed('maps2048.npz',pos=POS.astype(np.float32),nrm=NRM.astype(np.float32),part=PART.astype(np.int16),cls=CL.astype(np.uint8),cov=(tri>=0),bones=np.array(B))
cv2.imwrite('/tmp/base2048.jpg',cv2.resize(base,(1024,1024)))
print('ok', (tri>=0).mean())
