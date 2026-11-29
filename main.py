import os,json,math
from statistics import mode,median as M
N='no_change';Q='insufficient_data'
def c(t,v):
 a=[(x,math.log10(y))for x,y in zip(t,v)if y>.25];n=len(a)
 T,R=zip(*a)
 if n<15 or T[-1]-T[0]<14:return Q,None
 R=R[:1]+R;Y=[M(R[i:i+3])for i in range(n)]
 E=Y[:2*n//5];b=mode(round(x,1)for x in E)
 K=[];s=-1
 for i,y in enumerate(Y+[b-1]):
  if y>.07+b:
   if s<0:s=i
  elif s>=0:
   if T[i-1]-T[s]>=1.5:K+=[[s,i-1]]
   s=-1
 if not K:return N,None
 e=M(Y[-5:]);p,q=K[-1]
 if e-b<.15 and max(Y[p:q+1])>=b+.15 and T[p]-T[0]>=10 and p>5:return'spike_recovery',T[p]
 if n<6+p:return Q,None
 if e-b<.05:return N,None
 return('sustained_rise'if e-M(Y[p+5:p+10])>.05 else'step_stable'),T[p]
G=os.environ.get
i=G('MAKEFUN_INPUT_DIR','/input');o=G('MAKEFUN_OUTPUT_DIR','/output')
for n in os.listdir(i):
 if'.in'in n:
  try:d=json.load(open(i+'/'+n));l,w=c(d['timestamps'],d['values'])
  except:l,w=Q,None
  open(o+'/'+n[:-2]+'out','w').write(json.dumps(dict(label=l,onset_time=w))+'\n')
