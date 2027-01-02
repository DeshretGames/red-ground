"""Bow test: pieces of the temple court. The court is 3x3 screens (1440x810), one screen is 480x270, shown at x4."""
from px import *
from numba import njit
import sprites as SP
W,H=1440,810; VW,VH=480,270; WALL=70; YS=1.35
Yg,Xg=np.mgrid[0:H,0:W].astype(float)
RNG=np.random.default_rng(11)

# ---- materials: cold ramp / warm ramp, dark to light (same length) ----
MAT={}
def M(n,c,w): MAT[n]=(len(MAT),ramp(c),ramp(w))
M('stone','#05060b #0a0d15 #10151f #18202c #222d3a #2f3d4a #41525d #5a6d74 #7b8d8f',
          '#07060a #120c10 #1f1416 #301f1d #462d24 #63402e #87583a #b07a4c #dca868')
M('wall', '#04050a #080a12 #0d111b #141a27 #1c2533 #283442 #374653 #4c5d67 #687a80',
          '#06050a #100a0f #1b1115 #2a1a1b #3e2721 #583729 #794d34 #a06b43 #cc955b')
M('dirt', '#040508 #07080d #0b0d13 #11131a #191b22 #23252b #2f3135 #404242 #565753',
          '#060508 #0e090b #181010 #251816 #36221c #4a2f23 #63402c #82573a #a5754c')
M('blood','#05040a #0c060d #170811 #240a14 #340d17 #47111a #5d171d #7a2325 #a04a42',
          '#070408 #12060b #220a0d #360d10 #4f1213 #6b1916 #8a2419 #ad3a22 #d86c3c')
M('iron', '#04050a #080b12 #0e131c #161d29 #212b38 #30404d #485b67 #6b8088 #9db0b0',
          '#06050a #0f0b10 #1b1417 #2c201f #443029 #634636 #8b6446 #bb8c5b #f0c584')
M('bone', '#05060a #0c0e14 #171a21 #282c33 #40454a #5f6564 #848a82 #adb0a0 #d2d2bc',
          '#07060a #130e0f #241a18 #3e2d24 #604833 #896a48 #b18f60 #d6b67e #f3dca4')
M('wood', '#05060a #0a0c10 #12151a #1c2024 #2a2e31 #3c4040 #535652 #70726a #92938a',
          '#07060a #110b0c #1f1314 #33201a #4d3122 #6c462c #8e5f38 #b4804a #dcaa6c')
M('moss', '#04060a #080c11 #0c1317 #131d1f #1b2a29 #273a34 #375043 #4e6b55 #6e8b6c',
          '#060609 #0e0d0e #191812 #282617 #3b381f #544f2a #736b38 #978a49 #c0ae60')

G=dict(m=np.zeros((H,W),int),n=np.zeros((H,W,3)),p=np.zeros((H,W,3)),t=np.zeros((H,W)),floor=np.ones((H,W),bool),prop=np.zeros((H,W),bool))
occ=[]   # shadow casters: (x, Y, rx, ry, height)

