# Remove the old cover fish and rebuild the background behind the new tarpon.
import numpy as np, cv2, subprocess
im=cv2.cvtColor(cv2.imread('cover_orig.png'),cv2.COLOR_BGR2RGB); H,W=im.shape[:2]; S=2
yy,xx=np.mgrid[0:H,0:W]/S
def R(x0,y0,x1,y1): return (xx>=x0)&(xx<x1)&(yy>=y0)&(yy<y1)
up=lambda m: cv2.resize(m,(W,H),interpolation=cv2.INTER_LINEAR)
# ---- hole = old fish (two SAM masks), dilated, never touching the logo; plus stray fish-coloured specks nearby
m=np.maximum(cv2.imread('mask_sam.png',0),cv2.imread('mask_sam2.png',0))
hole=up(m)>100
hole=cv2.dilate(hole.astype(np.uint8),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(17,17)))>0
hole&=~R(110,0,610,478)
bgr=cv2.cvtColor(im,cv2.COLOR_RGB2BGR); hsv=cv2.cvtColor(bgr,cv2.COLOR_BGR2HSV); hh,ss,vv=[hsv[...,i].astype(int) for i in range(3)]
fishcol=((hh>=5)&(hh<=40)&(ss>90)&(vv>40))|((hh<=25)&(ss>60)&(vv<110)&(vv>15))
near=cv2.dilate(hole.astype(np.uint8),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(161,161)))>0
lure=cv2.dilate(up(cv2.imread('mask_lure_clean.png',0)),np.ones((15,15),np.uint8))>127
girl=cv2.dilate(up(cv2.imread('mask_girl.png',0)),np.ones((31,31),np.uint8))>127
cand=fishcol&near&~hole&(xx>330)&(yy>440)&(yy<1100)&~lure&~girl&~R(0,0,610,478)
cand=cv2.dilate(cand.astype(np.uint8),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(9,9)))>0
hole|=cand
# keep the original white-water splash on the right (it suits the new leap); only the old fish body goes
spl=R(585,380,720,690)&(((vv>175)&(ss<70)&~((hh>=15)&(hh<=50)&(ss>35)))|((hh>=70)&(hh<=100)&(ss>70)))
spl=cv2.morphologyEx(spl.astype(np.uint8),cv2.MORPH_OPEN,np.ones((3,3),np.uint8))
spl=cv2.morphologyEx(spl,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(7,7)))>0
hole&=~spl
cand2=R(540,440,720,1000)&(hh>=8)&(hh<=45)&(ss>45)&(vv<235)&~lure
cand2=cv2.dilate(cand2.astype(np.uint8),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(11,11)))>0
hole|=cand2
# hole fragments that are tiny after that: fill them anyway (cheap)  -- re-dilate slightly so fish edges go
hole=cv2.dilate(hole.astype(np.uint8),np.ones((5,5),np.uint8))>0
hole&=~R(110,0,610,478)
lipzone=R(455,468,612,481)|R(489,440,612,481)
lip=lipzone&(hh>=12)&(hh<=42)&(ss>90)&(vv>90)
lip=(cv2.dilate(lip.astype(np.uint8),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(7,7)))>0)&lipzone&~((hh<=10)|(hh>=160))
hole|=lip
np.save('hole_final.npy',hole)
# ---- allowed patch sources
al=np.full((1280,720),255,np.uint8)
cv2.rectangle(al,(110,0),(610,475),0,-1)
g=cv2.dilate(((cv2.imread('mask_girl.png',0))>127).astype(np.uint8)*255,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(51,51))); al[g>0]=0
cv2.rectangle(al,(50,420),(240,570),0,-1)
cv2.polylines(al,[np.array([(720,35),(640,60),(550,120),(460,240),(330,420),(250,560)],np.int32)],False,0,16); cv2.line(al,(722,225),(578,428),0,12)
l=cv2.dilate(((cv2.imread('mask_lure_clean.png',0))>127).astype(np.uint8)*255,np.ones((25,25),np.uint8)); al[l>0]=0
cv2.line(al,(255,555),(100,775),0,46); cv2.rectangle(al,(150,560),(300,700),0,-1)
gm=cv2.imread('mask_girl.png',0)>127; hull=cv2.convexHull(cv2.findNonZero(gm.astype(np.uint8)))
hm=np.zeros((1280,720),np.uint8); cv2.fillConvexPoly(hm,hull,255); hm=cv2.dilate(hm,np.ones((21,21),np.uint8))
al[hm>0]=0
al0=(cv2.resize(al,(W,H),interpolation=cv2.INTER_NEAREST)>0)&~hole
al0&=~(cv2.dilate((fishcol&(xx>300)).astype(np.uint8),np.ones((9,9),np.uint8))>0)
fish=cv2.imread('fish_warp.png',cv2.IMREAD_UNCHANGED)[...,3]
fishcore=cv2.erode((fish>200).astype(np.uint8),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(25,25)))>0
need=hole&~(fishcore&(yy<1012))
ridge=lambda x: 525+(x-290)*(85/160.)+9*np.sin(x/9.0)+6*np.sin(x/3.7+1)
left=xx<505
Zsky=need&left&(yy<ridge(xx))
Zfor=need&left&~Zsky&(yy<870)
Zright=need&~left&(yy<880)
Zbot=need&~Zsky&~Zfor&~Zright
cur=im.copy()
def pm(remaining,src,sharp,minh=300):
    cur.tofile('pm/img.rgb'); (remaining.astype(np.uint8)*255).tofile('pm/hole.u8'); (src.astype(np.uint8)*255).tofile('pm/allow.u8')
    subprocess.run(['./pm',str(W),str(H),'img.rgb','hole.u8','allow.u8','out.rgb',str(minh),sharp],cwd='pm',check=True,stderr=subprocess.DEVNULL)
    return np.fromfile('pm/out.rgb',np.uint8).reshape(H,W,3)
