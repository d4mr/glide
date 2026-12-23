"""Poses the scan on the glass. venv/bin/python pose.py spaces|scroll [cage]
Works in the phone's frame: x right, y up from the display's bottom-left corner,
z out of the glass towards the viewer, centimetres."""
import numpy as np, sys
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Rot
C=__file__.rsplit('/',1)[0]+'/cache/'
R=dict(np.load(C+'rig.npz')); G=np.load(C+'cage.npz'); FC=G['faces']; B=list(R['bones']); W=R['W']
Vf=np.load(C+'v.npy').astype(float); nc=FC.max()+1; V=Vf[:nc]
FI=['thumb','index','middle','ring','pinky']; WD,HT=7.29,15.83
px=lambda x,y:(x/600*WD,(1-y/1304)*HT)     # from the 600-px-wide captures
POSES={
 # touch: finger -> spot on the capture. free: finger -> (mcp, pip, dip) bend wanted. spread: sideways, degrees.
 # mirror: a left hand, solved as a right one in a mirrored phone
 'spaces':dict(mirror=True,touch=dict(index=px(600-484,738),middle=px(600-364,684),ring=px(600-196,724)),free=dict(pinky=(16,34,16),thumb=(30,25,25)),spread=dict(pinky=18),
               prior=(6,20,8),point=(-.08,1),pitch=17,roll=-3,arm=(.12,-.98,.14),clear=.7,root=6),
 'scroll':dict(touch=dict(index=px(222,806),middle=px(342,770)),free=dict(ring=(14,34,16),pinky=(18,38,18),thumb=(30,25,25)),spread=dict(pinky=20,ring=6),
               prior=(6,20,8),point=(-.34,.94),pitch=17,roll=-3,arm=(.5,-.84,.14),clear=.7,root=6),
}
BOX=np.array([[3.645-3.9,7.915-8.17,-.79],[3.645+3.9,7.915+8.17,.094]])-np.array([0,0,.094])     # the phone's body; z = 0 is its glass
# grip: the other hand holds the phone (right hand; mirrored for the left). tips: heights of the fingertips on the far edge
POSES['grip-spaces']=dict(grip=True,tips=(10.3,8.5),reach=dict(index=-.45,middle=-.2,ring=-.15,pinky=-.15),thumb=10.8,curl=(22,18,22),f=(-.64,.77,-.05),d=(.18,.05,-.98),root=5,wrist=(9.0,-1.5,-2.6),arm=(.55,-.80,.05))
POSES['grip-scroll']=dict(POSES['grip-spaces'],mirror=True)
name=sys.argv[1]; S=POSES[name]; GRIP=S.get('grip')
unit=lambda a:np.asarray(a,float)/np.linalg.norm(a)
# hand's own rest frame: f to the fingers, d out of the back, s = f x d
f0=unit((R['index'][0]+R['middle'][0]+R['ring'][0])/3-R['wrist']); d0=np.array([0,0,-1.]); d0=unit(d0-f0*(f0@d0)); s0=np.cross(f0,d0)
REST=np.stack([f0,d0,s0],1)
def axis(k):
    q=R[k]; d=unit(q[3]-q[1]); return unit(np.cross(d,R[k+'_dorsal']))   # turning about -axis closes the finger
AX={k:axis(k) for k in FI}
def aff(M,p): return M,p-M@p           # rotate by M about p
def comp(a,b): return a[0]@b[0],a[0]@b[1]+a[1]
def fk(x):
    root=(Rot.from_rotvec(x[:3]).as_matrix()@np.eye(3)); T={}
    T['palm']=(root,x[3:6]-root@R['wrist'])
    T['arm']=comp(T['palm'],aff(Rot.from_rotvec(x[6:9]).as_matrix(),R['wrist']))
    for i,k in enumerate(FI):
        a=x[9+i*4:13+i*4]; p=T['palm']
        M=Rot.from_rotvec(AX[k]*-a[0]).as_matrix()@Rot.from_rotvec(R[k+'_dorsal']*a[3]).as_matrix()
        if k=='thumb' and len(x)>29: M=M@Rot.from_rotvec(unit(R[k][1]-R[k][0])*x[29]).as_matrix()
        p=comp(p,aff(M,R[k][0])); T[k+'0']=p
        p=comp(p,aff(Rot.from_rotvec(AX[k]*-a[1]).as_matrix(),R[k][1])); T[k+'1']=p
        p=comp(p,aff(Rot.from_rotvec(AX[k]*-a[2]).as_matrix(),R[k][2])); T[k+'2']=p
    return T
