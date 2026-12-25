# Composite the tarpon onto the rebuilt cover: grade, rim light, waterline, splash, drops, glints, lure on top.
import numpy as np, cv2, cairocffi as cairo, math
S=2
bg=cv2.imread('bg2.png'); H,W=bg.shape[:2]
fw=cv2.imread('fish_warp.png',cv2.IMREAD_UNCHANGED)
fa=fw[...,3].astype(np.float32)/255; frgb=fw[...,:3].astype(np.float32)
rng=np.random.default_rng(7)
yy,xx=np.mgrid[0:H,0:W]
# grade to the warm sunset plate
f=frgb/255.
f=np.clip((f-0.5)*1.12+0.5,0,1)
g=f.mean(axis=2,keepdims=True); f=np.clip(g+(f-g)*1.0,0,1)
f=f*np.array([0.97,1.0,1.03])
# warm rim light from the sun (upper left)
rim=cv2.GaussianBlur(np.clip(fa-cv2.warpAffine(fa,np.float32([[1,0,9],[0,1,7]]),(W,H)),0,1),(0,0),2.2)*fa
rim2=cv2.GaussianBlur(np.clip(fa-cv2.warpAffine(fa,np.float32([[1,0,26],[0,1,20]]),(W,H)),0,1),(0,0),8)*fa
rimfade=np.clip((940*S-yy)/(80*S),0,1)
f=f+((rim*0.75+rim2*0.22)*rimfade)[...,None]*np.array([0.62,0.86,1.0])
shd=cv2.GaussianBlur(np.clip(fa-cv2.warpAffine(fa,np.float32([[1,0,-30],[0,1,-10]]),(W,H)),0,1),(0,0),14)*fa
f=np.clip(f*(1-shd[...,None]*0.28),0,1)*255
# waterline: the fish leaves the water here
def yw(x): return 1032+7*np.sin(x/19.0)+5*np.sin(x/7.3+2)
wl=yw(xx/S)*S
fa2=fa*np.clip(1-(yy-wl)/(22*S),0,1)**1.5
out=bg.astype(np.float32)*(1-fa2[...,None])+f*fa2[...,None]
# cairo layer
surf=cairo.ImageSurface(cairo.FORMAT_ARGB32,W,H); cr=cairo.Context(surf)
cols=np.nonzero(fa[int(1032*S)-4]>0.5)[0]
x0,x1=(cols.min()/S,cols.max()/S)
print('fish span at waterline',x0,x1)
def ell(x,y,rx,ry,ang,rgba):
    cr.save(); cr.translate(x*S,y*S); cr.rotate(ang); cr.scale(rx*S,ry*S); cr.arc(0,0,1,0,2*math.pi); cr.restore(); cr.set_source_rgba(*rgba); cr.fill()
for i in range(160):   # a few foam bubbles right at the body
    x=rng.uniform(x0+5,x1-5); y=yw(x)+rng.normal(0,4)-rng.exponential(4)
    r=rng.uniform(1.2,3.5); ell(x,y,r*1.4,r,rng.uniform(-.3,.3),(0.95,0.99,1.0,rng.uniform(.2,.45)))
def streak(xs,ys,vx,vy,L,w,a):
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    pts=[(xs+vx*t,ys+vy*t+30*t*t) for t in np.linspace(0,L,12)]
    for k in range(len(pts)-1):
        q=k/(len(pts)-1); cr.set_line_width(max(.6,w*(1-q*.8))*S)
        cr.set_source_rgba(0.95,0.99,1,a*(1-q*.7)); cr.move_to(pts[k][0]*S,pts[k][1]*S); cr.line_to(pts[k+1][0]*S,pts[k+1][1]*S); cr.stroke()
for side,xb in [(-1,x0),(1,x1)]:   # splash thrown up on both sides
    for i in range(110):
        ys=yw(xb)+rng.uniform(-6,4); xs=xb+side*rng.uniform(-10,14)
        vx=side*rng.uniform(15,120); vy=-rng.uniform(70,230)
        streak(xs,ys,vx,vy,rng.uniform(.35,.9),rng.uniform(1,3.5),rng.uniform(.25,.65))
        t=rng.uniform(.4,1.1); r=rng.uniform(1.2,3.6)
        ell(xs+vx*t,ys+vy*t+30*t*t,r,r*1.25,0,(0.9,0.97,1,rng.uniform(.5,.9)))
sil=fa>0.5
ys_,xs_=np.nonzero(sil[::8,::8]); ys_*=8; xs_*=8
for i in range(260):   # drops shaken off the fish
    k=rng.integers(len(ys_)); y=ys_[k]/S; x=xs_[k]/S
    if y>1010: continue
    ang=rng.uniform(0,2*math.pi); dist=rng.exponential(28)+6
    dx=x+math.cos(ang)*dist; dy=y+math.sin(ang)*dist
    if dy<482 and dx<612: continue                     # keep the logo clean
    if fa[int(min(H-1,max(0,dy*S))),int(min(W-1,max(0,dx*S)))]>0.3: continue
    r=rng.uniform(.8,3.2)
    ell(dx,dy,r,r*1.2,0,(0.85,0.95,1,rng.uniform(.35,.8))); ell(dx-r*.3,dy-r*.35,r*.35,r*.35,0,(1,1,1,.9))
