import numpy as np, xatlas, time
d=np.load('girl3d_mesh.npz'); P=d['P']; nt=len(P)//3
key=np.round(P*1e5).astype(np.int64)
_,inv,=np.unique(key,axis=0,return_inverse=True)[0:2], None
u,inv=np.unique(key,axis=0,return_inverse=True)
V=np.zeros((len(u),3),np.float32)
V[inv.ravel()]=P
F=inv.ravel().reshape(nt,3).astype(np.uint32)
t=time.time()
atlas=xatlas.Atlas(); atlas.add_mesh(V,F)
co=xatlas.ChartOptions(); co.max_iterations=4
po=xatlas.PackOptions(); po.resolution=2048; po.padding=6; po.bilinear=True; po.rotate_charts=True
atlas.generate(co,po)
vmap,ind,uvs=atlas[0]
print('charts',atlas.chart_count,'atlas',atlas.width,atlas.height,'verts',len(vmap),'t',time.time()-t)
# new per-corner uv in the original triangle order
NUV=uvs[ind.ravel()]   # (nt*3,2) in 0..1
# check faces correspond: vmap[ind] should equal F
assert (vmap[ind]==F).all()
np.save('new_uv.npy',NUV.astype(np.float32))