at=lambda T,p:T[0]@p+T[1]
D=np.pi/180
def wanted_root():
    p=unit((*S['point'],0)); c,s=np.cos(S['pitch']*D),np.sin(S['pitch']*D)
    f=np.array([p[0]*c,p[1]*c,-s]); d=unit(np.array([0,0,1.])-f*(-s)); M=np.stack([f,d,np.cross(f,d)],1)
    return Rot.from_rotvec(f*S['roll']*D).as_matrix()@M@REST.T
if not GRIP:
    M0=wanted_root(); mean=np.mean([(*t,0) for t in S['touch'].values()],0)
    x0=np.zeros(29); x0[:3]=Rot.from_matrix(M0).as_rotvec()
# pad: the skin on the palm side of the last bone
tips={k:np.where(W[:,B.index(k+'2')]>.6)[0] for k in FI}
def pad(k,n):      # rest-space point of the fingertip that faces the glass when n is the glass normal in rest space
    q=V[tips[k]]; h=q@n; w=np.exp((h.min()-h)/.02); return (q*w[:,None]).sum(0)/w.sum()
def prior(k): return np.array(S['prior'] if k in S['touch'] else S['free'][k])*D
def res(x,off):
    T=fk(x); r=[]
    for k,t in S['touch'].items():
        M,p=T[k+'2']; q=at(T[k+'2'],pad(k,M.T@np.array([0,0,1.])))
        r+=list((q-np.array([*t,off.get(k,-.03)]))*np.array([5,5,30]))
    for i,k in enumerate(FI):
        a=x[9+i*4:13+i*4]; free=k not in S['touch']
        r+=list((a[:3]-prior(k))*(8 if free else np.array(S.get('keep',(3,3,4))))); r.append((a[3]-S.get('spread',{}).get(k,0)*D)*(8 if free else 1.5))
        r+=list(np.minimum(a[:3]-2*D,0)*20)
    r+=list((Rot.from_matrix(T['palm'][0]@M0.T).as_rotvec())*S['root'])
    for k in S['free']: r.append(min(0,at(T[k+'2'],pad(k,T[k+'2'][0].T@np.array([0,0,1.])))[2]-S.get('clear',.9))*10)
    fa=unit(R['elbow']-R['wrist']); r+=list((T['arm'][0]@fa-unit(S['arm']))*4); r+=list(x[6:9]*1.0)
    return np.array(r)
def sdf(P,deep=0.):        # distance to the phone's rounded body, which may be made solid towards the viewer
    top=BOX[1]+np.array([0,0,deep]); c,h=(BOX[0]+top)/2,(top-BOX[0])/2-.36; q=np.abs(P-c)-h; return np.linalg.norm(np.maximum(q,0),axis=1)+np.minimum(q.max(1),0)-.36
sub=np.where(V[:,1]>30)[0]; sub=sub[np.random.default_rng(0).permutation(len(sub))[:2600]]
def lbs(T,i):
    M=np.stack([T[b][0] for b in B]); t=np.stack([T[b][1] for b in B]); return np.einsum('nb,bij,nj->ni',W[i],M,V[i])+W[i]@t
