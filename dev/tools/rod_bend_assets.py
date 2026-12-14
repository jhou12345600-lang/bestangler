"""Fight-pose rods that bend with the fish (官方 2026-12-09 reference video: the rod arcs over toward the fish and sways
with it). For every fight frame of every angler atlas this finds the rod above the hand, straightens it into a strip
(img/rodstrips.webp) and records where it sat (meta.rod), so the game can erase the drawn rod and lay the strip back
along a curve that follows the line tension and where the fish is.
python3 -I rod_bend_assets.py OUT_DIR"""
import sys
OUT = sys.argv[1].rstrip('/') + '/'
import json, numpy as np, math, hashlib
from PIL import Image
_cache={}
def atlas(key):
    if key not in _cache: _cache[key]=np.array(Image.open(OUT+m['img'][key]['f']).convert('RGBA'))
    return _cache[key]
def frame(key,n):
    meta=m['meta']['ang'][key]; f=meta['fr'][str(n)]
    A=atlas(key); sx,sy,sw,sh=[int(round(v)) for v in f[:4]]
    return A[sy:sy+sh, sx:sx+sw].copy(), f, meta['s']
def trace(img, tip, dbg=False, start_dir=None, snap=True):
    """walk down the rod from its tip; returns centreline points (x,y), widths, and index where the hand starts"""
    al=img[:,:,3].astype(float)
    H,W=al.shape
    def run(p, d):   # opaque run across the rod through p, perpendicular to d
        nx,ny=-d[1],d[0]; vals=[]
        for k in range(-24,25):
            x=int(round(p[0]+nx*k)); y=int(round(p[1]+ny*k))
            vals.append(al[y,x] if 0<=x<W and 0<=y<H else 0)
        vals=np.array(vals); c=24
        if vals[c]<22:
            near=[k for k in range(49) if vals[k]>=22]
            if not near: return None
            c=min(near,key=lambda k:abs(k-24))
            if abs(c-24)>6: return None
        a=c
        while a>0 and vals[a-1]>=22: a-=1
        b=c
        while b<48 and vals[b+1]>=22: b+=1
        mid=(a+b)/2-24
        return (p[0]+nx*mid, p[1]+ny*mid), b-a+1
    # start a little below the tip, find the rod's direction
    p=np.array(tip,float)
    # the tip mark may sit just off the rod: snap to the nearest opaque pixel
    if snap: ys,xs=np.nonzero(al>60); i=np.argmin((xs-p[0])**2+(ys-p[1])**2); p=np.array([xs[i],ys[i]],float)
    # initial direction: search angles pointing downward for the longest opaque ray
    best=None if start_dir is None else (0,start_dir)
    for ang in (np.linspace(0,2*math.pi,361) if start_dir is None else []):
        d=(math.cos(ang),math.sin(ang)); L=0
        for r in range(4,80,2):
            x=int(round(p[0]+d[0]*r)); y=int(round(p[1]+d[1]*r))
            if 0<=x<W and 0<=y<H and al[y,x]>60: L+=1
        if best is None or L>best[0]: best=(L,d)
    d=np.array(best[1])
    def rot(v,a): c,s_=math.cos(a),math.sin(a); return np.array([v[0]*c-v[1]*s_, v[0]*s_+v[1]*c])
    def runb(p,d):   # the narrowest cut through p (the cut square to the rod), and the rod direction it implies
        best=None
        for a in np.radians(np.arange(-40,41,8)):
            dd=rot(d,a); r=run(p,dd)
            if r is None: continue
            if best is None or r[1]<best[1][1] or (r[1]==best[1][1] and abs(a)<abs(best[2])): best=(dd,r,a)
        return best
    pts=[];ws=[]
    step=3; wide=0; hand=None
    for i in range(800):
        rb=runb(p,d); r=rb[1] if rb else None
        if r is None:
            miss=locals().get('miss',0)+1
            if miss>12: break
            p=p+d*step; continue
        miss=0
        c,w=r; c=np.array(c)
        med=np.median(ws[max(0,len(ws)-40):]) if len(ws)>10 else None
        if med is not None and w>max(med*2.0, med+8):
            wide+=1
            if wide==1: hand=len(pts)
            if wide>=5: break
            c=p.copy()          # a guide ring or the line crossing: keep going straight through it
        else:
            wide=0; hand=None
        pts.append(c); ws.append(w if wide==0 else (med or w))
        if wide==0:
            d=.5*d+.5*rb[0]; d/=np.linalg.norm(d)
        p=c+d*step
        if not(-30<=p[0]<W+30 and -30<=p[1]<H+30): break
    if hand is not None: pts=pts[:hand]; ws=ws[:hand]
    return np.array(pts), np.array(ws)

