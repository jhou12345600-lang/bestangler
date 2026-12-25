import numpy as np, cv2
d=np.load('girl3d_mesh.npz'); P,UV,N=d['P'],d['UV'],d['N']
C=np.load('/home/claude/work/girl/classmap.npy').copy(); yy,xx=np.mgrid[0:600,0:600]
C[(C==1)&~((xx<230)&(yy<445))]=2
nt=len(P)//3; cen=P.reshape(nt,3,3).mean(1); uvc=UV.reshape(nt,3,2).mean(1)
cls=C[np.clip((uvc[:,1]*600).astype(int),0,599),np.clip((uvc[:,0]*600).astype(int),0,599)]
fn=np.cross(P.reshape(nt,3,3)[:,1]-P.reshape(nt,3,3)[:,0],P.reshape(nt,3,3)[:,2]-P.reshape(nt,3,3)[:,0]); fn/=np.linalg.norm(fn,axis=1,keepdims=True)+1e-9
np.savez('tri_info.npz',cen=cen,cls=cls,fn=fn)