def crack(mask,x,y,a,n,r,branch=.06):
    for i in range(n):
        xi,yi=int(round(x)),int(round(y))
        if not(0<=xi<W and 0<=yi<H): return
        mask[yi,xi]=True; a+=r.normal(0,.35); x+=np.cos(a); y+=np.sin(a)*.8
        if r.random()<branch and n-i>6: crack(mask,x,y,a+r.choice([-1,1])*r.uniform(.6,1.2),(n-i)//2,r,0)

AX,AY=240,566   # altar
PX,PY=1200,610   # pyre
BX,BY=718,440   # basin
TX,TY=250,262   # dead tree
def floor():
    r=np.random.default_rng(5)
    wx=Xg+(noise(W,H,26,1,2)-.5)*5; wy=Yg+(noise(W,H,26,2,2)-.5)*4
    hmap=np.ones((H,W)); tone=np.zeros((H,W)); tx=np.zeros((H,W)); ty=np.zeros((H,W)); hole=np.zeros((H,W),bool)
    cx,cy,F=718,170,.62
    dst=np.full((H,W),99.); ids=np.zeros((H,W),int); out=np.ones((H,W),bool); gap=np.full((H,W),99.); k=0
    # round courts: rings of stones. The first one holds the seal
    for ox,oy,R,N in ((cx,cy,[0,27,57,80,106,136],[1,9,16,20,24]),(AX,AY+18,[0,24,50,78,108,126],[1,8,14,19,24]),(PX,PY,[0,30,58,88,104],[1,9,15,20]),(BX,BY,[0,60,86,112],[1,18,22]),(TX,TY,[0,34,60],[1,11])):
        q=np.sqrt((wx-ox)**2+((wy-oy)/F)**2)+1e-6; an=np.mod(np.arctan2((wy-oy)/F,wx-ox),2*np.pi)
        for i in range(len(N)):
            o=r.uniform(0,6.28); cuts=np.sort(np.mod(o+np.arange(N[i])*2*np.pi/N[i]+r.normal(0,.05,N[i]),2*np.pi)) if N[i]>1 else np.array([0.])
            m=(q>=R[i])&(q<R[i+1]); j=np.searchsorted(cuts,an)%N[i]; ids[m]=(k+j)[m]
            dr=np.minimum(q-R[i] if i else 99,R[i+1]-q)*np.sqrt(np.cos(an)**2+(np.sin(an)*F)**2)
            if N[i]>1:
                da=np.minimum.reduce([np.abs(np.mod(an-cc+np.pi,2*np.pi)-np.pi) for cc in cuts])*q*np.sqrt((np.sin(an))**2+(np.cos(an)*F)**2); dr=np.minimum(dr,da)
            dst[m]=dr[m]; k+=N[i]
        out&=q>=R[-1]; gap=np.minimum(gap,np.where(q>=R[-1],(q-R[-1])*.8,99))
    # big uneven flagstones outside
    way=np.zeros((H,W),bool)
    for m,a,b,ln,wd,nb in ((out&(abs(wx-718)<48)&(wy>240),wy,wx-670,26,32,3),(out&(abs(wy-440)<30)&(wx>60)&(wx<1380),wx,wy-410,44,20,3)):
        m=m&~way; lane=np.clip((b//wd).astype(int),0,nb-1); pos=a+lane*ln*.5+7; seg=(pos//ln).astype(int)
        d=np.minimum(np.minimum(pos-seg*ln,(seg+1)*ln-pos),np.minimum(b-lane*wd,(lane+1)*wd-b)); d=np.minimum(d,np.minimum(b,nb*wd-b)-1.2)
        ids[m]=(k+1+seg*nb+lane)[m]; k+=int((seg.max()+2)*nb); dst[m]=np.minimum(d,gap)[m]; way|=m
    dw=ndi.distance_transform_edt(~way); gap=np.where(way,gap,np.minimum(gap,(dw-1)*.9)); out&=~way
    G['way']=way
    wy=wy+(noise(W,H,110,71,2)-.5)*30; wx=wx+(noise(W,H,110,72,2)-.5)*24   # rows are not straight, or it reads as a wall
    y=WALL-24
    while y<H+24:
        hh=int(r.integers(18,31)); x=-20-int(r.integers(0,40))
        while x<W+24:
            ww=int(r.integers(30,74)); k+=1; sl=r.uniform(-.25,.25); x1=x+ww
            u=wx-(wy-y)*sl
            c=out&(u>=x)&(u<x1)&(wy>=y)&(wy<y+hh); 
            d=np.minimum(np.minimum(u-x,x1-u),np.minimum(wy-y,y+hh-wy)); d=np.minimum(d,gap)
            cut=None
            if ww>40 and r.random()<.85:   # broken in two
                a=r.uniform(-1.5,1.5); mx=x+ww*r.uniform(.35,.65); e=(u-mx)-(wy-y-hh/2)*a; d=np.minimum(d,abs(e)*.8); s2=c&(e>0); ids[c]=k; k+=1; ids[s2]=k
            else: ids[c]=k
            dst[c]=d[c]; x=x1
        y+=hh
    nt=ids.max()+1
    tone=r.normal(0,.045,nt)[ids]; tx=r.normal(0,.08,nt)[ids]; ty=r.normal(0,.08,nt)[ids]
    chipn=noise(W,H,5,33,2)
    dst=dst-np.clip(chipn-.60,0,1)*9
    hmap[dst<.75]=0; hmap[(dst>=.75)&(dst<1.75)]=.66
    hole=(r.random(nt)<.045)[ids]&(dst>.8)&out
    ck=np.zeros((H,W),bool)
    for i in range(150): crack(ck,r.uniform(0,W),r.uniform(WALL,H),r.uniform(0,6.28),int(r.integers(8,30)),r)
    # carved seal: two broken rings, a closed eye, rays
    q=np.sqrt((Xg-cx)**2+((Yg-cy)/F)**2); an=np.arctan2((Yg-cy)/F,Xg-cx)
    carve=(abs(q-61)<.8)|(abs(q-76)<.8)
    gl=np.mod(an*14/np.pi,1); gi=np.floor(an*14/np.pi).astype(int)
    glyph=(q>64)&(q<73)&(((gl>.3)&(gl<.42))|((gl>.58)&(gl<.7)&(gi%2==0))|((abs(q-(66+gi%3*2.5))<.8)&(gl>.3)&(gl<.75)))
    rays=(q>31)&(q<53)&(np.mod(an*9/np.pi+.5,1)<.10)
    lid=abs((Yg-cy)-(4-((Xg-cx)/17)**2*7))<.8; lid&=abs(Xg-cx)<18
    lash=np.zeros((H,W),bool)
    for a in (-12,-6,0,6,12):
        for j in range(4): lash[int(cy+5-(a/17)**2*7+j),int(cx+a+a*j*.06)]=True
    carve=(carve|glyph|rays|lid|lash)&(noise(W,H,18,31,2)>.33)
    hmap[carve]=.3
    hmap[ck]=.1
    rough=noise(W,H,5,3,2)
    pits=(noise(W,H,3.2,12,1)> .93); hmap[pits&(hmap>.9)]=.75
    gy,gx=np.gradient(hmap)
    # hard pixel bevel: only look one pixel up/left
    gx=hmap-np.roll(hmap,1,1); gy=hmap-np.roll(hmap,1,0)
    n=np.stack([-gx*.9+tx,-gy*.9+ty,np.ones((H,W))],-1)
    n/=np.linalg.norm(n,axis=-1,keepdims=True)
    G['n'][:]=n; G['p'][...,0]=Xg; G['p'][...,1]=Yg*YS
    big=noise(W,H,60,21,3)
    G['t'][:]=tone+(np.round(rough*5)/5-.5)*.05+(big-.5)*.20
    G['t'][hmap<.05]-=.30; G['t'][ck]-=.26; G['t'][carve]-=.20
    hole&=noise(W,H,8,44,2)>.38
    G['m'][:]=MAT['stone'][0]; G['m'][hole]=MAT['dirt'][0]; G['t'][hole]-=.12+.0
    G['t'][hole&~np.roll(hole,1,0)]-=.25
    moss=(noise(W,H,26,51,3)>.66)&((hmap<.7)|(noise(W,H,5,52,1)>.70))
    G['m'][moss]=MAT['moss'][0]
    return hmap

def blood(x,y,R,seed,stretch=1.6):
    r=np.random.default_rng(seed)
    d=np.sqrt(((Xg-x)/stretch)**2+((Yg-y)*1.2)**2)
    m=d<R*(.35+1.1*noise(W,H,9,seed,2))
    for i in range(int(R*1.6)):
        a=r.uniform(0,6.28); q=R*r.uniform(1,2.1); px_,py_=x+np.cos(a)*q*stretch,y+np.sin(a)*q*.8; s=r.choice([.6,.6,1.1,1.6])
        m|=((Xg-px_)/1.4)**2+(Yg-py_)**2<s*s
    m&=G['floor']&(G['p'][...,2]==0)
    G['m'][m]=MAT['blood'][0]
    G['t'][m&~np.roll(m,1,0)]+=.10
    return m

def drag(x0,y0,x1,y1,wd,seed):
    n=noise(W,H,4,seed,2); L=np.hypot(x1-x0,y1-y0); u=((Xg-x0)*(x1-x0)+(Yg-y0)*(y1-y0))/L; v=((Xg-x0)*(y1-y0)-(Yg-y0)*(x1-x0))/L+np.sin(u/14)*3
    m=(u>0)&(u<L)&(abs(v)<wd*(1-u/L*.7))&(noise(W,H,7,seed+1,2)>.25+.35*u/L)&G['floor']
    G['m'][m]=MAT['blood'][0]

def put(s,x,y,mats,base=None,cast=None,tone=0,tex=.12,seed=1,flip=False):
    """paste a Sculpt as an upright thing. y = ground line (sprite bottom)"""
    sol=s.m>=0
    o=ndi.binary_dilation(sol)&~sol
    n=s.n.copy(); off=s.off.copy(); m=s.m.copy(); z=s.z.copy(); p=s.p.copy()
    dk=np.zeros_like(z)
    for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
        zz=np.roll(z,(dy,dx),(0,1)); pp=np.roll(p,(dy,dx),(0,1)); mm=np.roll(sol,(dy,dx),(0,1))
        dk=np.maximum(dk,(mm&(pp!=p)&(zz-z>1.2)).astype(float))
    tx=(np.round(noise(s.w,s.h,4,seed,2)*5)/5-.5)*tex
    if flip: n=n[:,::-1]*[-1,1,1]; off,m,o,dk,sol=[a[:,::-1] for a in (off,m,o,dk,sol)]
    x0=int(x-s.w//2); y0=int(y-s.h+1)
    for j in range(s.h):
        Y=y0+j
        if not 0<=Y<H: continue
        for i in range(s.w):
            X=x0+i
            if not 0<=X<W: continue
            if sol[j,i]:
                nn=n[j,i]; G['m'][Y,X]=MAT[mats[m[j,i]]][0]; G['n'][Y,X]=(nn[0],nn[2],-nn[1])
                G['p'][Y,X]=(X,y*YS,max(0,y-Y)); G['t'][Y,X]=tone+off[j,i]+tx[j,i]-dk[j,i]*.22; G['floor'][Y,X]=False; G['prop'][Y,X]=True
            elif o[j,i]: G['t'][Y,X]-=.30
    for pts,c in s.post:
        for a,b in pts:
            a=s.w-1-a if flip else a; X,Y=int(x0+a),int(y0+b)
            if 0<=X<W and 0<=Y<H and not G['floor'][Y,X]: G['t'][Y,X]+=c
    if cast: occ.append((x+cast[0],(y+cast[1])*YS,cast[2],cast[3],cast[4]))

def wall():
    r=np.random.default_rng(3); b=Yg<WALL
    G['m'][b]=MAT['wall'][0]; G['floor'][b]=False
    G['p'][b]=np.stack([Xg,np.full((H,W),WALL*YS),WALL-Yg],-1)[b]
    G['n'][b]=(0,1,0); G['t'][b]=-.04+(np.round(noise(W,H,5,61,2)*5)/5-.5)[b]*.12+(noise(W,H,50,62,2)-.5)[b]*.2
    y=-3;k=0
    while y<WALL:
        x=-int(r.integers(0,30))
        while x<W:
            ww=int(r.integers(16,34)); c=b&(Xg>=x)&(Xg<x+ww)&(Yg>=y)&(Yg<y+11); t=r.normal(0,.05)
            G['t'][c]+=t
            G['t'][c&((Xg==x)|(Yg==y+10))]-=.22
            G['t'][c&(Yg==y)&(Xg>x)]+=.09
            if r.random()<.07: G['t'][c&(noise(W,H,7,70+k,2)>.4)]-=.24
            x+=ww;k+=1
        y+=11
    ck=np.zeros((H,W),bool)
    for i in range(30): crack(ck,r.uniform(0,W),r.uniform(0,20),1.5,int(r.integers(15,45)),r)
    G['t'][ck&b]-=.24
    # foot of the wall: plinth
    c=(Yg>=WALL-7)&(Yg<WALL); G['t'][c]+=.05; G['t'][Yg==WALL-7]+=.16; G['t'][Yg==WALL-1]-=.1; G['n'][(Yg>=WALL-7)&(Yg<WALL-5)]=(0,.5,.86)
    G['t'][(Yg>=WALL)&(Yg<WALL+3)]-=.16

def gate(cx=720):
    # arch opening into cold mist, broken door leaves, steps
    w=27; top=12
    d=np.where(Yg<top+w*.9,np.hypot((Xg-cx),(Yg-(top+w*.9))*1.08),abs(Xg-cx))
    b=(Yg<WALL)
    for r0,r1,t in ((w,w+3,.10),(w+3,w+8,.0),(w+8,w+9,-.2)):
        c=b&(d>=r0)&(d<r1); G['t'][c]=t+(np.round(noise(W,H,5,61,2)*5)/5-.5)[c]*.1
    an=np.arctan2(Yg-(top+w*.9),Xg-cx); vs=np.where(Yg<top+w*.9,np.mod(an*11/np.pi,1)<.07,np.mod(Yg,8)<1)
    G['t'][b&(d>=w+1)&(d<w+8)&vs]-=.2
    G['n'][b&(d>=w)&(d<w+2)]=(0,.4,-.9)
    inn=b&(d<w); G['gate']=inn
    G['t'][inn]=-.6
    return inn

def steps(cx=720):
    for i,(y,hw) in enumerate(((WALL-3,37),(WALL+2,42),(WALL+7,47))):
        c=(abs(Xg-cx)<hw)&(Yg>=y)&(Yg<y+5)
        nz=noise(W,H,5,80+i,2)
        G['m'][c]=MAT['stone'][0]; G['floor'][c]=False; G['p'][c]=np.stack([Xg,np.full((H,W),(y+5)*YS),np.full((H,W),(3-i)*3.)],-1)[c]
        tr=c&(Yg<y+2); G['n'][tr]=(0,0,1); G['n'][c&~tr]=(0,1,0)
        G['t'][c]=(nz[c]-.5)*.2; G['t'][tr]+=.08; G['t'][c&~tr]-=.1; G['t'][c&(Yg==y+2)]-=.1
        chip=c&(Yg==y)&(nz>.6); G['t'][chip]-=.2
        G['t'][c&(np.mod(Xg+i*13,23)<1)]-=.18
    G['t'][(abs(Xg-cx)<50)&(Yg>=WALL+12)&(Yg<WALL+15)]-=.2

# ---- props ----
def pillar(h,seed,w=13,broken=True):
    s=Sculpt(w*2+16,h+8); c=s.w//2; s.mat('s','#000000 #ffffff'); r=np.random.default_rng(seed)
    b=s.h-2
    s.poly([(c-w-3,b-9),(c+w+3,b-9),(c+w+3,b),(c-w-3,b)],'s',z=0,round=2)
    s.poly([(c-w-1,b-13),(c+w+1,b-13),(c+w+1,b-9),(c-w-1,b-9)],'s',z=1,round=2)
    y,x=np.mgrid[0:s.h,0:s.w]
    u=(x-c)/w; top=4+np.interp(x,np.linspace(c-w,c+w,9),r.uniform(0,16,9) if broken else np.zeros(9))
    m=(abs(u)<=1)&(y>=top)&(y<b-12)
    fl=np.sin(np.arcsin(np.clip(u,-1,1))*9)
    nx=u*.85+fl*.42; nz=np.sqrt(np.maximum(1-np.clip(nx,-1,1)**2,0.02)); N=np.stack([nx,np.zeros_like(nx),nz],-1)
    s._put(m,np.full((s.h,s.w),2.)+nz*3,N,'s')
    s.off[m&(fl<-.6)]-=.16; s.off[m&(fl>.7)]+=.05
    cap=m&(y<top+2); s.n[cap]=(0,-.9,.4); s.off[cap]+=.08
    for yy in range(b-13-22,0,-22):
        q=m&(y==yy); s.off[q]-=.2; s.off[m&(y==yy+1)]+=.06
    ck=np.zeros((H,W),bool)
    for i in range(3): crack(ck,r.uniform(c-w,c+w),r.uniform(5,h*.6),1.4,int(r.integers(12,30)),r)
    s.off[ck[:s.h,:s.w]&m]-=.25
    return s
def drum(seed,R=12,L=20):
    s=Sculpt(L+R*2+8,R*2+8); s.mat('s','#000000 #ffffff'); y,x=np.mgrid[0:s.h,0:s.w]; cy=s.h/2+1; x0=R*.6+3
    v=(y-cy)/R; m=(abs(v)<=1)&(x>=x0)&(x<x0+L+np.sqrt(np.maximum(1-v*v,0))*R*.55)
    ny=v*.95+np.sin(np.arcsin(np.clip(v,-1,1))*8)*.25; nz=np.sqrt(np.maximum(1-np.clip(ny,-1,1)**2,.02))
    s._put(m,nz*3,np.stack([ny*0,ny,nz],-1),'s')
    e=((x-x0)/(R*.55))**2+v**2; f=e<=1; s._put(f,np.full((s.h,s.w),9.),np.broadcast_to(np.array([-.75,0.1,.65]),(s.h,s.w,3)),'s')
    s.off[f&(e>.55)&(e<.7)]-=.15; s.off[f&(e<.12)]-=.3
    ck=np.zeros((H,W),bool); r=np.random.default_rng(seed); crack(ck,x0+L*.6,4,1.3,R*2,r); s.off[ck[:s.h,:s.w]&m&~f]-=.25
    return s
def rock(seed,R):
    r=np.random.default_rng(seed); s=Sculpt(R*2+8,int(R*1.5)+8); s.mat('s','#000000 #ffffff'); c=s.w/2;b=s.h-2
    a=np.sort(r.uniform(np.pi,2*np.pi,6)); P=[(c+np.cos(t)*R*r.uniform(.8,1),b+np.sin(t)*R*r.uniform(.7,1.2)) for t in a]
    P=[(c-R,b)]+P+[(c+R,b)]; s.poly(P,'s',round=max(2,R*.5))
    ridge=r.uniform(-.3,.3)*R; s.limb([(c+ridge,b-R*.45,R*.42,1)],'s',off=.05); return s
def statue(head=True):
    """hooded guardian, hands on a sword, worn by time"""
    s=Sculpt(44,70); s.mat('s','#000000 #ffffff'); y,x=np.mgrid[0:70,0:44]; f=np.sin(x*1.25)*.6
    s.poly([(7,60),(37,60),(37,68),(7,68)],'s',z=0,round=2); s.poly([(10,56),(34,56),(34,60),(10,60)],'s',z=1,round=2)
    s.poly([(15,22),(29,22),(33,34),(33,56),(11,56),(11,34)],'s',z=2,round=6,folds=f)
    s.limb([(14,24,4.5,6),(12,33,3.6,7),(18,37,2.6,9)],'s'); s.limb([(30,24,4.5,6),(32,33,3.6,7),(26,37,2.6,9)],'s')
    s.limb([(22,37,1.8,13),(22,55,1.2,13)],'s',off=.06); s.limb([(17,38,1.2,13),(27,38,1.2,13)],'s',off=.06); s.limb([(22,34,1.5,14)],'s')
    if head:
        s.limb([(22,14,6.5,8),(22,19,5.5,8)],'s'); s.limb([(22,8,3,8)],'s',new=False)
        s.px([(20,15),(21,15),(23,15),(24,15),(20,16),(24,16),(21,16),(23,16),(20,17),(21,17),(22,17),(23,17),(24,17),(21,18),(22,18),(23,18),(21,14),(22,14),(23,14),(22,15),(22,16)],-.42)
    else:
        s.limb([(22,21,3.4,8)],'s'); s.px([(20,19),(21,18),(22,19),(23,18),(24,19)],-.25)
    return s
def idol_face(s,X,Y,k,A=0,z=0,horns=True):
    ca,sa=np.cos(A)*k,np.sin(A)*k
    R=lambda P:[(X+p[0]*ca-p[1]*sa,Y+p[0]*sa+p[1]*ca,*([p[2]*k,z+p[3]*k] if len(p)>3 else [])) for p in P]
    if horns:
        s.limb(R([(-13,-17,3.4,-3),(-20,-25,2.3,-3),(-19,-31,.9,-3)]),'s'); s.limb(R([(12,-18,3.2,-3),(17,-23,2.6,-3)]),'s'); s.limb(R([(0,-20,3.6,-2),(0,-27,1.4,-2)]),'s')
    s.poly(R([(-17,-11),(-12,-19),(0,-22),(11,-19),(17,-11),(18,1),(13,14),(6,22),(-7,22),(-14,11),(-18,1)]),'s',z=z-4*k,round=6*k)
    s.limb(R([(-16,-13,2.2,6),(-9,-10,2.7,7),(-2.5,-5.5,2.2,8)]),'s',off=.10); s.limb(R([(16,-13,2.2,6),(9,-10,2.7,7),(2.5,-5.5,2.2,8)]),'s',off=.10)
    s.limb(R([(0,-8,1.6,7),(0,0,2.5,8)]),'s',off=.08)
    s.poly(R([(-16,-9),(-10,-7.5),(-3,-2),(-6,2),(-13,-1)]),'s',z=z+6*k,round=1,off=-.60); s.poly(R([(16,-9),(10,-7.5),(3,-2),(6,2),(13,-1)]),'s',z=z+6*k,round=1,off=-.60)
    s.poly(R([(-8,6),(0,4.5),(8,6),(10,13),(5,20),(-5,20),(-10,13)]),'s',z=z+7*k,round=1,off=-.60)
    for x in (-5.5,0,5.5): s.limb(R([(x,6,1.8,10),(x,10.5,.8,10)]),'s',off=.16)
    for x in (-3,3): s.limb(R([(x,20,1.5,10),(x,16.5,.7,10)]),'s',off=.04)
def fallen_head():
    """head of the broken colossus, lying tilted where it fell"""
    s=Sculpt(70,66); s.mat('s','#000000 #ffffff'); idol_face(s,36,36,1.25,-.36)
    r=np.random.default_rng(4); ck=np.zeros((H,W),bool); crack(ck,44,12,1.9,20,r); yy,xx=np.nonzero(ck[:66,:70]); s.px(list(zip(xx,yy)),-.22)
    return s
def colossus(broken=False):
    """the temple idol, 3 times a man. Broken: only the feet of the robe are still on the base"""
    K=1.75; s=Sculpt(90,142); s.mat('s','#000000 #ffffff'); s.S=K; s.oy=16; y,x=np.mgrid[0:142,0:90]; f=np.sin(x*.72)*.6; c=25.5
    s.poly([(7,62),(44,62),(44,71),(7,71)],'s',z=0,round=2); s.poly([(10,58),(41,58),(41,62),(10,62)],'s',z=1,round=2)
    s.poly([(16,24),(35,24),(39,36),(38,58),(13,58),(12,36)],'s',z=2,round=7,folds=f)
    s.limb([(16,26,5.2,6),(13,35,4.0,7),(20,40,2.8,9)],'s'); s.limb([(35,26,5.2,6),(38,35,4.0,7),(31,40,2.8,9)],'s')
    s.limb([(c,40,2.0,13),(c,57,1.3,13)],'s',off=.06); s.limb([(18,41,1.4,13),(33,41,1.4,13)],'s',off=.06); s.limb([(c,37,1.7,14)],'s')
    s.S=1; s.oy=0
    if broken:
        r=np.random.default_rng(8); jag=np.interp(x[0],np.linspace(0,90,12),r.uniform(88,106,12)); cut=y<jag; s.m[cut]=-1; s.z[cut]=-1e9
        top=(~cut)&(y<jag+3)&(s.m>=0); s.n[top]=(0,-.8,.6); s.off[top]+=.05
    else: idol_face(s,c*K,44,1.0,0,z=14)
    return s
def tree():
    """dead tree that broke the floor open"""
    s=Sculpt(120,112); s.mat('s','#000000 #ffffff'); r=np.random.default_rng(23)
    for a,l in ((-2.7,20),(-.4,22),(2.75,16),(.35,15),(1.3,9)): s.limb([(60,98,4.5,2),(60+np.cos(a)*l*.6,102+np.sin(a)*3,2.6,2),(60+np.cos(a)*l,105+np.sin(a)*4,.9,2)],'s')
    s.limb([(60,102,7,0),(56,84,5.4,0),(63,66,4.6,0),(58,52,3.6,0)],'s')
    def br(x,y,a,l,w,d):
        x1,y1=x+np.cos(a)*l*.5,y+np.sin(a)*l*.5; b=a+r.uniform(-.5,.5); x2,y2=x1+np.cos(b)*l*.5,y1+np.sin(b)*l*.5
        s.limb([(x,y,w,d),(x1,y1,w*.8,d),(x2,y2,w*.55,d)],'s')
        if w>.8:
            for q in ((-.75,.45),(.6,.9)) : br(x2,y2,b+r.uniform(*q)*(1 if q[0]>0 else -1)*-1,l*r.uniform(.62,.82),w*.55,d+r.choice([-1,1]))
    br(58,54,-2.3,30,3.2,1); br(59,52,-.9,32,3.2,-1); br(61,64,-.25,26,2.6,2); br(56,74,-2.9,20,2.0,2)
    s.px([(59,80),(60,80),(59,81),(60,81),(60,82)],-.4)
    return s
def cage(full):
    s=Sculpt(30,44); s.mat('i','#000000 #ffffff'); s.mat('b','#000000 #ffffff')
    if full: s.limb([(15,30,3.0,-2)],'b'); s.limb([(13,38,1.2,-2),(19,36,1.2,-2)],'b'); s.limb([(11,39,1.1,-2),(17,40,1.1,-2)],'b'); s.px([(14,30),(17,30)],-.5)
    s.limb([(4,40,1.6),(26,40,1.6)],'i'); s.limb([(4,14,1.5),(26,14,1.5)],'i',off=.08); s.limb([(4,27,1.0),(26,27,1.0)],'i')
    for x in (4,8.5,13,17.5,22,26): s.limb([(x,14,.9,1),(x,40,.9,1)],'i')
    s.limb([(4,14,1,1),(15,6,1.1,1),(26,14,1,1)],'i'); s.limb([(15,4,1.5,2)],'i')
    return s
def tomb(kind):
    """stone coffin. 0 closed, 1 lid pushed aside, 2 open with bones"""
    s=Sculpt(50,58); s.mat('s','#000000 #ffffff'); s.mat('b','#000000 #ffffff'); yy,xx=np.mgrid[0:58,0:50]
    s.poly([(10,40),(40,40),(40,55),(10,55)],'s',z=0,round=2)
    for x in (17,25,33): s.px([(x,y) for y in range(44,52)],-.25)
    s.poly([(8,10),(42,10),(42,41),(8,41)],'s',z=2,round=1.5); t=(s.m>=0)&(yy<40); s.n[t]=s.n[t]*[1,1,0]+[0,-.9,.42]; 
    if kind==0:
        s.limb([(25,16,3.2,6)],'s',off=.06); s.limb([(25,23,4.6,4),(25,35,3.4,4)],'s',off=.02); s.limb([(25,22,1.0,10),(25,34,.9,10)],'s',off=.1); s.limb([(21,24,1,10),(29,24,1,10)],'s',off=.1)
    else:
        s.poly([(12,13),(38,13),(38,38),(12,38)],'s',z=4,round=1,off=-.55)
        if kind==2: s.limb([(25,18,2.8,6)],'b'); s.px([(24,18),(26,18)],-.5); s.limb([(25,23,1,6),(25,33,1,6)],'b'); [s.limb([(21,q,.8,6),(29,q,.8,6)],'b') for q in (24,27,30)]
        else: s.poly([(20,8),(46,14),(41,44),(16,38)],'s',z=9,round=1.5,off=.02); q=s.z>8.5; s.n[q]=s.n[q]*[1,1,0]+[0,-.9,.42]
    return s
def heap():
    """what is left after the altar: a heap of skulls and bones"""
    s=Sculpt(64,34); s.mat('s','#000000 #ffffff'); r=np.random.default_rng(6)
    for i in range(16): a=r.uniform(6,58); b=32-r.uniform(0,1)*(14-abs(a-32)*.42); t=r.uniform(-.8,.8); s.limb([(a-4*np.cos(t),b-3*np.sin(t),1.2,i*.2),(a+4*np.cos(t),b+3*np.sin(t),1.0,i*.2)],'s',off=-.14)
    for i,(a,b) in enumerate(((32,11),(25,15),(39,15),(18,20),(31,19),(45,20),(12,25),(24,24),(37,24),(51,25),(18,29),(31,29),(44,29),(56,30),(7,30))): s.limb([(a,b,3.5,6+i*.5)],'s'); s.limb([(a+.5,b+2.8,2.0,6.5+i*.5)],'s',new=False); s.px([(a-1,b),(a-1,b+1),(a+2,b),(a+2,b+1)],-.55)
    return s
def logs():
    s=Sculpt(56,34); s.mat('s','#000000 #ffffff')
    for i,(x,y) in enumerate(((10,28),(19,28),(28,28),(14.5,21),(23.5,21),(19,14))):
        s.limb([(x,y,4.2,i),(x+22,y-5,4.0,i)],'s',off=-.08); s.limb([(x-1,y,3.6,i+6)],'s',off=.16); s.px([(x-1,y)],-.3)
    return s
def post(h=24):
    s=Sculpt(16,h+6); s.mat('s','#000000 #ffffff'); b=h+4; s.poly([(3,b-4),(13,b-4),(13,b),(3,b)],'s',round=1.5); s.poly([(5,7),(8,3),(11,7),(11.5,b-4),(4.5,b-4)],'s',z=1,round=2.5); s.px([(6,b-9),(7,b-9),(8,b-9),(9,b-9),(10,b-9)],-.2); return s
def sword(lean):
    s=Sculpt(20,26); s.mat('i','#000000 #ffffff'); x=10+lean*5; s.limb([(10,24,.9),(10+lean*3.4,9,1.0)],'i',off=.12); s.limb([(10+lean*3.4-3.4,9+lean*.9,.8,2),(10+lean*3.4+3.4,9-lean*.9,.8,2)],'i'); s.limb([(10+lean*3.5,8,.8,1),(10+lean*4.6,3,.9,1)],'i',off=-.1); return s
def urn(broken):
    s=Sculpt(16,19); s.mat('s','#000000 #ffffff'); s.limb([(8,15.5,2.6),(8,11,4.6),(8,7,2.6)],'s'); s.limb([(5.3,5,1.1,3),(10.7,5,1.1,3)],'s',off=.08); s.px([(x,11) for x in range(4,13)],-.18)
    if broken: s.px([(8,8),(9,9),(9,10),(10,11),(10,12),(11,12)],-.5)
    return s
def pyre():
    s=Sculpt(76,62); s.mat('w','#000000 #ffffff'); s.mat('b','#000000 #ffffff')
    for x,h in ((20,16),(38,4),(57,13)): s.limb([(x,52,2.6,-3),(x+(x-38)*.06,h,2.0,-3)],'w'); s.limb([(x-2,h+9,1.0,0),(x+2,h+11,1.0,0)],'w',off=.1)
    for a,b,c,d,z in ((8,50,44,42,1),(68,51,32,41,2),(16,56,58,48,4),(62,57,20,47,5),(26,59,54,55,7),(30,44,48,36,0),(47,46,28,35,0)): s.limb([(a,b,3.0,z),(c,d,2.4,z)],'w',off=-.12)
    s.limb([(44,51,2.6,9)],'b'); s.px([(43,51),(45,51)],-.5); s.limb([(25,52,.9,9),(32,54,.9,9)],'b')
    return s
def brazier():
    s=Sculpt(26,34); s.mat('i','#000000 #ffffff')
    s.limb([(8,31,1.2),(12,18,1.2)],'i'); s.limb([(18,31,1.2),(14,18,1.2)],'i'); s.limb([(13,32,1.2,2),(13,18,1.4,2)],'i')
    s.limb([(9.5,26,.9,1),(16.5,26,.9,1)],'i')
    s.poly([(3,11),(23,11),(20,17),(16,20),(10,20),(6,17)],'i',z=4,round=4); s.limb([(3,11,1.3,8),(23,11,1.3,8)],'i',off=.1)
    for a in (4,13,22): s.limb([(a,9,.9,9),(a,7,.5,9)],'i')
    return s

@njit(cache=True)
def shadow(px_,py_,ph,lx,ly,lh,oc):
    h,w=px_.shape; out=np.ones((h,w))
    for j in range(h):
        for i in range(w):
            x,y,z=px_[j,i],py_[j,i],ph[j,i]
            for k in range(oc.shape[0]):
                cx,cy,rx,ry,hh=oc[k]
                # segment vs ellipse in the ground plane
                ax=(x-cx)/rx; ay=(y-cy)/ry; bx=(lx-cx)/rx; by=(ly-cy)/ry
                if z>0 and ax*ax+ay*ay<2.5: continue
                dx=bx-ax; dy=by-ay; L=dx*dx+dy*dy
                if L==0: continue
                t=-(ax*dx+ay*dy)/L
                if t<=0.0 or t>=1: continue
                qx=ax+dx*t; qy=ay+dy*t
                if qx*qx+qy*qy<1 and z+(lh-z)*t<hh: out[j,i]=0; break
    return out

def light(x,y,h,rng,pow_,warm,flat):
    """y = ground line of the lamp. Only the window it can reach is computed."""
    x0,x1=int(max(0,x-rng)),int(min(W,x+rng+1)); y0,y1=int(max(0,y-rng/YS-60)),int(min(H,y+rng/YS+30)); w=(slice(y0,y1),slice(x0,x1))
    P=G['p'][w]; d=np.stack([x-P[...,0],y*YS-P[...,1],h-P[...,2]],-1); q=np.linalg.norm(d,axis=-1)+1e-6
    nl=(G['n'][w]*d).sum(-1)/q; nl=np.where(P[...,2]>0,np.clip(nl*.75+.25,0,1),np.clip(nl*1.1+.12,0,1.2))
    f=np.clip(1-q/rng,0,1)**1.6
    near=[o for o in occ if abs(o[0]-x)<rng and abs(o[1]-y*YS)<rng] or [(-999.,-999.,1.,1.,0.)]
    sh=shadow(P[...,0].copy(),P[...,1].copy(),P[...,2].copy(),float(x),float(y*YS),float(h),np.array(near,float))
    warm[w]+=pow_*f*nl*(.12+.88*sh); flat[w]+=pow_*f*(.12+.88*sh)

def basin():
    """round purification basin on the cross of the two ways"""
    e=lambda R,up:np.sqrt((Xg-BX)**2+((Yg-BY+up)/.62)**2)<R
    nz=(np.round(noise(W,H,5,401,2)*5)/5-.5)*.10; top=e(54,8)&~e(45,8); body=(np.logical_or.reduce([e(54,u) for u in range(9)]))&~e(54,8); ins=e(45,8); water=ins&e(45,3)
    an=np.arctan2((Yg-BY+8)/.62,Xg-BX); joint=np.mod(an*9/np.pi,1)*9<.0+.55
    for m,n,t in ((body,(0,.95,.3),-.02),(top,(0,0,1),.12),(ins,(0,.9,.3),-.16),(water,(0,0,1),-.2)):
        G['m'][m]=MAT['stone'][0]; G['n'][m]=n; G['t'][m]=(nz+t)[m]; G['floor'][m]=False; G['prop'][m]=True; G['p'][m]=np.stack([Xg,np.full((H,W),(BY+20)*YS) if t==-.02 else Yg*YS,np.full((H,W),6.)],-1)[m]
    G['t'][(top|body)&joint]-=.2; G['t'][body&~np.roll(body,1,0)]-=.14; G['t'][top&~np.roll(top,1,0)]+=.08
    G['t'][(~body)&np.roll(body,2,0)&G['floor']]-=.25
    G['water']=water; occ.append((BX,BY*YS,54,54*.62*YS,8))
def skull():
    s=Sculpt(12,11); s.mat('s','#000000 #ffffff'); s.limb([(6,5,3.4)],'s'); s.limb([(6.5,8,2.0,1)],'s'); s.px([(5,5),(5,6),(8,5),(8,6)],-.5); s.px([(6,9),(8,9)],-.3); return s
def bones(seed):
    r=np.random.default_rng(seed); s=Sculpt(22,12); s.mat('s','#000000 #ffffff')
    for i in range(4): a,b=r.uniform(3,18),r.uniform(3,9); t=r.uniform(-.7,.7); l=r.uniform(3,6); s.limb([(a-l*np.cos(t),b-l*np.sin(t)*.6,1.1,i),(a+l*np.cos(t),b+l*np.sin(t)*.6,1.0,i)],'s')
    return s
def altar():
    s=Sculpt(72,40); s.mat('s','#000000 #ffffff')
    s.poly([(8,20),(64,20),(61,38),(11,38)],'s',z=0,round=2); 
    for x in (20,36,52): s.limb([(x,23,2.4,2),(x,35,2.0,2)],'s')
    s.poly([(3,8),(69,8),(71,20),(1,20)],'s',z=6,round=1); m=s.z>5; yy=np.mgrid[0:40,0:72][0]
    s.n[m&(yy<17)]=(0,-.9,.42); s.off[m&(yy==17)]-=.15
    return s
def candle(h):
    s=Sculpt(7,h+5); s.mat('s','#000000 #ffffff'); s.limb([(3,h+2,1.9),(3,h,1.3),(3,4,1.2)],'s'); return s
