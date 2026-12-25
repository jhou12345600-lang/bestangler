import cv2, numpy as np
t=cv2.imread('/home/claude/char3d/girl/body1.png'); bg=t.max(2)<=3
img=t.astype(np.float32); m=(~bg).astype(np.float32)
# erode islands by 1px first: their outermost pixels are anti-aliased against black
m=cv2.erode(m,np.ones((3,3),np.uint8))
img*=m[...,None]
filled=m.copy(); out=img.copy()
for i in range(200):
    s=cv2.blur(out*filled[...,None],(3,3)); w=cv2.blur(filled,(3,3))
    grow=(w>0)&(filled==0); out[grow]=s[grow]/w[grow][:,None]; filled=np.maximum(filled,(w>0).astype(np.float32))
    if filled.min()>0: break
pad=np.clip(out,0,255).astype(np.uint8)
up=cv2.resize(pad,None,fx=4,fy=4,interpolation=cv2.INTER_CUBIC)
bl=cv2.GaussianBlur(up,(0,0),3); sh=cv2.addWeighted(up,1.5,bl,-0.5,0)
sh=cv2.edgePreservingFilter(sh,flags=1,sigma_s=6,sigma_r=0.12)
bl2=cv2.GaussianBlur(sh,(0,0),1.3); sh=cv2.addWeighted(sh,1.3,bl2,-0.3,0)
cv2.imwrite('/home/claude/char3d/girl/body1_fix.png',sh)
# normal map from the luminance detail (cloth folds, leather creases, hair strands)
L=cv2.cvtColor(up,cv2.COLOR_BGR2GRAY).astype(np.float32)/255
hp=cv2.GaussianBlur(L-cv2.GaussianBlur(L,(0,0),12),(0,0),1.4)
gx=cv2.Sobel(hp,cv2.CV_32F,1,0,ksize=3); gy=cv2.Sobel(hp,cv2.CV_32F,0,1,ksize=3)
k=5.0; nx=-gx*k; ny=gy*k; nz=np.ones_like(nx); n=np.sqrt(nx*nx+ny*ny+nz*nz)
cv2.imwrite('/home/claude/char3d/girl/body1_n.png',((np.dstack([nz/n,ny/n,nx/n])*0.5+0.5)*255).astype(np.uint8))
cv2.imwrite('/tmp/texpad.jpg',cv2.resize(sh,(800,800)))
