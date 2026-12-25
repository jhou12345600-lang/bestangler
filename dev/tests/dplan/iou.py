import json, sys, numpy as np
from PIL import Image
repo='/home/claude/bestangler'; a=json.load(open(f'{repo}/assets.json'))
cache={}
def fr(key,n):
    m=a['meta']['ang'][key]; s=m['s']
    if key not in cache: cache[key]=Image.open(f"{repo}/{a['img'][key]['f']}").convert('RGBA')
    nums=sorted(map(int,m['fr'])); fn=max([k for k in nums if k<=n] or [nums[0]]); f=m['fr'][str(fn)]
    t=cache[key].crop((int(f[0]),int(f[1]),int(f[0]+f[2]),int(f[1]+f[3]))).resize((max(1,round(f[2]/s)),max(1,round(f[3]/s))))
    c=np.zeros((700,500),bool); al=np.array(t)[:,:,3]>128
    x0,y0=250+round(f[4]),650+round(f[5])
    h,w=al.shape; ys,xs=slice(max(0,y0),min(700,y0+h)),slice(max(0,x0),min(500,x0+w))
    c[ys,xs]=al[ys.start-y0:ys.stop-y0, xs.start-x0:xs.stop-x0]; return c,f
def iou(k1,n1,k2,n2):
    A,f1=fr(k1,n1);B,f2=fr(k2,n2); return (A&B).sum()/max(1,(A|B).sum()), np.hypot(f1[6]-f2[6],f1[7]-f2[7])
for ch in sys.argv[1:]:
  for fam in 'HCL':
    k=f'ang-{ch}-{fam}'; R=f'ang-{ch}-{fam}R'
    pairs=[(k,17,k,33),(k,41,k,57),(k,63,k,57),(k,63,k,71),(k,77,k,78),(k,85,k,1),(k,124,k,1),(k,56,k,1),(k,63,k,64),(k,70,k,57)]
    if R in a['meta']['ang']: pairs+= [(k,41,R,141),(k,124,R,157),(R,164,R,125),(R,140,k,1),(R,156,k,71),(R,125,R,141),(R,156,R,125)]
    for p in pairs:
        v,d=iou(*p); print(ch,fam,f'{p[0][-3:]}{p[1]}->{p[2][-3:]}{p[3]}', f'iou {v:.2f} tipd {d:.0f}', '<<' if v<.8 or d>40 else '')
