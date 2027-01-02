"""Deshret Games - tiny pixel sculpting engine. Everything is drawn from zero by code."""
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

def hx(s): s=s.lstrip('#'); return tuple(int(s[i:i+2],16) for i in (0,2,4))
def ramp(s): return np.array([hx(c) for c in s.split()],float)

def noise(w,h,scale,seed,oct=3):
    r=np.random.default_rng(seed); out=np.zeros((h,w)); a=1;tot=0
    for o in range(oct):
        s=max(1.0,scale/2**o); gw,gh=int(w/s)+3,int(h/s)+3
        g=r.random((gh,gw)); y,x=np.mgrid[0:h,0:w]/s
        xi,yi=x.astype(int),y.astype(int); fx,fy=x-xi,y-yi
        fx=fx*fx*(3-2*fx);fy=fy*fy*(3-2*fy)
        v=(g[yi,xi]*(1-fx)+g[yi,xi+1]*fx)*(1-fy)+(g[yi+1,xi]*(1-fx)+g[yi+1,xi+1]*fx)*fy
        out+=v*a;tot+=a;a*=.5
    return out/tot

def polymask(w,h,pts):
    y,x=np.mgrid[0:h,0:w]; x=x+.5-.5; inside=np.zeros((h,w),bool); n=len(pts)
    for i in range(n):
        x1,y1=pts[i];x2,y2=pts[(i+1)%n]
        if y1==y2: continue
        c=((y1>y)!=(y2>y))&(x<(x2-x1)*(y-y1)/(y2-y1)+x1); inside^=c
    return inside

