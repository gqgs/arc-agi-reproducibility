"""Frozen reconstruction v2 of conservative crop+D4 router; no evaluation answers."""
import numpy as np
HYPOTHESES=tuple((mode,k,mirror) for mode in tuple(range(10))+('unique_mode',) for k in range(4) for mirror in (False,True))
def predict(grid,hyp):
 a=np.asarray(grid,dtype=np.int16)
 if a.ndim!=2 or a.size==0:return None
 mode,k,mirror=hyp
 if mode=='unique_mode':
  n=np.bincount(a.ravel(),minlength=10);m=np.flatnonzero(n==n.max())
  if len(m)!=1:return None
  bg=int(m[0])
 else:bg=mode
 if not np.any(a==bg):return None
 yy,xx=np.where(a!=bg)
 if not len(yy):return None
 crop=a[yy.min():yy.max()+1,xx.min():xx.max()+1]
 if mirror:crop=np.fliplr(crop)
 return np.rot90(crop,k).tolist()
def route(task):
 survivors=[h for h in HYPOTHESES if all(predict(pair['input'],h)==pair['output'] for pair in task['train'])]
 if not survivors:return None,0
 results=[]
 for q in task['test']:
  values=[predict(q['input'],h) for h in survivors]
  if any(v is None for v in values) or any(v!=values[0] for v in values[1:]):return None,len(survivors)
  results.append(values[0])
 return results,len(survivors)
