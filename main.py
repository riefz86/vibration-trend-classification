import math
import json
import os
from statistics import*
def c(t,v):
 T=[p for p,e in zip(t,v)if e>.25]
 R=[math.log10(e)for p,e in zip(t,v)if e>.25]
 n=len(T)
 if n<15or T[-1]-T[0]<14:
  return'insufficient_data',None
 Y=[R[0]]+[median(R[i:i+3])for i in range(n-1)]
 b=mode(round(e,1)for e in Y[:n*2//5])
 s=-1
 K=[]
 for p,e in enumerate(Y+[-1]):
  if e>.07+b:
   if s<0:s=p
  elif~s:
   if T[p-1]-T[s]>=1.5:K+=[s,p-1],
   s=-1
 if not K:return'no_change',None
 p,q=K[-1]
 e=median(Y[-5:])
 if e<b+.15and max(Y[p:q+1])>=b+.15and T[p]-T[0]>=10and p>5:
  return'spike_recovery',T[p]
 if n<p+6:
  return'insufficient_data',None
 if e<b+.05:return'no_change',None
 if e-median(Y[p+5:p+10])>.05:
  return'sustained_rise',T[p]
 return'step_stable',T[p]
R=os.environ['MAKEFUN_INPUT_DIR']
T=os.environ['MAKEFUN_OUTPUT_DIR']
for n in os.listdir(R):
 if'.in'in n:
  p,q=c(*json.load(open(R+'/'+n)).values())
  open(T+'/'+n[:-2]+'out','w').write(json.dumps(dict(label=p,onset_time=q))+'\n')