def clean(idx,group,passes=2):
    """no lonely pixels: a pixel that matches none of its 4 neighbours takes the closest one's value"""
    for _ in range(passes):
        N=[np.roll(idx,d,(0,1)) for d in ((1,0),(-1,0),(0,1),(0,-1))]; g=[np.roll(group,d,(0,1))==group for d in ((1,0),(-1,0),(0,1),(0,-1))]
        same=sum(((n==idx)&q).astype(int) for n,q in zip(N,g)); cand=np.stack([np.where(q,n,999) for n,q in zip(N,g)]); cand.sort(0)
        cnt=(cand<999).sum(0); med=np.take_along_axis(cand,np.maximum((cnt-1)//2,0)[None],0)[0]
        idx=np.where((same==0)&(cnt>=3),med,idx)
    return idx

class Sculpt:
    """2.5D pixel sculpt: parts carry a height and a normal; shading snaps to a hand made colour ramp."""
    def __init__(s,w,h,S=1.0):
        s.S=S; s.oy=0; s.w,s.h=w,h; s.z=np.full((h,w),-1e9); s.n=np.zeros((h,w,3)); s.n[...,2]=1
        s.m=np.full((h,w),-1); s.p=np.zeros((h,w),int); s.off=np.zeros((h,w)); s.mats=[];s.names={};s.pid=0
        s.post=[]
    def mat(s,name,r): s.names[name]=len(s.mats); s.mats.append(ramp(r) if isinstance(r,str) else r)
    def _put(s,mask,z,n,mat,new=True,off=0):
        if new: s.pid+=1
        t=mask&(z>s.z); s.z[t]=z[t]; s.n[t]=n[t]; s.m[t]=s.names[mat]; s.p[t]=s.pid; s.off[t]=off
        return t
    def limb(s,pts,mat,new=True,off=0,squash=1.0):
        """pts: (x,y,r[,z]) chain of tapered round segments"""
        y,x=np.mgrid[0:s.h,0:s.w].astype(float)
        Z=np.full((s.h,s.w),-1e9);N=np.zeros((s.h,s.w,3));M=np.zeros((s.h,s.w),bool)
        P=[(p[0]*s.S,p[1]*s.S+s.oy,p[2]*s.S,(p[3] if len(p)>3 else 0)*s.S) for p in pts]
        if len(P)==1:P=P*2
        for a,b in zip(P,P[1:]):
            vx,vy=b[0]-a[0],b[1]-a[1]; L=vx*vx+vy*vy
            t=np.clip(((x-a[0])*vx+(y-a[1])*vy)/L,0,1) if L>0 else np.zeros_like(x)
            cx,cy=a[0]+vx*t,a[1]+vy*t; r=np.maximum(a[2]+(b[2]-a[2])*t,.3); zc=a[3]+(b[3]-a[3])*t
            dx,dy=x-cx,y-cy; d2=dx*dx+dy*dy; m=d2<=r*r
            hz=np.sqrt(np.maximum(r*r-d2,0)); z=zc+hz*squash
            u=m&(z>Z); Z[u]=z[u]; M|=m
            N[u]=np.stack([dx/r,dy/r,hz/r],-1)[u]
        return s._put(M,Z,N,mat,new,off)
    def poly(s,pts,mat,z=0,round=3,new=True,off=0,tilt=(0,0),folds=None):
        pts=[(a*s.S,b*s.S+s.oy) for a,b in pts]; z=z*s.S
        M=polymask(s.w,s.h,pts); d=ndi.distance_transform_edt(np.pad(M,1))[1:-1,1:-1]
        hh=np.sqrt(np.maximum(1-(1-np.minimum(d/round,1))**2,0))*round
        gy,gx=np.gradient(ndi.gaussian_filter(hh,.6))
        nx,ny=-gx+tilt[0],-gy+tilt[1]
        if folds is not None: nx=nx+folds
        l=np.sqrt(nx*nx+ny*ny+1); N=np.stack([nx/l,ny/l,1/l],-1)
        return s._put(M,z+hh,N,mat,new,off)
    def px(s,pts,c): s.post.append(([(a*s.S,b*s.S) for a,b in pts],c))
    def line(s,x0,y0,x1,y1,c):
        x0,y0,x1,y1=[v*s.S for v in (x0,y0,x1,y1)]
        n=int(max(abs(x1-x0),abs(y1-y0),1)); s.post.append(([(round(x0+(x1-x0)*i/n),round(y0+(y1-y0)*i/n)) for i in range(n+1)],c))
    def curve(s,a,b,c,col,n=40):
        pts=[]
        for i in range(n+1):
            t=i/n; p=(round((1-t)**2*a[0]+2*t*(1-t)*b[0]+t*t*c[0]),round((1-t)**2*a[1]+2*t*(1-t)*b[1]+t*t*c[1]))
            if not pts or pts[-1]!=p: pts.append(p)
        # drop L corners for clean pixel curves
        i=1
        while i<len(pts)-1:
            if abs(pts[i-1][0]-pts[i+1][0])==1 and abs(pts[i-1][1]-pts[i+1][1])==1: pts.pop(i)
            else:i+=1
        s.post.append((pts,col)); return pts
    def render(s,light=(-.45,-.75,.5),outline='#07070c',tex=0,texscale=3,seed=1,contrast=1.0,ao=True,inner=1.6):
        L=np.array(light,float);L/=np.linalg.norm(L)
        sh=(s.n@L)*.5*contrast+.5
        if tex: sh=sh+(noise(s.w,s.h,texscale,seed,2)-.5)*tex
        sh=sh+s.off; img=np.zeros((s.h,s.w,4))
        sol=s.m>=0
        if ao:
            dk=np.zeros((s.h,s.w))
            for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
                zz=np.roll(s.z,(dy,dx),(0,1)); pp=np.roll(s.p,(dy,dx),(0,1)); mm=np.roll(sol,(dy,dx),(0,1))
                dk=np.maximum(dk,(mm&(pp!=s.p)&(zz-s.z>inner)).astype(float))
            sh=sh-dk*.38
        ix=np.zeros((s.h,s.w),int)
        for i,r in enumerate(s.mats): ix=np.where(s.m==i,np.clip((np.clip(sh,0,.999)*len(r)).astype(int),0,len(r)-1),ix)
        ix=clean(ix,s.p*(s.m>=0))
        for i,r in enumerate(s.mats):
            t=s.m==i; idx=np.clip(ix,0,len(r)-1)
            img[t,:3]=r[idx][t]; img[t,3]=255
        s.sh=sh
        if outline:
            o=~sol&ndi.binary_dilation(sol); img[o,:3]=hx(outline); img[o,3]=255
        for pts,c in s.post:
            c=hx(c) if isinstance(c,str) else c
            for x,y in pts:
                x,y=int(round(x)),int(round(y))
                if 0<=x<s.w and 0<=y<s.h: img[y,x]=(*c,255)
        return img.astype(np.uint8)

def sheet(sprites,scale=8,bg='#23242e',pad=6):
    W=sum(a.shape[1]+pad for a in sprites)+pad;H=max(a.shape[0] for a in sprites)+2*pad
    im=Image.new('RGBA',(W,H),hx(bg)+(255,));x=pad
    for a in sprites:
        i=Image.fromarray(a,'RGBA'); im.alpha_composite(i,(x,H-pad-a.shape[0]));x+=a.shape[1]+pad
    return im.resize((W*scale,H*scale),0)