free_=W[:,[B.index(b) for b in B if b[-1] in '12']].sum(1)>.5     # only the outer finger bones may come round to the front
CURL=dict(index=(8,40,22),middle=(10,54,30),ring=(12,56,30),pinky=(14,54,30))     # a closing hand curls more towards the little finger
SIDE=dict(index=-4,middle=0,ring=8,pinky=29)                                      # and its fingers lie side by side (the scan's are splayed)
def gres(x,hard=4.5):
    T=fk(x); r=[]; x0_,x1_=BOX[0,0],BOX[1,0]; tip=[]
    for k in FI[1:]:
        n=unit((-1,0,0)); q=at(T[k+'2'],pad(k,T[k+'2'][0].T@n)); tip.append(q)
        r+=[(q[0]-x0_)*(6 if k!='index' else 3),(q[2]-S['reach'][k])*1.]
    r+=list((np.array([tip[1][1],tip[2][1]])-S['tips'])*1.5); r.append((tip[1][1]-tip[2][1]-1.8)*5); r+=[(tip[0][1]-tip[1][1]-1.75)*2,(tip[2][1]-tip[3][1]-1.75)*5]
    n=unit((1,0,.2)); q=at(T['thumb2'],pad('thumb',T['thumb2'][0].T@n)); r+=[(q[0]-x1_)*6,(q[2]+.15)*2.5,(q[1]-S['thumb'])*1.2]
    p=at(T['palm'],PALM); r.append((p[2]-BOX[0,2])*4)
    L=lbs(T,sub); d=np.minimum(np.where(free_[sub],sdf(L),sdf(L,5.))+.02,0); r+=list(d*hard)
    for i,k in enumerate(FI):
        a=x[9+i*4:13+i*4]/D
        if k=='thumb': r+=list((a[:3]-np.array(S['curl']))*D*5); r.append(a[3]*D*1.5)
        else: r+=list((a[:3]-np.array(CURL[k]))*D*np.array([3,3,4])); r.append((a[3]-SIDE[k])*D*14)
        r+=list(np.minimum(a[:3]+5,0)*D*20)
    for u,v,w_ in ((1,2,2),(2,3,14),(3,4,14)): r+=list((x[9+u*4:12+u*4]-x[9+v*4:12+v*4])*np.array([.35,1,1])*w_)        # neighbours move together
    r.append(x[29]*5); r+=list((Rot.from_matrix(T['palm'][0]@M0.T).as_rotvec())*S['root'])
    fa=unit(R['elbow']-R['wrist']); r+=list((T['arm'][0]@fa-unit(S['arm']))*1.2); r+=list(x[6:9]*1.2)
    return np.array(r)
if GRIP:
    f=unit(S['f']); d=np.array(S['d'],float); d=unit(d-f*(f@d)); M0=np.stack([f,d,np.cross(f,d)],1)@REST.T
    def skinat(c,r=.5): i=np.where(((V[:,:2]-c)**2).sum(1)<r*r)[0]; return V[i[V[i,2].argmax()]]
    HEEL=skinat(R['thumb'][1][:2]*.75+R['thumb'][0][:2]*.25); PALM=skinat((R['middle'][0]*.8+R['wrist']*.2)[:2])
    x0=np.zeros(30); x0[:3]=Rot.from_matrix(M0).as_rotvec(); x0[3:6]=S['wrist']
    for i,k in enumerate(FI): x0[9+i*4:12+i*4]=np.array(S['curl'] if k=='thumb' else CURL[k])*D; x0[12+i*4]=0 if k=='thumb' else SIDE[k]*D
    best=None; start=x0
    for dx,dz,turn,tw in ((0,0,0,0),(1,0,0,0),(-1,-.4,0,0),(0,-.6,12,0),(.5,.3,-12,0)):      # several starts, keep the best
        x0=start.copy(); x0[29]=tw*D; x0[3]+=dx; x0[5]+=dz; x0[:3]=(Rot.from_rotvec([0,0,turn*D])*Rot.from_rotvec(start[:3])).as_rotvec()
        for hard in (1,3,8,14): sol=least_squares(gres,x0,args=(hard,),max_nfev=40); x0=sol.x
        print('start',dx,dz,turn,tw,'twist',(sol.x[29]/D).round(),'nail',(fk(sol.x)['thumb2'][0]@R['thumb_dorsal']).round(2),'cost',round(sol.cost,2))
        if best is None or sol.cost<best.cost: best=sol
    sol=best; x=sol.x; T=fk(x); e=sdf(lbs(T,sub)); print('deepest',e.min().round(2),'inside',(e<-.05).mean().round(3),'thumb twist',(x[29]/D).round(0))
else:
    off={}
    x0[3:6]=mean+np.array([0,0,0])-M0@f0*17
    for i,k in enumerate(FI): x0[9+i*4:12+i*4]=prior(k)
    sol=least_squares(res,x0,args=(off,)); x=sol.x; T=fk(x)
