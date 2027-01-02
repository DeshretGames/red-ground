"""Draws the whole court (3x3 screens) and saves it: world.png + light maps for the characters"""
from scene import *
r=np.random.default_rng(42); st=['stone'];ir=['iron'];bo=['bone'];wd=['wood']
floor()
# ---- the court ends where the ground has fallen away ----
e=noise(W,H,40,310,3)*40+noise(W,H,11,311,2)*12
void=(Yg>WALL+6)&((Xg<e-4)|(W-1-Xg<np.roll(e,300,0)-4)|(H-1-Yg<e*.8+2))
void=ndi.binary_opening(void,iterations=2)|(void&((Xg<3)|(Xg>W-4)|(Yg>H-4)))
# ================= THE PLAN =================
# north: temple wall, chained gate, the seal before it, two colossi beside it (west one fell)
# a paved way runs gate -> basin -> ruined south gate, between two rows of columns
# a second way crosses it: west to cages and altar, east to the tombs and the pyre
big=[]                                   # footprints, so that nothing stands inside something else
def foot(x,y,rx,ry,name):
    for X,Y,RX,RY,n in big:
        if ((x-X)/(rx+RX))**2+((y-Y)/(ry+RY))**2<.98: print('OVERLAP',name,(x,y),n,(X,Y))
    big.append((x,y,rx,ry,name))
LA=[];FIRE=[];SC=[];CA=[];things=[];DUST=[]
def T(y,f): things.append((y,f))
def P(x,y,h,s,w=13): foot(x,y-4,w+4,8,'pillar'); T(y,lambda:put(pillar(h,s,w),x,y,st,cast=(0,-5,w+2,w*.72,h-4),seed=s,tone=.09))
def B(x,y): foot(x,y,9,5,'brazier'); T(y,lambda:put(brazier(),x,y,ir,cast=(0,-1,6,4,14),seed=8)); LA.append((x,y+2,30,150,1.0)); FIRE.append((x-.5,y-23,9,20,int(x+y)))
def D(x,y,s): foot(x,y-7,20,8,'drum'); T(y,lambda:put(drum(s),x,y,st,cast=(0,-6,18,8,16),seed=s,tone=.05))
def K(x,y,s,R): T(y,lambda:put(rock(s,R),x,y,st,cast=(0,-2,R*.9,R*.6,R) if R>4 else None,seed=s,tone=.03))
def O(f,x,y,m,rx,ry,name,cast=None,**k): foot(x,y-ry*.6,rx,ry,name); T(y,lambda:put(f,x,y,m,cast=cast,**k))
def rubble(x,y,rx,ry,n,s):
    q=np.random.default_rng(s)
    for i in range(n):
        for _ in range(20):
            a=q.uniform(0,6.28); d=q.uniform(.75,1.25); X,Y=x+np.cos(a)*rx*d,y+np.sin(a)*ry*d; R=int(q.choice([2,3,4,6],p=[.3,.35,.25,.1]))
            if Y>WALL+16 and all(((X-u)/(p+R))**2+((Y-v)/(g+R*.6))**2>1 for u,v,p,g,_ in big): K(X,Y,s*10+i,R); break
# wall: pairs around the gate
for x in (658,781,420,1019,222,1217): LA.append((x,WALL+13,42,130,.9)); SC.append(x)
wall(); gate(); steps()
for i,x in enumerate((598,842,320,1119,130,1309)): put(statue((1,0,1,1,0,1)[i]),x,WALL+8,st,cast=(0,-3,15,9,50),seed=2+i,tone=.07); foot(x,WALL+4,18,6,'statue')
# columns, same step on both sides. Short ones broke, and their pieces lie beside them
CL=(96,88,30,96,54); CR=(62,90,96,34,88)
for i,y in enumerate((106,266,520,640,750)):
    P(508,y,CL[i],5+i); P(930,y,CR[i],8+i*3)
