exec(open('uvfix2.py').read().split("# ---- repair")[0])
from scipy.spatial import cKDTree
cent=np.array([np.mean([V[a] for a,_ in p],0) for p in polys])
tree=cKDTree(cent)
mir=-np.ones(len(polys),int)
for pi,p in enumerate(polys):
    c=cent[pi]*np.array([-1,1,1]); d,j=tree.query(c)
    if d<0.03 and j!=pi and len(polys[j])==len(p): mir[pi]=j
print('polys with mirror',(mir>=0).sum(),'self-mirror (on axis)',sum(1 for i in range(len(polys)) if mir[i]==i))
same=0; diff=[]
for pi in range(len(polys)):
    j=mir[pi]
    if j<0 or j<=pi: continue
    a=sorted([tuple(np.round(PU[i],4)) for _,i in polys[pi]]); b=sorted([tuple(np.round(PU[i],4)) for _,i in polys[j]])
    if a==b: same+=1
    else: diff.append((pi,j))
print('pairs same uv',same,'pairs different',len(diff))
fl=np.load('flag.npy')
sides=[(cent[pi][0]>0, fl[pi], fl[j]) for pi,j in diff]
import collections; print(collections.Counter([(fl[pi],fl[j]) for pi,j in diff]))
print('flagged polys x>0:',int((fl&(cent[:,0]>0.01)).sum()),' x<0:',int((fl&(cent[:,0]<-0.01)).sum()),' center',int((fl&(abs(cent[:,0])<=0.01)).sum()))
print('no mirror & flagged',int((fl&(mir<0)).sum()))
np.save('mir.npy',mir)
