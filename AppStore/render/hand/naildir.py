"""Which way each nail faces, from the vertices inside the traced nails. Corrects the thumb in rig.npz."""
import numpy as np, cv2
C='cache/'; f,ft,uv,v=[np.load(C+x+'.npy') for x in ('fv','ft','uv','v')]; m=cv2.imread(C+'nail.png',0)
px=(uv*[8191,-8191]+[0,8191]).astype(int).clip(0,8191); on=m[px[:,1],px[:,0]]>200; g=on[ft].all(1); q=f[g]
n=np.cross(v[q[:,2]]-v[q[:,0]],v[q[:,3]]-v[q[:,1]]); c=v[q].mean(1); R=dict(np.load(C+'rig.npz'))
for k in ('thumb','index','middle','ring','pinky'):
    i=np.linalg.norm(c-R[k][3],axis=1)<2.; d=n[i].sum(0); d/=np.linalg.norm(d); a=R[k][3]-R[k][2]; a/=np.linalg.norm(a); d-=a*(d@a); d/=np.linalg.norm(d); print(k,i.sum(),d.round(2),'was',R[k+'_dorsal'].round(2))
    if k=='thumb': R['thumb_dorsal']=d
np.savez(C+'rig.npz',**R)