D(903,140,40); rubble(915,128,34,16,5,31)
D(470,532,41); D(432,544,42); D(392,540,43); rubble(450,538,64,18,9,32)
D(972,652,44); D(1012,664,45); rubble(985,656,56,16,8,33)
D(470,758,46); rubble(480,752,36,12,5,34)
# colossi
O(colossus(True),432,190,st,36,13,'feet',(0,-8,30,12,26),seed=51,tone=.08); O(colossus(),1006,190,st,36,13,'colossus',(0,-8,30,12,120),seed=52,tone=.20)
O(fallen_head(),558,214,st,27,12,'head',(0,-8,22,10,34),seed=9,tone=.13); rubble(486,200,46,16,8,35)
K(470,214,77,10); K(398,206,78,8)
B(592,252); B(846,252)
B(948,214); B(1064,214); LA[-1]=(1064,216,24,110,.62); LA[-2]=(948,216,24,110,.62)
# basin
basin(); foot(BX,BY,56,35,'basin'); B(620,452); B(816,452); 
for x in (668,770): O(post(22),x,398,st,6,4,'post',(0,-2,5,4,18),seed=x)
# south gate: two great posts, the lintel lies broken between them and the edge
P(640,716,74,61,17); P(798,716,52,62,17); D(836,744,47); rubble(800,730,50,18,9,36); B(660,612); B(776,612)
# west way: cages, then the altar below it
O(cage(True),120,396,ir+bo,14,6,'cage',(0,-3,11,6,24),seed=71); O(cage(False),166,388,ir+bo,14,6,'cage',(0,-3,11,6,24),seed=72); O(cage(True),330,392,ir+bo,14,6,'cage',(0,-3,11,6,24),seed=73); O(cage(False),376,386,ir+bo,14,6,'cage',(0,-3,11,6,24),seed=74); B(240,396)
O(altar(),AX,AY,st,36,11,'altar',(0,-8,34,12,26),seed=12,tone=.12); B(AX-78,AY+6); B(AX+78,AY+6)
for a in (20,58,90,122,160): 
    x,y=int(AX+np.cos(np.radians(a))*113),int(AY+18+np.sin(np.radians(a))*113*.62); O(post(30),x,y,st,6,4,'post',(0,-2,5,4,26),seed=a,tone=.06)
# north west: dead tree
O(tree(),TX,TY,wd,20,8,'tree',(0,-3,8,6,80),seed=81,tone=.16); rubble(TX,TY+2,34,15,10,37); D(120,210,48); P(92,196,40,49); rubble(108,206,40,16,5,38)
# north east: tombs in rows, the nearest ones are open
for i,(x,y,k) in enumerate(((1138,206,0),(1222,206,0),(1306,206,1),(1138,292,0),(1222,292,2),(1306,292,0),(1138,378,2),(1222,378,1),(1306,378,0))): O(tomb(k),x,y,st+bo,19,23,'tomb',(0,-14,16,16,14),seed=90+i,tone=.07)
B(1180,270); B(1264,270); B(1094,380); B(1264,380)
for i,(x,y) in enumerate(((1100,226),(1344,224),(1264,214),(1180,214),(1180,386))): O(urn(i%3==1),x,y,wd,6,4,'urn',seed=i,tone=.10)
# south east: the pyre
O(pyre(),PX,PY+12,wd+bo,38,12,'pyre',(0,-8,26,10,22),seed=82,tone=.02); LA.append((PX,PY+22,20,120,.85)); B(1092,660); B(1310,660)
for x,y in ((1120,566),(1282,566)): O(post(30),x,y,st,6,4,'post',(0,-2,5,4,26),seed=x,tone=.06)
O(heap(),322,730,bo,30,9,'heap',(0,-5,24,8,14),seed=83,tone=.14); rubble(322,726,40,14,5,39)
O(logs(),1046,724,wd,26,9,'logs',(0,-5,22,8,16),seed=84,tone=.12)
# guards at both ends of the crossing way
for x in (72,1368):
    for y,hd in ((404,x<700),(500,x>700)): O(statue(hd),x,y,st,17,7,'guard',(0,-3,15,9,50),seed=x+y,tone=.09)
# candles and bones where people prayed or died
for x,y,h in ((AX-28,AY-20,7),(AX-22,AY-18,4),(AX+22,AY-19,6),(AX+30,AY-21,9)): CA.append((x,y,h))
for x,y,h in ((AX-34,AY+14,5),(AX+34,AY+15,6),(AX+40,AY+13,4),(AX-44,AY+12,8),(984,212,6),(990,216,4),(1022,213,7),(1028,217,4),(1214,214,5),(1204,300,6),(1240,300,4)): CA.append((x,y,h))
def BN(x,y,s): foot(x+3,y,10,4,'bones'); T(y,lambda:(put(bones(s),x+8,y+1,bo,seed=s,tone=-.02),put(skull(),x,y+2,bo,seed=s,tone=.02)))
for i,(x,y) in enumerate(((AX-24,AY+40),(AX+18,AY+56),(146,410),(1160,650),(1244,646),(1206,398),(706,712),(560,330))): BN(x,y,i)
# an old fight: swords left in the floor and bodies, thickest at the south gate and around the basin
for i,(x,y) in enumerate(((592,392),(852,500),(600,560),(840,580),(700,690),(742,674),(612,676),(590,330),(872,350),(1050,500),(1120,488),(420,620),(330,480),(440,300),(380,330),(1000,300),(1050,330),(1020,560),(560,700),(880,690),(976,720),(1120,740),(1290,490),(70,330),(140,490),(420,690),(390,750),(180,716),(1240,740))):
    O(sword((-1,.6,-.4,1,.2)[i%5]),x,y,ir,3,2,'sword',seed=i,tone=.14)
    if i%2==0 and not G['way'][int(y+14),int(x-16)]: BN(x-16,y+14,20+i)