def _plen(P): return float(np.sum(np.linalg.norm(np.diff(P,axis=0),axis=1))) if len(P)>1 else 0.

def _up(img, base, d, s):
    """walk from the hand up the rod to its very end (round the hook of a hard-bent tip); returns tip→hand points"""
    d=np.array(d,float); d/=np.linalg.norm(d)+1e-9
    st=np.array(base,float)+d*6*s
    up,uw=trace(img,st,start_dir=d,snap=False)
    if len(up)<10: return None
    seg=np.array([[base[0]+d[0]*k, base[1]+d[1]*k] for k in np.arange(0,6*s,2)])
    P=np.vstack([seg,up]); Wd=np.concatenate([np.full(len(seg),np.median(uw[:10])),uw])
    return P[::-1],Wd[::-1]

def trace_frame(key, n, ref=None):
    """centreline from the tip to the hand for one frame. Three tries, the longest believable one wins: down from the
    tip mark, up from the hand that walk found, and up from the hand of the last good frame (the girl's hard-bent rods
    hook back down at the tip, and some tips are only a few faint pixels)"""
    img,f,s=frame(key,n); tip=((f[6]-f[4])*s,(f[7]-f[5])*s)
    pts,ws=trace(img,tip)
    cands=[]
    if len(pts)>12: cands.append((pts,ws))
    if len(pts)>12:
        v=pts[-9]-pts[-1]; r=_up(img,pts[-1],v,s)
        if r: cands.append(r)
    if ref is not None:
        hx,hy=(ref['base'][0]-f[4])*s,(ref['base'][1]-f[5])*s
        r=_up(img,(hx,hy),(math.cos(ref['ang']),math.sin(ref['ang'])),s)
        if r: cands.append(r)
    if not cands: return img,f,s,pts,ws
    w0=np.median(ws) if len(ws) else 6*s
    ok=[c for c in cands if np.median(c[1])<=max(w0*1.6, 12*s)]
    best=max(ok or cands, key=lambda c:_plen(c[0]))
    return img,f,s,best[0],best[1]

def bilinear(img, xs, ys):
    H,W=img.shape[:2]
    x0=np.clip(np.floor(xs).astype(int),0,W-2); y0=np.clip(np.floor(ys).astype(int),0,H-2)
    fx=np.clip(xs-x0,0,1)[...,None]; fy=np.clip(ys-y0,0,1)[...,None]
    inside=((xs>=0)&(xs<=W-1)&(ys>=0)&(ys<=H-1))[...,None]
    im=img.astype(np.float32)
    # premultiplied so transparent edges do not bleed dark fringes
    pm=im.copy(); pm[...,:3]*=im[...,3:4]/255.
    v=(pm[y0,x0]*(1-fx)*(1-fy)+pm[y0,x0+1]*fx*(1-fy)+pm[y0+1,x0]*(1-fx)*fy+pm[y0+1,x0+1]*fx*fy)*inside
    a=v[...,3:4]; v[...,:3]=np.where(a>0, v[...,:3]*255./np.maximum(a,1e-3), 0)
    return np.clip(v,0,255).astype(np.uint8)

