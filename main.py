import math
import os
from statistics import *
from json import *
def c(a,c):
 l=[m for m,i in zip(a,c)if i>.25]
 s=[math.log10(i)for m,i in zip(a,c)if i>.25]
 n=len(s)
 d=-1
 b=[]
 if n<15or l[-1]-l[0]<14:return'insufficient_data',None
 r=s[:1]+[median(s[i:][:3])for i in range(n-1)]
 j=mode(round(i,1)for i in r[:2*n//5])
 for m,i in enumerate(r+[-1]):
  if i>.07+j:
   if d<0:d=m
  elif~d:
   if l[m-1]-l[d]>=1.5:b+=[d,m-1],
   d=-1
 if not b:return'no_change',None
 m,o=b[-1]
 i=median(r[-5:])
 if i<j+.15and max(r[m:o+1])>=j+.15and l[m]-l[0]>=10and m>5:return'spike_recovery',l[m]
 if n<m+6:return'insufficient_data',None
 if i<j+.05:return'no_change',None
 if i-median(r[m+5:][:5])>.05:return'sustained_rise',l[m]
 return'step_stable',l[m]
s=os.environ['MAKEFUN_INPUT_DIR']
l=os.environ['MAKEFUN_OUTPUT_DIR']
for n in os.listdir(s):
 if'.in'in n:m,o=c(*load(open(s+'/'+n)).values());open(l+'/'+n[:-2]+'out','w').write(dumps(dict(label=m,onset_time=o))+'\n')