# ---- the broken edge: a row of posts with chains once stood along it ----
POST=[]
def edge(xs):
    last=None
    for i,(x,y) in enumerate(xs):
        if r.random()<.30 or any(((x-u)/(p+8))**2+((y-v)/(g+5))**2<1 for u,v,p,g,_ in big): last=None; continue
        O(post(18),x,y,st,5,3,'rail',(0,-2,4,3,14),seed=i,tone=.07)
        if last: POST.append((last,(x,y)))
        last=(x,y)
L0=[(int(np.argmax(~void[y]))+9,y) for y in range(150,744,44)]; R0=[(W-int(np.argmax(~void[y][::-1]))-10,y) for y in range(150,744,44)]
S0=[(x,H-int(np.argmax(~void[::-1,x]))-7) for x in range(70,1390,44)]
edge(L0); edge(R0); edge([p for p in S0 if p[0]<600]); edge([p for p in S0 if p[0]>850])
for i,(x,y) in enumerate(L0[1::3]+R0[::3]+S0[2::4]): rubble(x+(12 if x<700 else -12),y-4,18,10,3,60+i)
# ---- blood: dragged from the cages to the altar, spilled where the fights were ----
for x,y,R,s,q in ((784,112,9,91,1.6),(656,214,9,92,1.6),(868,160,7,93,1.6),(712,92,6,94,2.2),(AX,AY+12,9,95,2.0),(AX-4,AY+44,7,96,1.7),(700,700,9,98,1.8),(800,560,7,99,1.5),(590,400,7,100,1.6),(1060,500,9,101,1.6),(420,630,8,102,1.5),(1222,330,6,103,1.5),(440,310,7,104,1.5),(1000,312,7,105,1.5),(1130,726,7,106,1.5)): blood(x,y,R,s,q)
drag(780,112,825,176,5,90); drag(166,398,214,548,6,120); drag(336,404,268,548,5,121); drag(700,700,722,600,5,122); drag(262,622,308,716,4,123)
ash=((Xg-PX)/58)**2+((Yg-PY-2)/26)**2+(noise(W,H,12,301,2)-.5)*1.1<.9; ash&=G['floor']; G['m'][ash]=MAT['dirt'][0]; G['t'][ash]-=.06
earth=((Xg-TX)/36)**2+((Yg-TY+2)/17)**2+(noise(W,H,9,302,2)-.5)*1.3<.8; earth&=G['floor']; G['m'][earth]=MAT['dirt'][0]; G['t'][earth]+=.02
import scene
OBJ=[]; _put=scene.put
def put(s,x,y,*a,**k):
    _put(s,x,y,*a,**k); x0,y0=int(x-s.w//2),int(y-s.h+1); OBJ.append(dict(x=int(x),base=int(y),box=[max(0,x0),max(0,y0),min(W,x0+s.w)-max(0,x0),min(H,y0+s.h)-max(0,y0)]))
for y,f in sorted(things,key=lambda t:t[0]): f()
for x,y,h in CA: put(candle(h),x,y,bo,seed=h)
LA+=[(AX-26,AY-12,26,70,.75),(AX+28,AY-12,26,70,.75),(1006,214,14,60,.5)]; CA=[(x,y-h-1) for x,y,h in CA]
am=((Xg-AX)/26)**2+((Yg-AY+28)/4)**2+(noise(W,H,7,300,2)-.5)*1.4<.8; am&=(abs(Xg-AX)<32)&(Yg>AY-34)&(Yg<AY-20); G['m'][am]=MAT['blood'][0]
void&=~G['prop']; G['floor'][void]=False
# ---- light ----
n=G['n']; upr=G['p'][...,2]>0
up=np.clip(n[...,2]*.55-n[...,0]*.5-n[...,1]*.15+.45,0,1.3)
pool=np.clip(1-np.sqrt(((Xg-718)/250)**2+((Yg-165)/150)**2),0,1)
moon=np.clip((noise(W,H,190,320,2)-.38)*2.2,0,1)
for x,y,a in ((250,235,170),(718,745,190),(330,725,150),(1030,730,150),(1200,480,150),(430,360,130),(1010,330,140)): moon=np.maximum(moon,np.clip(1.25-np.hypot(Xg-x,(Yg-y)*1.45)/a,0,1))   # moonlight where there is no fire
cold=.15*(.6+.45*up)+up*(.265+.20*moon+pool**.9*.225)+np.where(upr,.075,0)
cold[Yg<WALL]*=.62
cold[G['gate']]=0
gd=np.hypot((Xg-720)/1.2,(Yg-WALL-2)*1.1); cold+=np.where(Yg>=WALL,np.clip(1-gd/62,0,1)**1.5*.26,0)
warm=np.zeros((H,W)); wflat=np.zeros((H,W))
for l in LA: light(*l,warm,wflat)
# puddles: flat and dark, they carry the fire and the sky
wn=noise(W,H,42,137,3); wet=(wn>.685)&G['floor']&(Yg>WALL+16)&(G['m']!=MAT['blood'][0])
wet=ndi.binary_opening(wet&~G['way'],iterations=1)|G['water']
refl=np.zeros((H,W)); rip=np.round(np.sin(Yg*1.7)*1.3+np.sin(Yg*.6)*1.5)
for l in LA:
    z=(slice(int(l[1])+3,int(l[1])+90),slice(max(0,int(l[0])-14),int(l[0])+15)); dx=abs(Xg[z]-l[0]+rip[z]); dy=Yg[z]-l[1]; refl[z]+=np.clip(1-dx/(6+dy*.06),0,1)*np.clip(1-dy/90,0,1)*1.1
L=cold+warm+G['t']*np.clip(.40+(cold+warm)*1.1,0,1.0); ww=warm/(warm+cold*.9+1e-6)
gl=(noise(W,H*4,18,139,2)[::4][:H]>.62)
L=np.where(wet,(cold*.68+warm*.45)+gl*.16+refl,L); ww=np.where(wet,np.maximum(ww*.6,np.clip(refl*2,0,1)),ww)
L=np.where(wet&~np.roll(wet,-1,0),L+.24,L); L=np.where(wet&~np.roll(wet,1,0),L-.10,L)
bm=G['m']==MAT['blood'][0]; L=np.where(bm,L*.95+.02,L)
K_=9; idx=np.clip((np.where(G['floor'],L*.86,L)*K_*.92).astype(int),0,K_-1); idx=clean(idx,G['m'],3); wq=clean(np.round(np.clip(ww,0,1)*3).astype(int),G['m'],2)/3
img=np.zeros((H,W,3))
for nme,(i,c,w) in MAT.items():
    t=G['m']==i; img[t]=(c[idx]*(1-wq[...,None])+w[idx]*wq[...,None])[t]
# cliff under the broken edge, then nothing
cols=ramp('#1c2533 #161d29 #111721 #0c1119 #080c13 #05070c'); dist=np.full((H,W),99)
for k in range(18,0,-1):
    sh=np.roll(~void,k,0); sh[:k]=False; dist=np.where(void&sh,k,dist)
nn=noise(W,H,6,330,2); dd=dist+(nn*7).astype(int); img[void]=cols[np.clip((dd-2)//3,0,5)][void]
mist=noise(W,H*2,70,331,3)[::2][:H]; img[void&(mist>.58)]=hx('#0a111b'); img[void&(mist>.66)]=hx('#101a27')
img[void&(dist==1)]=hx('#05060b')
g=G['gate']; np.savez_compressed('mask.npz',void=void); m=noise(W,H,16,140,3)*.45+(Yg/WALL)*.62; cs=ramp('#03040a #060a14 #0a1220 #101d2e #182c3e #24404f #365a66'); img[g]=cs[np.clip((m*7-.6).astype(int),0,6)][g]
def dot(x,y,c,a=1):
    x,y=int(round(x)),int(round(y))
    if 0<=x<W and 0<=y<H: img[y,x]=img[y,x]*(1-a)+np.array(hx(c))*a
def chain(x0,y0,x1,y1,sag,lit='#5a6d74',mid='#2f3d4a',dk='#0a0d15'):
    n=int(max(abs(x1-x0),abs(y1-y0),1)*1.1); q=0;last=None
    for i in range(n+1):
        t=i/n;x=x0+(x1-x0)*t;y=y0+(y1-y0)*t+sag*4*t*(1-t); p=(round(x),round(y))
        if p==last: continue
        last=p;q+=1;k=q%4; v=abs(y1-y0)>abs(x1-x0)
        if k in(0,1): dot(p[0]+v,p[1]+(not v),dk); dot(p[0]-v,p[1]-(not v),mid); dot(p[0],p[1],dk if k else mid)
        else: dot(p[0],p[1],lit if k==2 else mid)
chain(694,20,746,42,9); chain(746,18,693,46,10)
for x,l in ((542,34),(546,22),(892,44),(897,20),(470,38),(290,28),(296,46),(960,30),(1060,40),(1165,24),(1240,48),(100,30)): chain(x,-1,x,l,0)
# ground mist: a few flat sheets, not at the centre of the seal
fog=noise(W,H*3,60,151,3)[::3][:H]*.95-.30*pool
for th,a in ((.60,.10),(.70,.12)): t=(fog>th)&G['floor']; img[t]=img[t]*(1-a)+np.array(hx('#3b5064'))*a
over=np.zeros((H,W,4),np.uint8); over[G['prop'],:3]=np.clip(img,0,255)[G['prop']]; over[G['prop'],3]=255
nofire=np.clip(img,0,255).astype(np.uint8)
FI=['#7a2412','#c2431a','#f0802a','#ffc04d','#fff0b0']
def fire(x,y,w,h,seed):
    x0,x1,y0,y1=int(x-w*2),int(x+w*2),max(0,int(y-h-2)),int(y+2); X=Xg[y0:y1,x0:x1];Y=Yg[y0:y1,x0:x1]; f=noise(X.shape[1],X.shape[0],5,seed,2)
    for s,c in zip((1,.84,.66,.46,.26),FI):
        v=(y-Y)/(h*s); u=(X-x+np.sin(Y*.55+seed)*1.4*np.clip(v,0,1))/(w*s); t=(v>=0)&(v<=1)&(abs(u)<(1-np.clip(v,0,1)**1.3)*(.75+.7*(f-.3))); img[y0:y1,x0:x1][t]=hx(c)
    q=np.random.default_rng(seed)
    for i in range(6): dot(x+q.normal(0,w),y-h-q.uniform(0,22),FI[int(q.integers(1,4))])
for (x0,y0),(x1,y1) in POST: chain(x0,y0-12,x1,y1-12,5)
for i,(x,y,w_,h_) in enumerate(((PX-14,PY-2,4,9),(PX+6,PY-8,5,13),(PX+20,PY+2,3,7))): fire(x,y,w_,h_,40+i)
q=np.random.default_rng(5)
for i in range(70):
    x,y=PX+q.normal(0,19),PY+q.normal(2,7)
    if G['prop'][int(y),int(x)] or abs(x-PX)<30: dot(x,y,FI[int(q.integers(0,3))])
for x in SC:
    for yy in range(33,44): dot(x,yy,'#16100f'); dot(x+1,yy,'#4a2f23')
    for xx in range(-3,5): dot(x+xx,32,'#8b6446'); dot(x+xx,33,'#2c201f')
    for xx in range(-2,4): dot(x+xx,34,'#2c201f')
    fire(x+.5,31,4.5,15,x)
for f in FIRE: fire(*f)
for x,y in CA: dot(x,y,'#ffc04d'); dot(x,y-1,'#fff0b0'); dot(x,y-2,'#f0802a')
img=np.clip(img,0,255).astype(np.uint8); Image.fromarray(img).save('world.png')
np.savez_compressed('light.npz',cold=cold.astype('f4'),warm=wflat.astype('f4'),lamps=np.array(LA,float))
print(len(Image.fromarray(img).getcolors(1<<20)),'colours')

import json
Image.fromarray(nofire).save('court-nofire.png'); Image.fromarray(over,'RGBA').save('court-standing.png')
json.dump(dict(size=[W,H],screen=[VW,VH],scale=4,wall=WALL,
  solid=[dict(name=n,x=int(x),y=int(y),rx=int(a),ry=int(b)) for x,y,a,b,n in big if n not in('bones','sword','urn')],
  standing=OBJ,flames=[dict(x=float(f[0]),y=int(f[1]),w=f[2],h=f[3]) for f in FIRE]+[dict(x=x+.5,y=31,w=4.5,h=15) for x in SC]),open('court.json','w'),indent=0)
Image.fromarray((void*255).astype(np.uint8)).save('court-void.png')
small=lambda a:np.clip(a[:808].reshape(101,8,180,8).mean((1,3))*200,0,255).astype(np.uint8)
Image.fromarray(np.stack([small(wflat),small(cold),small(cold)*0],-1)).save('court-light.png')