for i,k in enumerate(FI): print(k,(x[9+i*4:13+i*4]/D).round(0),'tip',at(T[k+'2'],R[k][3]).round(2))
print('wrist',x[3:6].round(1),'wrist bend',(x[6:9]/D).round(0),'elbow',at(T['arm'],R['elbow']).round(1),'cost',sol.cost)
def skin(P,w):     # dual-quaternion blending keeps the volume at the bends
    q=np.stack([Rot.from_matrix(T[b][0]).as_quat() for b in B]); q[(q@q[B.index('palm')])<0]*=-1
    t=np.stack([T[b][1] for b in B]); tq=np.concatenate([t,np.zeros((len(t),1))],1)
    def mul(a,b):
        av,aw,bv,bw=a[...,:3],a[...,3:],b[...,:3],b[...,3:]; return np.concatenate([aw*bv+bw*av+np.cross(av,bv),aw*bw-(av*bv).sum(-1,keepdims=True)],-1)
    e=.5*mul(tq,q); qr=w@q; qe=w@e; n=np.linalg.norm(qr,axis=1,keepdims=True); qr/=n; qe/=n
    con=qr*np.array([-1,-1,-1,1]); tr=2*mul(qe,con)[:,:3]
    return Rot.from_quat(qr),tr
rot,tr=skin(V,W); Q=rot.apply(V)+tr
# delta mush: smooth both, put the rest-pose detail back in the posed frame
E=np.concatenate([FC[:,[0,1]],FC[:,[1,2]],FC[:,[2,3]],FC[:,[3,0]]]); E=np.concatenate([E,E[:,::-1]])
from scipy.sparse import coo_matrix,diags
A=coo_matrix((np.ones(len(E)),(E[:,0],E[:,1])),shape=(nc,nc)).tocsr(); A.data[:]=1; A=diags(1/np.asarray(A.sum(1)).ravel())@A
bend=1-W.max(1); bend=np.clip(bend*4,0,1); 
for _ in range(8): bend=np.maximum(bend,A@bend)
def mush(P,n=14):
    for _ in range(n): P=P+.6*bend[:,None]*(A@P-P)
    return P
def frames(P):
    a=P[FC[:,2]]-P[FC[:,0]]; b=P[FC[:,3]]-P[FC[:,1]]; n=np.cross(a,b); N=np.zeros_like(P); X=np.zeros_like(P)
    for c in range(4): np.add.at(N,FC[:,c],n); np.add.at(X,FC[:,c],a)
    N/=np.linalg.norm(N,axis=1,keepdims=True); X-=N*(X*N).sum(1,keepdims=True); X/=np.linalg.norm(X,axis=1,keepdims=True); return np.stack([X,np.cross(N,X),N],2)
Vs,Qs=mush(V),mush(Q); RF=frames(Qs)@frames(Vs).transpose(0,2,1)
Q=Qs+np.einsum('nij,nj->ni',RF,V-Vs)
mats=frames(Q)@frames(V).transpose(0,2,1)
FLIP=np.array([-1,1,1.]) if S.get('mirror') else np.ones(3); SHIFT=np.array([WD if S.get('mirror') else 0,0,0])
print('cage under glass',Q[:,2].min(), 'fingers',{k:Q[tips[k],2].min().round(3) for k in FI})
np.savez(C+f'pose-{name}.npz',Q=Q*FLIP+SHIFT,mirror=bool(S.get('mirror')),**{k:np.stack([at(T[k+str(i)],R[k][i]) for i in range(3)]+[at(T[k+'2'],R[k][3])]) for k in FI})
if len(sys.argv)<3:
    # carry the cage's motion to every scanned vertex: blend its neighbours' rigid motions
    d=[np.concatenate([mats.reshape(-1,9),Q-np.einsum('nij,nj->ni',mats,V)],1)]; a=d[0].astype('f4')
    for i in range(4): a=np.concatenate([a,a[G[f'p{i}']].mean(1)])
    Z=np.einsum('nij,nj->ni',a[:,:9].reshape(-1,3,3),Vf.astype('f4'))+a[:,9:]
    print('verts',Z.shape,'under',Z[:,2].min())
    # flesh gives where it meets the glass: flatten and bulge a little
    z=Z[:,2]
    if GRIP:      # skin gives where it meets the body
        for _ in range(3):
            i=np.where(sdf(Z)<.004)[0]; e=1e-3; q=Z[i]; s0_=sdf(q); g=np.stack([sdf(q+np.eye(3)[a]*e)-s0_ for a in range(3)],1)/e; g/=np.maximum(np.linalg.norm(g,axis=1,keepdims=True),1e-6); Z[i]=q+g*(.004-s0_)[:,None]*.95
    else: Z[:,2]=np.where(z<.03,.002+.028*np.exp((np.minimum(z,.03)-.03)/.028),z)
    np.save(C+f'pose-{name}.npy',(Z*FLIP+SHIFT).astype('f4'))
    import hairs; hairs.grow(name,Z,FLIP,SHIFT)
