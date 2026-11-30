import math
import os
from statistics import *
from json import *
def c(a,c):
 T=[p for p,e in zip(a,c)if e>.25]
 R=[math.log10(e)for p,e in zip(a,c)if e>.25]
 n=len(R)
 s=-1
 L=[]
 if n<15or T[-1]-T[0]<14:
  return'insufficient_data',None
 Z=R[:1]+[median(R[i:][:3])for i in range(n-1)]
 b=mode(round(e,1)for e in Z[:2*n//5])
 for p,e in enumerate(Z+[-1]):
  if e>.07+b:
   if s<0:s=p
  elif~s:
   if T[p-1]-T[s]>=1.5:L+=[s,p-1],
   s=-1
 if not L:return'no_change',None
 e=median(Z[~4:])
 p,q=L[~0]
 if e<b+.15and max(Z[p:q+1])>=b+.15and T[p]-T[0]>=10and p>5:return'spike_recovery',T[p]
 if p+5>=n:
  return'insufficient_data',None
 if e<b+.05:return'no_change',None
 if e-median(Z[p+5:][:5])>.05:return'sustained_rise',T[p]
 return'step_stable',T[p]
R=os.environ['MAKEFUN_INPUT_DIR']
T=os.environ['MAKEFUN_OUTPUT_DIR']
for n in os.listdir(R):
 if'.in'in n:p,q=c(*load(open(R+'/'+n)).values());print(dumps(dict(label=p,onset_time=q)),file=open(T+'/'+n[:-2]+'out','w'))