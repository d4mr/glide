from common import *
def nodes(m):
    t=m.node_tree; new,link=t.nodes.new,t.links.new
    def img(p,cs='Non-Color'):
        i=new('ShaderNodeTexImage'); i.image=bpy.data.images.load(p,check_existing=True); i.image.colorspace_settings.name=cs; i.interpolation='Cubic'; return i.outputs[0]
    def math_(op,a,b=0.,c=0.,clamp=False):
        n=new('ShaderNodeMath'); n.operation=op; n.use_clamp=clamp
        for s,v in zip(n.inputs,(a,b,c)):
            if isinstance(v,(int,float)): s.default_value=v
            else: link(v,s)
        return n.outputs[0]
    def mix(f,a,b,mode='MIX'):
        n=new('ShaderNodeMix'); n.data_type='RGBA'; n.blend_type=mode
        for s,v in ((n.inputs[0],f),(n.inputs[6],a),(n.inputs[7],b)):
            if isinstance(v,(int,float)): s.default_value=v
            elif isinstance(v,tuple): s.default_value=(*v,1)
            else: link(v,s)
        return n.outputs[2]
    def noise(scale,detail=3):
        n=new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=scale; n.inputs['Detail'].default_value=detail
        a=new('ShaderNodeAttribute'); a.attribute_name='rest'; link(a.outputs['Vector'],n.inputs['Vector']); return n.outputs[0]
    return t,new,link,img,math_,mix,noise
def skin(gamma=1.4,tint=(.80,.735,.715),sss=.13,relief=.015,rough=.42):
    m=bpy.data.materials.new('skin'); m.use_nodes=True; t,new,link,img,ma,mix,noise=nodes(m); b=t.nodes['Principled BSDF']
    c=img(C+'/color.png','sRGB'); g=new('ShaderNodeGamma'); g.inputs[1].default_value=gamma; link(c,g.inputs[0]); nail=img(C+'/nail.png'); rel=img(C+'/relief.png')
    col=mix(1.,g.outputs[0],tint,'MULTIPLY'); link(col,b.inputs['Base Color'])
    b.subsurface_method='RANDOM_WALK_SKIN'; b.inputs['Subsurface Weight'].default_value=1; b.inputs['Subsurface Radius'].default_value=(1,.37,.19)
    b.inputs['Subsurface Scale'].default_value=sss; b.inputs['Subsurface Anisotropy'].default_value=.7
    # oil sits in patches; the bottoms of the creases stay dull
    n=noise(1.1,4); f=noise(60,2)
    r=ma('ADD',ma('MULTIPLY_ADD',n,.16,rough-.08),ma('MULTIPLY_ADD',f,.12,-.06)); r=ma('ADD',r,ma('MULTIPLY_ADD',rel,-.16,.08)); link(mix(nail,r,(.34,.34,.34)),b.inputs['Roughness'])
    link(ma('MULTIPLY_ADD',nail,.12,.38),b.inputs['Specular IOR Level'])
    link(ma('MULTIPLY_ADD',nail,-.04,.2),b.inputs['Coat Weight']); link(ma('MULTIPLY_ADD',nail,-.04,.27),b.inputs['Coat Roughness']); b.inputs['Coat IOR'].default_value=1.42
    h=ma('MULTIPLY',ma('SUBTRACT',rel,.5),ma('MULTIPLY_ADD',nail,-.93,1.)); h=ma('ADD',h,ma('MULTIPLY',ma('MULTIPLY',ma('SUBTRACT',noise(95,2),.5),.35),ma('MULTIPLY_ADD',nail,-1.,1.)))
    bu=new('ShaderNodeBump'); bu.inputs['Strength'].default_value=1; bu.inputs['Distance'].default_value=relief*2; link(h,bu.inputs['Height']); link(bu.outputs[0],b.inputs['Normal']); link(bu.outputs[0],b.inputs['Coat Normal'])
    return m
def hand(pose=None,**k):
    v=np.load(C+(f'/pose-{pose}.npy' if pose else '/v.npy')); f,uv,ft=[np.load(f'{C}/{x}.npy') for x in ('fv','uv','ft')]
    if pose and np.load(f'{C}/pose-{pose}.npz')['mirror']: f,ft=f[:,::-1].copy(),ft[:,::-1].copy()
    o=mesh('hand',v,f,uv,ft); a=o.data.attributes.new('rest','FLOAT_VECTOR','POINT'); a.data.foreach_set('vector',np.load(C+'/v.npy').ravel()); o.data.materials.append(skin(**k)); return o
def strands(pose):
    d=np.load(f'{C}/strands-{pose}.npz'); out=[]
    for key,r0,mel,red in (('hair',.0022,.62,.55),('down',.0011,.16,.5)):
        P=d[key]; c=bpy.data.hair_curves.new(key); c.add_curves([P.shape[1]]*len(P)); c.position_data.foreach_set('vector',P.ravel())
        t=np.linspace(0,1,P.shape[1]); rng=np.random.default_rng(1); r=(r0*(1-.8*t**1.6)[None]*rng.uniform(.6,1.15,(len(P),1))).astype('f4')
        a=c.attributes.get('radius') or c.attributes.new('radius','FLOAT','POINT'); a.data.foreach_set('value',r.ravel())
        m=bpy.data.materials.new(key); m.use_nodes=True; n=m.node_tree; n.nodes.clear(); h=n.nodes.new('ShaderNodeBsdfHairPrincipled'); h.parametrization='MELANIN'
        h.inputs['Melanin'].default_value=mel; h.inputs['Melanin Redness'].default_value=red; h.inputs['Roughness'].default_value=.35; h.inputs['Random Color'].default_value=.3
        o=n.nodes.new('ShaderNodeOutputMaterial'); n.links.new(h.outputs[0],o.inputs['Surface']); c.materials.append(m)
        q=bpy.data.objects.new(key,c); bpy.context.collection.objects.link(q); out.append(q)
    return out
def cage(pose):
    v=np.load(f'{C}/pose-{pose}.npz')['Q']; return mesh('hand',v,np.load(C+'/cage.npz')['faces'])
