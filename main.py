import math,json,os
from statistics import mode,median as M
N='no_change';Q='insufficient_data'
def c(t,v):
 a=[(x,math.log10(y))for y,x in zip(v,t)if y>.25];n=len(a)
 T,R=zip(*a)
 if n<15 or 14>T[-1]-T[0]:return Q,None
 R=R[:1]+R;Y=[M(R[i:][:3])for i in range(n)]
 E=Y[:2*n//5];b=mode(round(x,1)for x in E)
 s=-1;K=[]
 for i,y in enumerate(Y+[b-2]):
  if y>.07+b:
   if s<=-1:s=i
  elif 0<=s:
   if T[i-1]-T[s]>=1.5:K+=[[s,i-1]]
   s=-1
 if len(K)<1:return N,None
 p,q=K[-1];e=M(Y[-5:])
 if e-b<.15 and max(Y[p:q+1])>=b+.15 and 10<=T[p]-T[0] and p>5:return'spike_recovery',T[p]
 if n<6+p:return Q,None
 if e-b<.05:return N,None
 return('sustained_rise'if e-M(Y[p+5:p+10])>.05 else'step_stable'),T[p]
G=os.getenv
i=G('MAKEFUN_INPUT_DIR','/input');o=G('MAKEFUN_OUTPUT_DIR','/output')
for n in os.listdir(i):
 if'.in'in n:
  try:d=json.load(open(i+'/'+n));l,w=c(d['timestamps'],d['values'])
  except:l,w=Q,None
  open(o+'/'+n[:-2]+'out','w').write(json.dumps(dict(label=l,onset_time=w))+'\n')
