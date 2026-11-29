import json,math,os
from statistics import median as M,mode
Q='insufficient_data';N='no_change'
def C(t,v):
 a=[(x,math.log10(y))for x,y in zip(t,v)if y>.25];n=len(a)
 T,R=map(list,zip(*a))
 if n<15 or T[-1]-T[0]<14:return Q,None
 R=[R[0]]+R;Y=[M(R[i:i+3])for i in range(n)]
 E=Y[:n*2//5];b=mode([round(x,1)for x in E])
 h=b+.07;K=[];s=-1
 for i,y in enumerate(Y+[-9e9]):
  if y>h:
   if s<0:s=i
  elif s>=0:
   if T[i-1]-T[s]>=1.5:K.append((s,i-1))
   s=-1
 if not K:return N,None
 p,q=K[-1];k=max(Y[p:q+1]);e=M(Y[-5:])
 if k>=b+.15 and e-b<.15 and T[p]-T[0]>=10 and p>=6:return'spike_recovery',T[p]
 if n-p<6:return Q,None
 u=M(Y[p+5:p+10])
 if e-b<.05:return N,None
 return('sustained_rise',T[p])if e-u>.05 else('step_stable',T[p])
G=os.environ.get;J=os.path.join
i=G('MAKEFUN_INPUT_DIR','/input');o=G('MAKEFUN_OUTPUT_DIR','/output')
for n in os.listdir(i):
 if'.in'in n:
  try:d=json.load(open(J(i,n)));l,w=C(d['timestamps'],d['values'])
  except Exception:l,w=Q,None
  open(J(o,n[:-3]+'.out'),'w').write(json.dumps({'label':l,'onset_time':w})+'\n')