for i in range(420):   # beads of water on the body
    k=rng.integers(len(ys_)); y=ys_[k]/S+rng.uniform(-3,3); x=xs_[k]/S+rng.uniform(-3,3)
    if y>1025 or fa[int(y*S),int(x*S)]<0.95: continue
    r=rng.uniform(.6,2.0)
    ell(x,y+r*.25,r,r*1.1,0,(0.15,0.2,0.22,.25)); ell(x,y,r,r*1.05,0,(0.9,0.97,1,.35)); ell(x-r*.3,y-r*.35,r*.38,r*.38,0,(1,1,1,.95))
for i in range(40):    # water running down the flanks
    k=rng.integers(len(ys_)); y=ys_[k]/S; x=xs_[k]/S
    if y>980: continue
    L=rng.uniform(15,55); cr.set_line_width(rng.uniform(.8,2)*S); cr.set_source_rgba(1,1,1,rng.uniform(.12,.3))
    cr.move_to(x*S,y*S); cr.curve_to((x+2)*S,(y+L*.4)*S,(x-2)*S,(y+L*.7)*S,(x+1)*S,(y+L)*S); cr.stroke()
surf.flush()
# noise foam: irregular white water hugging the waterline, strongest at the body
def nz(sig): return cv2.resize(cv2.GaussianBlur(rng.normal(0,1,(H//4,W//4)).astype(np.float32),(0,0),sig/4),(W,H))
N=nz(12)*0.45+nz(5)*0.35+nz(2.2)*0.2; N=N/N.std()
dy=(yy-wl)/S
body=np.clip(1-np.maximum(0,np.maximum(x0*S-xx,xx-x1*S))/(60*S),0,1)
band=np.exp(-((dy+4)/9.0)**2)*body+np.exp(-((dy+2)/16.0)**2)*body*0.5
foam=np.clip((N*0.8+band*1.9-1.25)*1.6,0,1)*np.clip(band*1.6,0,1)
wtex=cv2.cvtColor(bg,cv2.COLOR_BGR2GRAY).astype(np.float32)/255
foam=np.clip(foam*(0.65+0.6*wtex),0,0.97)
foam=cv2.GaussianBlur(foam,(0,0),1.2)
fcol=np.array([248,250,240],np.float32)

ov=np.ndarray((H,W,4),np.uint8,surf.get_data()).astype(np.float32)/255
out=out*(1-foam[...,None])+fcol*foam[...,None]
out=out*(1-ov[...,3:4])+ov[...,:3]*255
# star glints like the original art
lum=cv2.cvtColor(np.clip(out,0,255).astype(np.uint8),cv2.COLOR_BGR2GRAY)
cand=(lum>235)&(fa>0.6)&(yy<1000*S)
cy,cx=np.nonzero(cand[::6,::6]); cy*=6; cx*=6
glint=np.zeros((H,W),np.float32)
for k in (rng.choice(len(cy),size=min(14,len(cy)),replace=False) if len(cy) else []):
    y,x=cy[k],cx[k]; s=rng.uniform(10,26)*S/2
    for ang in (0,math.pi/2):
        for t in np.linspace(-1,1,int(s*2)):
            px=int(x+math.cos(ang)*t*s); py=int(y+math.sin(ang)*t*s)
            if 0<=px<W and 0<=py<H: glint[py,px]=max(glint[py,px],(1-abs(t))**2.2)
glint=cv2.GaussianBlur(glint,(0,0),1.1)*2.2+cv2.GaussianBlur(glint,(0,0),5)*1.2
out=out+glint[...,None]*np.array([235,250,255])*0.9
# lure stays in front of the fish, with a soft shadow on it
orig=cv2.imread('cover_orig.png')
lm=cv2.resize(cv2.imread('mask_lure_clean.png',0),(W,H),interpolation=cv2.INTER_LINEAR).astype(np.float32)/255
lm=cv2.GaussianBlur(np.clip((lm-.35)*3,0,1),(0,0),.8)
lsh=cv2.GaussianBlur(cv2.warpAffine(lm,np.float32([[1,0,10],[0,1,8]]),(W,H)),(0,0),5)*fa*0.45
out=out*(1-lsh[...,None]); out=out*(1-lm[...,None])+orig.astype(np.float32)*lm[...,None]
out=np.clip(out,0,255).astype(np.uint8)
cv2.imwrite('cover_new.png',out)
cv2.imwrite('/tmp/cn.jpg',cv2.resize(out,(540,960)),[cv2.IMWRITE_JPEG_QUALITY,92])
cv2.imwrite('/tmp/cn_head.jpg',out[850:1550,800:1400])
cv2.imwrite('/tmp/cn_water.jpg',out[1700:2200,600:1400])
