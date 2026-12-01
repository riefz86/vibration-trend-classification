import os,json
from statistics import median as m
I=os.getenv('MAKEFUN_INPUT_DIR','/input')
O=os.getenv('MAKEFUN_OUTPUT_DIR','/output')
for f in os.listdir(I):
 if'.in'not in f:continue
 d=json.load(open(I+'/'+f));X,Y=d['timestamps'],d['values'];M=m(Y)
 T,V=zip(*[z for z in zip(X,Y)if z[1]>M/5])
 n=len(T);L='insufficient_data';o=None;u=0
 if n>=15 and T[-1]-T[0]>=14:
  L='no_change'
  for k in range(10,n):
   if T[k-1]-T[0]<10:continue
   p=V[max(0,k-20):k];g=m(V[k:k+3]);P=m(p)
   if g<=1.16*P or g<=.9*max(p):continue
   W=V[k+3:k+10]
   if len(W)<4:u=1;continue
   q=m(W)
   if q<=1.16*P:continue
   if n-k<7 or T[-1]-T[k]<14:u=1;continue
   o=(T[k-1]+T[k])/2;r=m(V[-7:])/q
   L='spike_recovery'if r<.85 else'sustained_rise'if r>1.5 else'step_stable';break
  else:
   if u:L='insufficient_data'
 print(json.dumps({'label':L,'onset_time':o}),file=open(O+'/'+f[:-3]+'.out','w'))
