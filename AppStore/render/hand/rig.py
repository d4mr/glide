"""Joints, bend axes and skin weights for the scan. blender -b -P rig.py"""
import sys; sys.path.insert(0,__file__.rsplit('/',1)[0]); sys.dont_write_bytecode=True
from common import *
G=np.load(C+'/cage.npz'); F=G['faces']; V=np.load(C+'/v.npy')[:F.max()+1].astype(float)
T=lambda x,y:(15-x,84-y)     # read off the calibration sheet
J={'thumb':[T(5.4,48.2),T(2.35,45.3),T(.45,43.25),T(-2.4,42.0)],
   'index':[T(5.0,42.2),T(4.3,37.2),T(4.25,34.75),T(4.3,32.3)],
   'middle':[T(7.2,42.5),T(7.4,36.75),T(7.55,34.0),T(7.7,31.5)],
   'ring':[T(9.1,42.3),T(9.9,37.55),T(10.55,34.8),T(10.9,32.3)],
   'pinky':[T(10.9,42.1),T(12.7,39.4),T(13.9,37.6),T(14.7,35.5)]}
NAIL={'thumb':T(-1.5,42.2),'index':T(4.3,33.1),'middle':T(7.7,32.3),'ring':T(10.9,33.1),'pinky':T(14.5,36.2)}
def mid(x,y,r=.45,k=.5):
    z=V[(V[:,0]-x)**2+(V[:,1]-y)**2<r*r,2]; return np.array([x,y,z.min()*(1-k)+z.max()*k])
bpy.ops.wm.read_factory_settings(use_empty=True)
o=mesh('cage',V,F); N=np.empty(len(V)*3,'f4'); o.data.vertices.foreach_get('normal',N); N=N.reshape(-1,3)
out={}
for k,p in J.items():
    q=[mid(*a,k=.42) for a in p]; q[3]=mid(p[3][0]*.93+p[2][0]*.07,p[3][1]*.93+p[2][1]*.07,.3); out[k]=np.array(q)
    near=np.where(((V[:,:2]-NAIL[k])**2).sum(1)<.25**2)[0]; n=N[near][N[near][:,2]<-.1].mean(0); d=q[3]-q[1]; d/=np.linalg.norm(d)
    n=n-d*(n@d); n/=np.linalg.norm(n); out[k+'_dorsal']=n; print(k,np.round(q,2).tolist(),'dorsal',n.round(2))
out['wrist']=mid(*T(8.4,50.3),r=.8); q=V[abs(V[:,1]-9)<.8]; out['elbow']=(q.min(0)+q.max(0))/2; print(out['wrist'],out['elbow'])
a=bpy.data.armatures.new('b'); r=bpy.data.objects.new('b',a); bpy.context.collection.objects.link(r); bpy.context.view_layer.objects.active=r; bpy.ops.object.mode_set(mode='EDIT')
names=[]
def bone(n,h,t): b=a.edit_bones.new(n); b.head=h; b.tail=t; names.append(n)
bone('arm',out['elbow'],out['wrist'])
for k in J:
    q=out[k]
    if k!='thumb': bone('palm_'+k,out['wrist']*.75+q[0]*.25,q[0])
    for i in range(3): bone(f'{k}{i}',q[i],q[i+1])
bpy.ops.object.mode_set(mode='OBJECT'); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); r.select_set(True); bpy.context.view_layer.objects.active=r
bpy.ops.object.parent_set(type='ARMATURE_AUTO')
W=np.zeros((len(V),len(names)))
idx={g.index:names.index(g.name) for g in o.vertex_groups}
for i,v in enumerate(o.data.vertices):
    for g in v.groups: W[i,idx[g.group]]=g.weight
s=W.sum(1); print('unweighted',(s<1e-3).sum()); W[s<1e-3,0]=1; W/=W.sum(1,keepdims=True)
B=['arm','palm']+[f'{k}{i}' for k in J for i in range(3)]
W2=np.zeros((len(V),len(B)))
for j,n in enumerate(names): W2[:,B.index('palm' if n.startswith('palm') else n)]+=W[:,j]
np.savez(C+'/rig.npz',W=W2,bones=B,**out)
