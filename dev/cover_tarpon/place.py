import numpy as np, cv2, json, sys
# python3 place.py render.png mx my tx ty preview.jpg [bg.png]  -> /tmp/fish_warp.png (full-res BGRA)
rp=sys.argv[1]; mx,my,tx,ty=map(float,sys.argv[2:6]); out=sys.argv[6]
bg=cv2.imread(sys.argv[7] if len(sys.argv)>7 else 'cover_orig.png'); H,W=bg.shape[:2]; S=W/720
f=cv2.imread(rp,cv2.IMREAD_UNCHANGED); pts=json.load(open(rp+'.json'))
M0=(np.array(pts['joint19'])+np.array(pts['joint22']))/2; T0=np.array(pts['joint15'])
M1=np.array([mx,my])*S; T1=np.array([tx,ty])*S
v0=T0-M0; v1=T1-M1; s=np.linalg.norm(v1)/np.linalg.norm(v0); a=np.arctan2(v1[1],v1[0])-np.arctan2(v0[1],v0[0])
c,sn=np.cos(a)*s,np.sin(a)*s; A=np.array([[c,-sn,0],[sn,c,0]]); A[:,2]=M1-A[:,:2]@M0
print('scale',s,'rot deg',np.degrees(a))
# premultiply before warping so the edge does not pick up the black transparent colour
fp=f.astype(np.float32); fp[...,:3]*=fp[...,3:4]/255
fw=cv2.warpAffine(fp,A,(W,H),flags=cv2.INTER_AREA if s<1 else cv2.INTER_LANCZOS4,borderValue=(0,0,0,0))
al=np.clip(fw[...,3:4],0,255); rgb=np.where(al>0,fw[...,:3]*255/np.maximum(al,1e-3),0)
fw=np.dstack([np.clip(rgb,0,255),al]).astype(np.uint8)
cv2.imwrite('/tmp/fish_warp.png',fw)
a1=fw[...,3:4]/255.; comp=bg*(1-a1)+fw[...,:3]*a1
cv2.imwrite(out,cv2.resize(comp.astype(np.uint8),(540,960)))
