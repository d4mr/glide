"""ZBrush OBJ (10.5M verts) -> compact numpy cache."""
import numpy as np,sys,re
src,out=sys.argv[1:]
V=[];T=[];F=[]
def flush(b,kind):
    a=np.array(b.split(),dtype=np.float64) 
    return a
import io
v=[];t=[];f=[]
with open(src,'rb') as h:
    while True:
        L=h.readlines(1<<26)
        if not L: break
        a=[l[2:] for l in L if l[:2]==b'v ']; b=[l[3:] for l in L if l[:3]==b'vt ']; c=[l[2:].replace(b'/',b' ') for l in L if l[:2]==b'f ']
        if a: v.append(np.fromstring(b' '.join(a).decode(),sep=' ',dtype=np.float64).astype('f4').reshape(-1,3))
        if b: t.append(np.fromstring(b' '.join(b).decode(),sep=' ',dtype=np.float64).astype('f4').reshape(len(b),-1)[:,:2])
        if c: f.append(np.fromstring(b' '.join(c).decode(),sep=' ',dtype=np.int64).astype('i4').reshape(-1,8))
v=np.concatenate(v);t=np.concatenate(t);f=np.concatenate(f)-1
print(v.shape,t.shape,f.shape,v.min(0),v.max(0),t.min(0),t.max(0))
t[:,1]=1-t[:,1]  # image rows run downwards
np.save(out+'/v.npy',v);np.save(out+'/uv.npy',t);np.save(out+'/fv.npy',f[:,0::2]);np.save(out+'/ft.npy',f[:,1::2])
