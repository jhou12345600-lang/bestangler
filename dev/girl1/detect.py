import numpy as np, json, os
from PIL import Image
from collections import Counter
exec(open('semfix.py').read())
ex=set(json.load(open('extra_todo.json'))) if os.path.exists('extra_todo.json') else set()
allc=Counter()
for k in range(8):
    ids=np.load(f'/tmp/ids{k}.npy'); t=np.array(Image.open(f'/tmp/tex{k}.png')).astype(int)
    r,g,b=t[...,0],t[...,1],t[...,2]
    warm=(r>g+22)&(r>65)&(ids>=0)
    for pid,c in Counter(ids[warm].tolist()).items():
        if want[pid]==2 and cent[pid][1]>4.2: allc[pid]+=c
new=[p for p,c in allc.items() if c>=15]
print('new leather polys with warm colours',len(new),allc.most_common(15))
json.dump(sorted(ex|set(int(x) for x in new)),open('extra_todo.json','w'))
