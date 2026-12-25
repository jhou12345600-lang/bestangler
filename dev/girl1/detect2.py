import numpy as np, json, os
from PIL import Image
from collections import Counter
exec(open('semfix.py').read())
ex=set(json.load(open('extra_todo.json'))); fo=set(json.load(open('force.json')))
bad=Counter(); tot=Counter()
for k in range(6):
    ids=np.load(f'/tmp/ids{k}.npy'); t=np.array(Image.open(f'/tmp/tex{k}.png')).astype(int)
    r,g,b=t[...,0],t[...,1],t[...,2]
    odd=((r>g+20)&(r>60)) | (t.max(-1)<14)
    for pid,c in Counter(ids[(ids>=0)].tolist()).items(): tot[pid]+=c
    for pid,c in Counter(ids[odd&(ids>=0)].tolist()).items(): bad[pid]+=c
new=[p for p,c in bad.items() if want[p]==1 and c>=5 and c/tot[p]>0.05]
print('jeans polys with dark/skin pixels',len(new),[ (p,bad[p],tot[p]) for p in new][:20])
json.dump(sorted(ex|set(new)),open('extra_todo.json','w')); json.dump(sorted(fo|set(new)),open('force.json','w'))
