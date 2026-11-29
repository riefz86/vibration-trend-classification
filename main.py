import math,json,os
from statistics import*
Q='insufficient_data'
def c(t,v):
 T,R=zip(*[(x,math.log10(y))for x,y in zip(t,v)if y>.25])
 n=len(T)
 if n<15or T[-1]-T[0]<14:return Q,None
 Y=[R[0]]+[median(R[i:][:3])for i in range(n-1)]
 b=mode(map(round,Y[:2*n//5],[1]*n))
 s=-1
 K=[]
 for i,y in enumerate(Y+[-1]):
  if y>.07+b:
   if s<0:s=i
  elif~s:
   if T[i-1]-T[s]>=1.5:K+=[s,i-1],
   s=-1
 if not K:return'no_change',None
 p,q=K[-1]
 e=median(Y[-5:])
 if e<b+.15and max(Y[p:q+1])>=b+.15and T[p]-T[0]>=10and p>5:return'spike_recovery',T[p]
 if n<6+p:return Q,None
 if e<b+.05:return'no_change',None
 return'sustained_rise'if e-median(Y[p+5:][:5])>.05 else'step_stable',T[p]
i=os.getenv('MAKEFUN_INPUT_DIR','/input');o=os.getenv('MAKEFUN_OUTPUT_DIR','/output')
for n in os.listdir(i):
 if'.in'in n:
  try:d=json.load(open(i+'/'+n));l,w=c(*d.values())
  except:l,w=Q,None
  open(o+'/'+n[:-2]+'out','w').write(json.dumps(dict(label=l,onset_time=w))+'\n')
