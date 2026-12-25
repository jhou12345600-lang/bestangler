import cv2, numpy as np
t=cv2.imread('/home/claude/char3d/girl/body1.png'); H,W=t.shape[:2]
b,g,r=[t[...,i].astype(int) for i in range(3)]
hsv=cv2.cvtColor(t,cv2.COLOR_BGR2HSV); h,s,v=[hsv[...,i].astype(int) for i in range(3)]
C=np.zeros((H,W),np.uint8)  # 0 bg
bg=t.max(2)<=3
jeans=(b>r+6)&~bg
pink=((h>=160)|(h<=4))&(s>70)&(v>60)&~bg
hair=(h>=14)&(h<=30)&(s>85)&(v>95)&(r-b>55)&~bg
skin=(h<=22)&(s>=35)&(v>100)&~hair&~pink&~bg
leather=~bg&~jeans&~pink&~hair&~skin
for k,m in enumerate([jeans,leather,pink,hair,skin],1): C[m]=k
# clean speckles
C2=cv2.medianBlur(C,5); C2[bg]=0
np.save('classmap.npy',C2)
pal=np.array([[255,0,255],[150,80,30],[40,40,40],[150,60,230],[60,200,255],[150,190,240]],np.uint8)
cv2.imwrite('/tmp/classmap.png',np.concatenate([t,pal[C2]],1))
