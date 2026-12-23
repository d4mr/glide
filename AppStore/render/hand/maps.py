"""From the scan's photographic texture: relief, nail and hair masks, and a hair-free colour."""
import cv2, numpy as np
H=__file__.rsplit('/',1)[0]
im=cv2.imread(H+'/dl/drl/x/Sample_Hand_Diffuse.png')[:,:,::-1].astype('f4')/255
# two scan artefacts: a dark spot by the middle nail, a torn highlight on the thumb nail
bad=np.zeros(im.shape[:2],'u1'); cv2.circle(bad,(18,5226),24,1,-1); cv2.ellipse(bad,(3380,2305),(34,12),-50,0,360,1,-1)
for (x0,y0,x1,y1) in ((0,5150,120,5300),(3300,2200,3460,2400)):
    im[y0:y1,x0:x1]=cv2.inpaint((im[y0:y1,x0:x1]*255).astype('u1'),bad[y0:y1,x0:x1],7,cv2.INPAINT_TELEA).astype('f4')/255
g=lambda a,s:cv2.GaussianBlur(a,(0,0),s)
r,gr,b=[np.log(im[...,i]+.02) for i in range(3)]
hr=r-g(r,9); hb=(.35*gr+.65*b); fine=hb-g(hb,10); wide=hb-g(hb,40)
hair=np.clip((-hr-.022)/.05,0,1); hair=np.clip(g(hair,1.)*1.4,0,1)
rel=fine+.35*wide; rel=rel*(1-hair)+g(rel,5)*hair*.3
rel=np.tanh(rel/.16)*.5+.5
cv2.imwrite(H+'/cache/relief.png',(rel*65535).astype('u2'))
# nails, traced on the photograph: origin in the texture, then the outline in half pixels
nail=np.zeros(r.shape,'f4')
for (x,y),pts in {(735,3682):[(200,185),(330,180),(400,225),(470,300),(465,360),(400,440),(340,468),(210,395),(152,325),(165,250)],
  (168,4368):[(190,160),(300,155),(440,200),(480,270),(470,350),(400,440),(300,470),(215,465),(160,400),(142,320),(160,230)],
  (0,5120):[(110,245),(180,185),(290,150),(370,175),(440,240),(455,320),(420,390),(350,460),(280,500),(200,455),(120,370),(100,300)],
  (262,5960):[(200,195),(260,145),(340,130),(430,170),(470,230),(470,320),(420,420),(370,475),(270,485),(190,455),(155,380),(150,290)],
  (1540,6540):[(290,145),(480,165),(520,190),(520,520),(270,530),(150,380),(170,300),(210,200)],
  (3240,2140):[(340,40),(420,60),(420,560),(330,565),(190,500),(160,380),(170,290),(210,220),(290,130)]}.items():
    cv2.fillPoly(nail,[(np.array(pts)/2+[x,y]).round().astype(int)],1.)
nail=g(nail,2.5); cv2.imwrite(H+'/cache/nail.png',(nail*255).astype('u1'))
# take the hairs out of the colour; hairs.py grows them back as strands
hm=(cv2.dilate((hair>.22).astype('u1'),np.ones((5,5),'u1'))); hm[nail>.02]=0
arm=np.zeros(r.shape,'u1'); cv2.fillPoly(arm,[np.array([(700,4600),(880,4000),(1300,3750),(2300,4400),(5000,4600),(7900,5000),(6900,8191),(2600,5800),(1500,6500),(1150,5900),(500,5700),(1000,5100)])],1)
# creases at the finger joints also darken red a little: keep those
for x,y,q in ((1370,4060,140),(1080,3920,110),(930,4590,150),(530,4540,100),(760,5080,170),(335,5230,110),(860,5720,170),(560,5930,110),(1560,4940,120),(1540,5270,120),(1500,4760,90),(1560,5130,100)): cv2.circle(arm,(x,y),q,0,-1)
hm&=arm; soft=im.copy()
sm=cv2.inpaint((im*255).astype('u1'),hm,6,cv2.INPAINT_TELEA).astype('f4')/255
rng=np.random.default_rng(1); grain=im-cv2.GaussianBlur(im,(0,0),4); grain=np.roll(np.where(hm[...,None]>0,0,grain),(37,53),(0,1))
k=g(hm.astype('f4'),1.2)[...,None]; im=np.clip(im*(1-k)+(sm+grain*.8)*k,0,1)
h2=g(np.where(hm>0,0,rel-.5),4)/np.maximum(g(1.-hm,4),.05); spk=g(rng.standard_normal(r.shape).astype('f4'),1.6); spk*=.09/spk.std()
k=k[...,0]; rel2=(rel-.5)*(1-k)+(h2+spk)*k+.5
cv2.imwrite(H+'/cache/relief.png',(np.clip(rel2,0,1)*65535).astype('u2')); np.save(H+'/cache/hairmask.npy',(hair*arm).astype('f2'))
# the texture's seam smears the thumb nail: give it the clean nails' own colour and its pale moon
clean=np.median(im[4460:4560,290:360].reshape(-1,3),0)*[1.04,.95,.90]
t=np.zeros(r.shape,'f4'); t[6500:6860,1500:1850]=nail[6500:6860,1500:1850]; t[2120:2460,3240:3480]=nail[2120:2460,3240:3480]
t=g(cv2.erode(t,np.ones((9,9),'u1')),5)
for y0,y1,x0,x1 in ((6500,6860,1500,1850),(2120,2460,3240,3480)):
    k_=t[y0:y1,x0:x1,None]; low=g(im[y0:y1,x0:x1],12); im[y0:y1,x0:x1]=im[y0:y1,x0:x1]*(1-k_)+np.clip(clean+(im[y0:y1,x0:x1]-low)*.5+(low-low.mean((0,1)))*.12,0,1)*k_
# the photograph paints creases orange; relief will shade them now, so ease that colour
for i,a in ((1,.35),(2,.5)):
    l=np.log(im[...,i]+.02); d=l-g(l,7); im[...,i]=np.clip(np.exp(l-a*np.minimum(d,0)*(1-nail))-.02,0,1)
cv2.imwrite(H+'/cache/color.png',(im[...,::-1]*255).round().astype('u1')); cv2.imwrite(H+'/cache/hair.png',(hair*255).astype('u1'))
mm=lambda x0,y0:np.hstack([im[y0:y0+700,x0:x0+700],*[np.repeat(a[y0:y0+700,x0:x0+700,None],3,2) for a in (rel,nail,hair)]])
cv2.imwrite(H+'/cache/mm.png',(np.vstack([mm(0,4900),mm(1300,4500),mm(1400,6100),mm(3000,2000)])[:,:,::-1]*255).astype('u1'))
