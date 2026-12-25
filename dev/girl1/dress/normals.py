# normal map from the final painted texture; flat on the face (the card face is a drawing: no fake relief)
import sys, numpy as np, cv2
CID=sys.argv[1]
M=np.load('/home/claude/work/dress/maps2048.npz'); CLS=M['cls']; PART=M['part']; BN=[str(b) for b in M['bones']]
pad=cv2.imread(f'/home/claude/char3d/girl/{CID}_tex.png')
L=cv2.cvtColor(pad,cv2.COLOR_BGR2GRAY).astype(np.float32)/255
hp=cv2.GaussianBlur(L-cv2.GaussianBlur(L,(0,0),10),(0,0),1.2)
gx=cv2.Sobel(hp,cv2.CV_32F,1,0,ksize=3); gy=cv2.Sobel(hp,cv2.CV_32F,0,1,ksize=3); k=4.0
face=(PART==BN.index('Head'))&(CLS!=4)
face=cv2.GaussianBlur(face.astype(np.float32),(0,0),4)
gx*=1-face; gy*=1-face
nx,ny,nz=-gx*k,-gy*k,np.ones_like(gx); n=np.sqrt(nx*nx+ny*ny+nz*nz)
cv2.imwrite(f'/home/claude/char3d/girl/{CID}_n.png',((np.dstack([nz/n,ny/n,nx/n])*.5+.5)*255).astype(np.uint8))
print(CID,'normals ok')