def smooth(P, k=7):
    if len(P)<k: return P
    pad=np.vstack([np.repeat(P[:1],k//2,0),P,np.repeat(P[-1:],k//2,0)])
    ker=np.ones(k)/k
    return np.stack([np.convolve(pad[:,0],ker,'valid'),np.convolve(pad[:,1],ker,'valid')],1)

def resample(P, step=1.0):
    d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
    t=np.arange(0,d[-1],step)
    return np.stack([np.interp(t,d,P[:,0]),np.interp(t,d,P[:,1])],1), d[-1]

m=json.load(open(OUT+'assets.json'))
rodmeta={}; strips=[]; seen={}; dropped=[]
from scipy import ndimage
from PIL import ImageDraw
def leftover(img, er, hand, near):
    mask=Image.new('L',(img.shape[1],img.shape[0]),0); d=ImageDraw.Draw(mask)
    for i in range(len(er)-1): d.line([(er[i][0],er[i][1]),(er[i+1][0],er[i+1][1])],fill=255,width=int(max(er[i][2],er[i+1][2])*2)+1)
    al=img[:,:,3].copy(); al[np.array(mask)>0]=0
    lab,k=ndimage.label(al>40)
    if k<2: return False
    sizes=ndimage.sum(np.ones_like(al),lab,range(1,k+1)); main=int(np.argmax(sizes))+1
    for i,sz in enumerate(sizes):
        if i+1==main or sz<12: continue
        ys,xs=np.nonzero(lab==i+1)
        if np.min(np.hypot(xs-hand[0],ys-hand[1]))>near: return True
    return False
for key in m['meta']['ang']:
    R=key.endswith('R'); ns=range(141,157) if R else list(range(57,64))+list(range(71,86))
    ref=None; out={}
    for n in ns:
        if str(n) not in m['meta']['ang'][key]['fr']: continue
        img,f,s,pts,ws=trace_frame(key,n,ref)
        if len(pts)<20: continue
        # base first (at the hand), tip last
        P=smooth(np.array(pts[::-1],float)); Pr,Lpx=resample(P,1.0)
        if Lpx<120*s: continue
        tang=np.gradient(Pr,axis=0); tang/=np.linalg.norm(tang,axis=1,keepdims=True)+1e-9
        nrm=np.stack([-tang[:,1],tang[:,0]],1)
        tight=int(np.ceil(np.percentile(ws,90)/2))+3
        # beyond the hand the strip (and the erase) is wide enough to take the line guides, their wraps and the line
        # running along them on the boy's rod, so none of them is left floating in the frame; near the hand it stays
        # tight so the fingers and the arm are never cut into
        G=max(tight, int(round(18*s)))
        dist=np.arange(len(Pr),dtype=float)
        half=np.where(dist<30*s, tight, np.where(dist>45*s, G, tight+(G-tight)*(dist-30*s)/(15*s)))
        hw=G; cols=np.arange(-hw,hw+1)
        X=Pr[:,0][:,None]+nrm[:,0][:,None]*cols[None]; Y=Pr[:,1][:,None]+nrm[:,1][:,None]*cols[None]
        strip=bilinear(img,X,Y)
        strip[np.abs(cols)[None,:]>half[:,None]+.5,3]=0
        strip=strip[::-1]          # row 0 = the tip
        # the part of the rod still inside the drawn hand stays in the frame: erase and strip start 2 px above it
        # frames whose rod sits in exactly the same place share one strip (the reel frames only move the cranking hand)
        h=key+':'+hashlib.md5(np.round(pts).astype(np.int32).tobytes()).hexdigest()
        if h not in seen: seen[h]=len(strips); strips.append(strip)
        a0=math.atan2(*(Pr[min(len(Pr)-1,int(12*s))]-Pr[0])[::-1])
        # the rod's own curve, as the turn of its direction along its length (relative to the base direction)
        ang=np.unwrap(np.arctan2(tang[:,1],tang[:,0])); ang=ang-ang[min(len(ang)-1,int(12*s))]
        curve=[round(float(np.interp(u*(len(ang)-1),np.arange(len(ang)),ang)),3) for u in np.linspace(0,1,11)]
        er=[[round(float(Pr[i,0]),1),round(float(Pr[i,1]),1),round(float(half[i] if dist[i]>=30*s else min(tight,np.interp(i,np.linspace(0,len(Pr)-1,len(ws)),ws[::-1])/2+2.5)),1)] for i in range(0,len(Pr),6)]
        er.append([round(float(Pr[-1,0]),1),round(float(Pr[-1,1]),1),er[-1][2]])
        # run the erase a little past the traced tip (the very tip is a few faint pixels the trace stops short of),
        # so no stub of the drawn rod is left floating where the tip was
        tv=Pr[-1]-Pr[max(0,len(Pr)-12)]; tv=tv/(np.linalg.norm(tv)+1e-9)
        for ext in (8,16,24): er.append([round(float(Pr[-1,0]+tv[0]*ext),1),round(float(Pr[-1,1]+tv[1]*ext),1),max(3.5,er[-1][2])])
        b=((Pr[0,0])/s+f[4], (Pr[0,1])/s+f[5])
        # check: with the rod erased, nothing of it may be left in the frame (a floating stub of a hooked tip, a guide).
        # A frame that fails is left out; the game then shows the nearest frame that passed
        if leftover(img, er, Pr[0], 45*s): dropped.append((key,n)); continue
        out[str(n)]={'i':seen[h],'b':[round(b[0],2),round(b[1],2)],'a':round(a0,4),'L':round(Lpx/s,2),'c':curve,'e':er}
        # 2026-12-15: where the rod comes out of the fist (texture px from the base). The drawn rod is kept up to there
        # (the hand, the ferrule and the butt stay exactly as drawn) and the bent strip takes over from that point
        rgb=img[:,:,:3].astype(int); al=img[:,:,3]
        r_,g_,b_=rgb[:,:,0],rgb[:,:,1],rgb[:,:,2]
        skin=(al>160)&(r_>120)&(g_>80)&(b_>70)&(b_*100>g_*68)&(r_>=g_)&(g_+6>=b_)&(r_-b_>18)&(r_-g_<95)
        Hh,Ww=skin.shape; ex=0; gap=0
        for i in range(0,min(len(Pr),int(90*s))):
            rr=int(np.ceil(tight))+3; x0_,y0_=int(round(Pr[i,0])),int(round(Pr[i,1]))
            win=skin[max(0,y0_-rr):min(Hh,y0_+rr+1), max(0,x0_-rr):min(Ww,x0_+rr+1)]
            if win.size and win.sum()>=3: ex=i; gap=0
            else:
                gap+=1
                if gap>int(10*s): break
        out[str(n)]['x']=round(float(min(max(ex+4, 10*s), 70*s)),1)
        q=Pr[min(len(Pr)-1,int(len(Pr)*.25))]-Pr[0]; out[str(n)]['_aR']=math.atan2(q[1],q[0]); seg=Pr[int(6*s):max(int(6*s)+4,int(40*s))]; seg=seg-seg.mean(0); ev=np.linalg.svd(seg,full_matrices=False)[2][0]
        if ev[0]*(Pr[int(40*s)][0]-Pr[int(6*s)][0])+ev[1]*(Pr[int(40*s)][1]-Pr[int(6*s)][1])<0: ev=-ev
        out[str(n)]['_a0']=math.atan2(ev[1],ev[0])   # the rod's direction just above the fist (a fit over 6..40 px)
        if ref is None or Lpx/s > ref['L']*.85: ref={'base':b,'ang':a0,'L':Lpx/s}
    # one rod per loop: the fight sway (57-63), the landing (71-85) and the reel loop (141-156) each use the same strip,
    # length and curve in every frame (the representative frame closest to the group's median), so the bent rod never
    # changes length or shape from frame to frame; only where the hand holds it (b) follows the drawn hand
    for lo,hi in ((57,63),(71,85),(141,156)):
        g=[(int(k),v) for k,v in out.items() if lo<=int(k)<=hi]
        # a trace that found the hand somewhere else (base far from both neighbours) is a bad measurement: drop it
        bad=[]
        for i,(n,v) in enumerate(g):
            nb=[g[j][1]['b'] for j in (i-1,i+1) if 0<=j<len(g)]
            if nb and all(math.hypot(v['b'][0]-q[0],v['b'][1]-q[1])>80 for q in nb): bad.append(n)
        for n in bad: out.pop(str(n),None); dropped.append((key,n,'base'))
        g=[t for t in g if t[0] not in bad]
        if len(g)<2: continue
        mL=float(np.median([v['L'] for _,v in g])); mA=float(np.median([v['_aR'] for _,v in g]))
        rep=min(g,key=lambda t:abs(t[1]['L']-mL)/mL+abs(t[1]['_aR']-mA))[1]
        for _,v in g:
            v['i']=rep['i']; v['L']=rep['L']; v['c']=rep['c']
            v['x']=max(t[1]['x'] for t in g)   # the shared strip starts past every frame's fingers (none of them carried along)
            # 2026-12-15: the rod leaves the fist along this frame's own drawn rod (the butt below the hand stays drawn, so a
            # different angle showed as a kink at the fist and a second ferrule beside the strip)
            v['a']=round(rep['a']+max(-.45,min(.45,math.atan2(math.sin(v['_a0']-rep['_a0']),math.cos(v['_a0']-rep['_a0'])))),4)
    for v in out.values(): v.pop('_aR',None); v.pop('_a0',None)
    if out: rodmeta[key]={'s':m['meta']['ang'][key]['s'],'fr':out}
used=sorted({v['i'] for k in rodmeta for v in rodmeta[k]['fr'].values()}); remap={o:i for i,o in enumerate(used)}
strips=[strips[o] for o in used]
for k in rodmeta:
    for v in rodmeta[k]['fr'].values(): v['i']=remap[v['i']]
# pack the strips in rows
MAXW=2040; x=y=rowh=0; place=[]
for st in strips:
    h,w=st.shape[:2]
    if x+w>MAXW: x=0; y+=rowh+2; rowh=0
    place.append((x,y,w,h)); x+=w+2; rowh=max(rowh,h)
W=MAXW; H=y+rowh
sheet=np.zeros((H,W,4),np.uint8)
for st,(x,y,w,h) in zip(strips,place): sheet[y:y+h,x:x+w]=st
Image.fromarray(sheet).save(OUT+'img/rodstrips.webp','WEBP',quality=92,method=6)
for key in rodmeta:
    for n,v in rodmeta[key]['fr'].items(): v['st']=list(place[v.pop('i')])
m['img']['rodstrips']={'f':'img/rodstrips.webp','w':W,'h':H,'s':1}
m['meta']['rod']=rodmeta
json.dump(m,open(OUT+'assets.json','w'),ensure_ascii=False,separators=(',',':'))
print('dropped',dropped); print('rod strips',len(strips),'sheet',W,H,'frames',sum(len(v['fr']) for v in rodmeta.values()))
