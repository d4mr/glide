"""What a real lens and sensor do to the render: python film.py in.exr out.png [seed]
Linear light in: halation and bloom, a little sideways colour, falling-off corners, a soft shoulder, grain."""
import os, sys
import cv2, numpy as np, OpenEXR
src,out=sys.argv[1:3]; rng=np.random.default_rng(int(sys.argv[3]) if len(sys.argv)>3 else 1)
K=lambda k,d: float(os.environ.get(k,d))
c=OpenEXR.File(src).channels(); im=(c.get('RGBA') or c['RGB']).pixels[...,:3].astype('f4'); h,w=im.shape[:2]; u=h/2868      # RGB
im=np.nan_to_num(np.clip(im,0,30))
def blur(a,s):      # big blurs on a small copy
    k=max(1,int(s/6)); b=cv2.resize(a,(max(2,w//k),max(2,h//k)),interpolation=cv2.INTER_AREA); b=cv2.GaussianBlur(b,(0,0),s/k,borderType=cv2.BORDER_REPLICATE); return cv2.resize(b,(w,h),interpolation=cv2.INTER_CUBIC).clip(0)
# bloom: light scattered in the glass; halation: red light bouncing back through the film
hot=np.maximum(im-.25,0)
glow=.45*blur(hot,10*u)+.33*blur(hot,45*u)+.22*blur(hot,170*u); im=im+K('BLOOM',.22)*glow
im+=K('HALO',.10)*blur(np.maximum(im-.55,0),7*u).mean(2,keepdims=True)*np.array([1,.28,.06],'f4')
# lateral colour and a touch of barrel, both growing towards the corners
y,x=np.mgrid[0:h,0:w].astype('f4'); cx,cy=(w-1)/2,(h-1)/2; dx,dy=x-cx,y-cy; r2=(dx*dx+dy*dy)/(cx*cx+cy*cy)
ch=[]
for c,k in enumerate((1,0,-1)):
    m=1+K('CA',.0011)*k*r2-K('BARREL',.006)*(1-r2); ch.append(cv2.remap(im[...,c],cx+dx*m,cy+dy*m,cv2.INTER_LANCZOS4,borderMode=cv2.BORDER_REPLICATE))
im=np.stack(ch,2).clip(0)
# softer corners
soft=cv2.GaussianBlur(im,(0,0),2.2*u); t=np.clip(r2*1.1-.25,0,1)[...,None]; im=im*(1-t)+soft*t
im*=(1/(1+K('VIG',.55)*r2)**2)[...,None]*K('EXPO',1.15)
# real sensors mix neighbours: pure screen blue is never pure
g=im@np.array([.2126,.7152,.0722],'f4'); im=g[...,None]+(im-g[...,None])*K('SAT',.92); im=im.clip(0)
# shoulder: highlights roll off instead of clipping
a=K('KNEE',.6); im=np.where(im>a,a+(1-a)*(1-np.exp(-(im-a)/(1-a))),im)
s=np.where(im<=.0031308,12.92*im,1.055*np.maximum(im,1e-8)**(1/2.4)-.055)
s=s+K('TOE',.55)*(s*s*(3-2*s)-s)*np.clip(1-s*1.2,0,1)      # deeper shadows, highlights untouched
# lifted, slightly cool blacks, then grain that is strongest in the shadows
s=s*(1-np.array([.006,.007,.011]))+np.array([.006,.007,.011])
def grain(sig): n=rng.normal(size=(h,w,3)).astype('f4'); n=.72*n.mean(2,keepdims=True)*1.732+.28*n; n=cv2.GaussianBlur(n,(0,0),sig); return n/n.std()
n=.7*grain(.7*max(u,.5))+.3*grain(1.7*max(u,.5)); s=s+n*K('GRAIN',.009)*(1.15-.75*s.mean(2,keepdims=True))
cv2.imwrite(out,(s.clip(0,1)*255+.5).astype('u1')[...,::-1])