def pushpull(img,mask):
    lv=[(img.astype(np.float32)*(~mask)[...,None], (~mask).astype(np.float32))]
    while lv[-1][1].shape[0]>8:
        a,w=lv[-1]; lv.append((cv2.resize(a,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA),cv2.resize(w,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA)))
    a,w=lv[-1]; col=a/np.maximum(w,1e-6)[...,None]
    for a,w in reversed(lv[:-1]):
        col=cv2.resize(col,(a.shape[1],a.shape[0]),interpolation=cv2.INTER_LINEAR); c=a/np.maximum(w,1e-6)[...,None]
        ww=np.clip(w,0,1)[...,None]; col=c*ww+col*(1-ww)
    return col
def quilt(srcmask,zone,img,T=72,step=48,seed=1):
    rng=np.random.default_rng(seed)
    ok=cv2.erode(srcmask.astype(np.uint8),np.ones((T,T),np.uint8))>0
    cy,cx=np.nonzero(ok[T//2:-T//2,T//2:-T//2]); cy=cy+T//2; cx=cx+T//2
    hp=img.astype(np.float32)-cv2.GaussianBlur(img.astype(np.float32),(0,0),10)
    acc=np.zeros((H,W,3),np.float32); wacc=np.zeros((H,W),np.float32)
    win=np.outer(np.hanning(T),np.hanning(T)).astype(np.float32)+1e-3
    ys,xs=np.nonzero(cv2.dilate(zone.astype(np.uint8),np.ones((T,T),np.uint8)))
    for y in range(max(0,ys.min()-T//2),min(H-T,ys.max()),step):
        for x in range(max(0,xs.min()-T//2),min(W-T,xs.max()),step):
            if not zone[y:y+T,x:x+T].any(): continue
            k=rng.integers(len(cy)); sy,sx=cy[k]-T//2,cx[k]-T//2
            t=hp[sy:sy+T,sx:sx+T]
            if rng.random()<.5: t=t[:,::-1]
            acc[y:y+T,x:x+T]+=t*win[...,None]; wacc[y:y+T,x:x+T]+=win
    return acc/np.maximum(wacc,1e-6)[...,None]
remaining=hole.copy()
# 1 forest between the girl and the fish: low frequencies from nearby forest + quilted real foliage detail
lumO=cv2.cvtColor(im,cv2.COLOR_RGB2GRAY)
gd=cv2.dilate(up(cv2.imread('mask_girl.png',0)),np.ones((25,25),np.uint8))>127
fsrc=((al0&R(0,420,345,840))|(R(262,560,345,830)&~gd&~hole))&(lumO<165)
kn=(~hole)&~(cv2.resize(hm,(W,H))>0)&R(250,480,420,860)&(lumO<170)&~gd&(hh>25)&(ss>60)
low=cv2.GaussianBlur(pushpull(cv2.GaussianBlur(cur,(0,0),3),~(fsrc|kn)),(0,0),14)
fo=np.clip(low+quilt(fsrc,Zfor,cur)*1.15,0,255).astype(np.uint8)
cur[Zfor]=fo[Zfor]; remaining&=~Zfor
# 2 hazy sky above the ridge
lum=cv2.cvtColor(cur,cv2.COLOR_RGB2GRAY)
known=(~remaining)&(lum>150)&~R(110,0,610,436)&~Zfor
rng=np.random.default_rng(3)
noise=cv2.resize(cv2.GaussianBlur(rng.normal(0,1,(H//2,W//2)).astype(np.float32),(0,0),5)*10,(W,H))
sk=np.clip(pushpull(cur,~known)+noise[...,None],0,255)
cur[Zsky]=sk[Zsky].astype(np.uint8); remaining&=~Zsky
# 3 right side: sky and the splash curtain, from the right column
o=pm(remaining,al0&R(540,0,720,1280)&~remaining,'1.0')
skysrc=al0&R(560,0,720,440)&~remaining
det=quilt(skysrc,Zright&(yy<820),o,T=96,step=64,seed=5)
o=np.clip(o.astype(np.float32)+det*0.9*np.clip((820-yy)/60,0,1)[...,None],0,255).astype(np.uint8)
cur[Zright]=o[Zright]; remaining&=~Zright
# 4 water at the bottom
# real water texture from lower in the picture, shifted up (same river surface, a little closer)
o=cur.copy()
for sh in (360,260,180):
    srcok=np.zeros((H,W),bool); srcok[:H-sh]=~hole[sh:]
    shifted=np.zeros_like(cur); shifted[:H-sh]=cur[sh:]
    o[srcok&Zbot]=shifted[srcok&Zbot]
left_=Zbot.copy()
for sh in (360,260,180): left_[:H-sh]&=hole[sh:]
if left_.any():
    o2=pm(remaining,al0&(R(0,860,720,1280)&~R(0,830,345,1010))&~remaining,'0.3'); o[left_]=o2[left_]
wz=cv2.GaussianBlur(Zbot.astype(np.float32),(0,0),6)[...,None]
cur=(cur*(1-wz)+o*wz).astype(np.uint8); remaining&=~Zbot
fillall=pushpull(cur,remaining); cur[remaining]=fillall[remaining].astype(np.uint8)
# feather the seams between zones
zid=np.zeros((H,W),np.uint8)
for i,Z in enumerate([Zsky,Zfor,Zright,Zbot],1): zid[Z]=i
edge=(cv2.morphologyEx(zid,cv2.MORPH_GRADIENT,np.ones((3,3),np.uint8))>0)&need
band=cv2.dilate(edge.astype(np.uint8),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(15,15)))>0
bl=cv2.GaussianBlur(cur,(0,0),4); wgt=cv2.GaussianBlur(band.astype(np.float32),(0,0),5)[...,None]
cur=(cur*(1-wgt)+bl*wgt).astype(np.uint8)
# wide, soft blend where the left haze meets the right sky
sb=need&(np.abs(xx-505)<45)&(yy<880)
wsb=cv2.GaussianBlur(sb.astype(np.float32),(0,0),14)[...,None]*need[...,None]
big=cv2.GaussianBlur(cur,(0,0),22)
cur=(cur*(1-wsb)+big*wsb).astype(np.uint8)
cv2.imwrite('bg2.png',cv2.cvtColor(cur,cv2.COLOR_RGB2BGR))
print('ok')
