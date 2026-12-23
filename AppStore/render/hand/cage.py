"""Recover the scan's coarse level from ZBrush's subdivision ordering."""
import numpy as np
C=__file__.rsplit('/',1)[0]+'/cache/'
f=np.load(C+'fv.npy'); v=np.load(C+'v.npy')
def level(k):
    n=4**k; o=(n-1)//3
    b=np.arange(0,len(f),n); return np.stack([f[b+c*o,c] for c in range(4)],1)
F=[level(k) for k in range(5)]     # F[4]: 40967 faces ... F[0]: full
for k in range(5): print(k,len(F[k]),F[k].max()+1)
# parents: each new vertex on level k is an edge or centre average of level k+1 vertices
P=[]
for k in range(3,-1,-1):
    a=F[k+1]; b=F[k].reshape(-1,4,4)
    n0=F[k+1].max()+1; n=F[k].max()+1; par=np.zeros((n-n0,4),'i4')
    assert (b[:,0,0]==a[:,0]).all() and (b[:,2,2]==a[:,2]).all()
    par[b[:,0,2]-n0]=a
    for c in range(4):
        e=b[:,c,(c+1)%4]; x,y=a[:,c],a[:,(c+1)%4]; par[e-n0]=np.stack([x,y,x,y],1)
    P.append(par); print('level',k,n0,n)
np.savez(C+'cage.npz',faces=F[4],**{f'p{i}':p for i,p in enumerate(P)})
n=F[4].max()+1; w=v[:n]; print(n)
for ax,fn in ((0,np.argmin),(0,np.argmax),(1,np.argmin),(1,np.argmax)): print(w[fn(w[:,ax])])
for y in (40,45,48,50,51.5): 
    s=w[abs(w[:,1]-y)<.3]; print(y,s.min(0),s.max(0))
