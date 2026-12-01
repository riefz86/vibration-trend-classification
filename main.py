import math
import os
from statistics import *
from json import *
def c(a,c):
 T=[p for p,i in zip(a,c)if i>.25]
 W=[math.log10(i)for p,i in zip(a,c)if i>.25]
 n=len(W)
 s=-1
 G=[]
 if n<15or T[-1]-T[0]<14:return'insufficient_data',None
 J=W[:1]+[median(W[i:][:3])for i in range(n-1)]
 h=mode(round(i,1)for i in J[:2*n//5])
 for p,i in enumerate(J+[-1]):
  if i>.07+h:
   if s<0:s=p
  elif~s:
   if T[p-1]-T[s]>=1.5:G+=[s,p-1],
   s=-1
 if not G:return'no_change',None
 p,w=G[-1]
 i=median(J[-5:])
 if i<h+.15and max(J[p:w+1])>=h+.15and T[p]-T[0]>=10and p>5:return'spike_recovery',T[p]
 if n<p+6:return'insufficient_data',None
 if i<h+.05:return'no_change',None
 if i-median(J[p+5:][:5])>.05:return'sustained_rise',T[p]
 return'step_stable',T[p]
W=os.environ['MAKEFUN_INPUT_DIR']
T=os.environ['MAKEFUN_OUTPUT_DIR']
for n in os.listdir(W):
 if'.in'in n:p,w=c(*load(open(W+'/'+n)).values());open(T+'/'+n[:-2]+'out','w').write(dumps(dict(label=p,onset_time=w))+'\n')