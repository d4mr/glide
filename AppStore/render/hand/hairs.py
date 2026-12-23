"""Traces every hair in the scan's photograph and stands it up on the posed skin; adds the pale down between them."""
import numpy as np, os
from scipy.spatial import cKDTree
C=__file__.rsplit('/',1)[0]+'/cache/'
def trace():
    from skimage.morphology import skeletonize
    from scipy.ndimage import label, convolve
    m=np.load(C+'hairmask.npy').astype('f4'); sk=skeletonize(m>.25); nb=convolve(sk.astype('i4'),np.ones((3,3),'i4'),mode='constant')-1
    sk&=~(nb>2)                       # cut where hairs cross
    lab,n=label(sk,np.ones((3,3))); ys,xs=np.nonzero(sk); l=lab[ys,xs]; o=np.argsort(l,kind='stable'); ys,xs,l=ys[o],xs[o],l[o]
    st=np.r_[0,np.nonzero(np.diff(l))[0]+1,len(l)]; H=[]
    for a,b in zip(st,st[1:]):
        if b-a<16: continue
        p=np.stack([xs[a:b],ys[a:b]],1).astype(float); d=p-p.mean(0); u=np.linalg.svd(d,full_matrices=False)[2][0]; t=d@u
        if np.ptp(t)<14: continue
        c=np.linspace(t.min(),t.max(),7); k=np.polyfit(t,d@np.array([-u[1],u[0]]),min(3,(b-a)//8)); s=np.polyval(k,c)
        q=p.mean(0)+c[:,None]*u+s[:,None]*np.array([-u[1],u[0]])
        w=m[p[:,1].astype(int),p[:,0].astype(int)]; e=max(4,(b-a)//5); o=np.argsort(t); H.append((q,w[o[:e]].mean()-w[o[-e:]].mean()))
    Q=np.array([h[0] for h in H]); s=np.array([h[1] for h in H]); D=Q[:,-1]-Q[:,0]; D/=np.linalg.norm(D,axis=1,keepdims=True)
    # neighbours grow the same way: the darker end, by local vote, is the root
    T=cKDTree(Q.mean(1)); _,i=T.query(Q.mean(1),k=60); v=(np.sign(s)[i][...,None]*D[i]).mean(1); v=v[i].mean(1); flip=(D*v).sum(1)<0; Q[flip]=Q[flip][:,::-1]
    print('hairs',len(Q),'agree',(np.sign(s)==np.where(flip,-1,1)).mean()); return Q
def setup():
    f,ft,uv=[np.load(C+x+'.npy') for x in ('fv','ft','uv')]; u=np.zeros((f.max()+1,2),'f4'); u[f.ravel()]=uv[ft.ravel()]; px=u*[8192,-8192]+[0,8192]
    T=cKDTree(px); Q=trace(); d,i=T.query(Q.reshape(-1,2)); ok=(d.reshape(Q.shape[:2])<6).all(1); I=i.reshape(Q.shape[:2])[ok]
    V=np.load(C+'v.npy'); seg=np.linalg.norm(np.diff(V[I],axis=1),axis=2); I=I[(seg.max(1)<.6)]      # never across a seam
    # down: short pale hairs on the back of the hand, fingers and arm, following the traced ones
    rng=np.random.default_rng(3); rel=np.random.default_rng(4).choice(len(V),260000,replace=False)
    Tr=cKDTree(V[I].mean(1)); d,j=Tr.query(V[rel],k=6); near=d[:,0]<.9; rel=rel[near][:26000]; j=j[near][:26000]; dr=(V[I[:,-1]]-V[I[:,0]]); dr/=np.linalg.norm(dr,axis=1,keepdims=True); dv=dr[j].mean(1)+rng.normal(0,.28,(len(rel),3))
    np.savez(C+'hairs.npz',I=I,root=rel,dir=dv.astype('f4')); print('kept',len(I),'down',len(rel))
def grow(name,Z,flip=1.,shift=0.):
    if not os.path.exists(C+'hairs.npz'): setup()
    h=np.load(C+'hairs.npz'); I=h['I']; f=np.load(C+'fv.npy'); V=np.load(C+'v.npy')
    def normals(P):
        n=np.cross(P[f[:,2]]-P[f[:,0]],P[f[:,3]]-P[f[:,1]]).astype('f4'); N=np.zeros_like(P,dtype='f4')
        for c in range(4):
            for a in range(3): N[:,a]+=np.bincount(f[:,c],n[:,a],len(P))
        return N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-9)
    rng=np.random.default_rng(5); onf=V[I[:,0],1]>42.4; keep=~onf|(rng.random(len(I))<.45); I,onf=I[keep],onf[keep]   # finger hairs: sparser and flat
    N=normals(Z); P=Z[I].astype(float); n=N[I]
    for _ in range(2): P[:,1:-1]=.5*P[:,1:-1]+.25*(P[:,:-2]+P[:,2:])
    L=np.linalg.norm(np.diff(P,axis=1),axis=2).sum(1); t=np.linspace(0,1,7); up=(L*rng.uniform(.06,.24,len(L))*np.where(onf,.3,1))[:,None]*t**1.25; P+=n*(up+.002)[...,None]; P[:,0]-=n[:,0]*.01
    P+=np.cumsum(rng.normal(0,.0035,P.shape),1)*t[None,:,None]
    # down: carry the rest direction over with the skin's local frame
    r=h['root']; dv=h['dir']; Nr=normals(V)[r]; T=cKDTree(V[r+0]); 
    a=dv-Nr*(dv*Nr).sum(1,keepdims=True); a/=np.linalg.norm(a,axis=1,keepdims=True); end=V[r]+a*.12; Tv=cKDTree(V); _,e=Tv.query(end); b=Z[e]-Z[r]; nz=N[r]; b=b-nz*(b*nz).sum(1,keepdims=True); b/=np.maximum(np.linalg.norm(b,axis=1,keepdims=True),1e-6)
    l=rng.uniform(.08,.26,len(r))[:,None,None]; t=np.linspace(0,1,5)[None,:,None]; D=Z[r][:,None]+b[:,None]*l*t*.95+nz[:,None]*l*(.42*t-.12*t*t)
    np.savez(C+f'strands-{name}.npz',hair=(P*flip+shift).astype('f4'),down=(D*flip+shift).astype('f4'))
if __name__=='__main__': setup()
