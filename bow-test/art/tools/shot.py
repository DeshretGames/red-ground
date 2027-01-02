"""One moment of the game: a 480x270 window on the court, with the characters in it."""
import sys
from px import *
import sprites as SP
W,H,WALL=480,270,70
world=np.array(Image.open('world.png').convert('RGB')).astype(float); lt=np.load('light.npz'); void=np.load('mask.npz')['void']
EMIT={hx(c) for c in (SP.EYE,SP.EYEH,'#b6ff3c','#7dff3a','#3fd12e','#eaffb0','#f4e7c0','#c2431a')}
small=[SP.small(v) for v in (0,1,2)]; medp=SP.medium(True); ART=dict(big=SP.big_r(),med=SP.medium(),hero=SP.archer(),s0=small[0],s1=small[1],s2=small[2]); ARR=SP.arrow()
class Shot:
    def __init__(s,cx,cy):
        s.cx,s.cy=cx,cy; w=(slice(cy,cy+H),slice(cx,cx+W)); s.img=world[w].copy(); s.cold=lt['cold'][w]; s.warm=lt['warm'][w]
        s.lamps=[(l[0]-cx,l[1]-cy,*l[2:]) for l in lt['lamps']]; s.Y,s.X=np.mgrid[0:H,0:W].astype(float); s.floor=(s.Y+cy>=WALL)&~void[w]; s.acts=[]
    def dot(s,x,y,c,a=1):
        x,y=int(round(x)),int(round(y))
        if 0<=x<W and 0<=y<H: s.img[y,x]=s.img[y,x]*(1-a)+np.array(hx(c))*a
    def add(s,name,x,y,flip=False): s.acts.append((y,lambda:s.actor(name,x,y,flip)))
    def actor(s,name,x,y,flip=False):
        sp=medp if name=='medp' else ART[name]; sp=sp[:,::-1] if flip else sp; h,w=sp.shape[:2]; x0,y0=int(x-w//2),int(y-h+1)
        sw,sd={'big':(30,8),'med':(13,4),'hero':(11,3.5),'medp':(.1,.1)}.get(name,(12,3)); lo={'hero':1.0,'medp':1.0}.get(name,.68)
        z=(slice(max(0,int(y)-6),int(y)+4),slice(max(0,int(x)-8),int(x)+8)); c,wa=float(np.median(s.cold[z])),float(np.median(s.warm[z]))
        lev=np.clip(round((.42+c*.75+wa*.8)*8)/8,lo,1.15); mix=np.clip(wa/(wa+c+.01),0,1); tint=lev*(np.array([.84,.94,1.04])*(1-mix)+np.array([1.14,.94,.74])*mix)
        t=(((s.X-x)/sw)**2+((s.Y-y+1)/sd)**2<1)&s.floor; s.img[t]*=.42
        near=max(s.lamps,key=lambda l:l[4]*max(0,1-np.hypot(l[0]-x,(l[1]-y)*1.35)/l[3])); rs=max(0,1-np.hypot(near[0]-x,(near[1]-y)*1.35)/near[3])*near[4]
        body=(sp[...,3]>0)&(sp[...,:3].sum(-1)>40); e=body&~np.roll(body,-1 if near[0]>x else 1,1)
        for j,i in zip(*np.nonzero(sp[...,3])):
            X,Y=x0+i,y0+j
            if not(0<=X<W and 0<=Y<H): continue
            col=sp[j,i,:3].astype(float)
            if tuple(int(v) for v in sp[j,i,:3]) not in EMIT:
                col=col*tint
                if e[j,i] and rs>.12: a=min(.75,rs*1.1); col=col*(1-a)+np.array([240,140,62])*a*(.45+.55*sp[j,i,:3].mean()/200)
            s.img[Y,X]=np.clip(col,0,255)
    def stuck(s,x,y,dx,dy,n=13):
        """an arrow in the body, tail towards the archer: dark edge, pale shaft, white feathers"""
        P=[(x-dx*k,y-dy*k) for k in range(n)]
        for a,b in P:
            for o in (-1,1): s.dot(a,b+o,'#07070c')
        for k,(a,b) in enumerate(P): s.dot(a,b,'#ece0bd' if k<n-4 else '#f6f4ea')
        for a,b in P[-4:]: s.dot(a,b-1,'#f6f4ea'); s.dot(a,b+1,'#a3a7a4'); s.dot(a,b-2,'#07070c'); s.dot(a,b+2,'#07070c')
        s.dot(P[-1][0]-1,P[-1][1]-1,'#f6f4ea'); s.dot(P[-1][0]-1,P[-1][1]+1,'#a3a7a4')
        s.dot(x+1,y,'#96261f'); s.dot(x+1,y+1,'#96261f'); s.dot(x,y+1,'#67161c')
    def poisoned(s,PX,PY): s.acts.append((PY,lambda:s._poi(PX,PY)))
    def _poi(s,PX,PY):
        q=np.sqrt((s.X-PX)**2+((s.Y-PY+4)*1.4)**2); lv=np.clip(np.ceil((1-q/50)*4)/4,0,1)*.5; lum=s.img.mean(-1,keepdims=True)/255
        t=s.floor; s.img[t]=(s.img+lv[...,None]*np.array([40,110,30])*(.45+1.3*lum))[t]
        q=((s.X-PX-1)/20)**2+((s.Y-PY)/5)**2+(noise(W,H,7,201,2)-.5)*1.1; m=q<.8
        s.img[m]=hx('#17331a'); s.img[m&np.roll(m,1,0)&np.roll(m,-1,0)]=hx('#2a5a20'); s.img[m&(noise(W,H*3,9,202,2)[::3][:H]>.60)]=hx('#4a8f26')
        for dx,dy in ((-13,1),(8,3),(15,0)): s.dot(PX+dx,PY+dy,'#b6ff3c'); s.dot(PX+dx+1,PY+dy,'#7dff3a')
        s.actor('medp',PX,PY,True)
        s.stuck(PX+4,PY-36,.86,.62,15); s.stuck(PX,PY-22,1,.0,17); s.stuck(PX+1,PY-12,1,-.22,15)
        for x,y,r in ((PX+9,PY-53,3),(PX+2,PY-63,2),(PX+20,PY-40,2),(PX+13,PY-68,1),(PX+24,PY-52,1)):
            P={1:[(0,0)],2:[(0,0),(1,0),(0,1),(1,1)],3:[(1,0),(0,1),(2,1),(1,2),(1,1)]}[r]
            for a,b in P: s.dot(x+a,y+b,'#7dff3a' if (a,b)!=(1,1) else '#3fd12e')
            if r>1: s.dot(x,y+(r==3),'#eaffb0')
    def arrow(s,ax,ay):
        for k in range(28):
            a=.8*(1-k/28); s.dot(ax-11-k,ay,'#eef4f0',a)
            if k<12: s.dot(ax-11-k,ay-1,'#9db0b0',a*.45); s.dot(ax-11-k,ay+1,'#9db0b0',a*.45)
        for j,i in zip(*np.nonzero(ARR[...,3])): s.dot(ax-11+i,ay-2+j,'#%02x%02x%02x'%tuple(ARR[j,i,:3]))
    def save(s,name,arrow=None):
        for _,f in sorted(s.acts,key=lambda a:a[0]): f()
        if arrow: s.arrow(*arrow)
        r=np.random.default_rng(77)
        for i in range(40): s.dot(r.uniform(0,W),r.uniform(20,H),'#8fa3ac',r.choice([.25,.4]))
        q=((s.X-W/2)/(W*.5))**4+((s.Y-H/2)/(H*.5))**4; s.img*=np.where(q>1.15,.72,np.where(q>.75,.86,1))[...,None]
        o=Image.fromarray(np.clip(s.img,0,255).astype(np.uint8)); o.save(name+'-native.png'); o.resize((W*4,H*4),0).save(name+'.png')
if __name__=='__main__':
    a=Shot(480,0)
    a.add('big',146,172); a.add('hero',232,166); a.poisoned(330,170); a.add('med',372,128,True)
    for n,x,y,f in (('s1',38,250,False),('s2',276,234,True),('s0',292,116,True),('s1',404,206,True),('s0',172,240,False),('s2',432,240,True),('s1',206,118,False)): a.add(n,x,y,f)
    a.save('shot1',(286,147))
    b=Shot(30,410)
    b.add('hero',292,226); b.poisoned(386,230); b.add('med',66,214); b.add('big',430,130,True)
    for n,x,y,f in (('s1',150,196,False),('s2',190,246,False),('s0',330,262,True),('s1',300,112,True),('s2',90,250,False)): b.add(n,x,y,f)
    b.save('shot2',(342,207))
    d=Shot(480,330)
    d.add('hero',240,196); d.poisoned(330,200); d.add('med',120,214); d.add('big',394,160,True)
    for n,x,y,f in (('s1',160,250,False),('s2',200,80,False),('s0',300,250,True),('s1',60,110,False)): d.add(n,x,y,f)
    d.save('shot3',(286,177))
