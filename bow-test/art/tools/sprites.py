from px import *
FLESH='#140c16 #271420 #43202a #653337 #874b45 #a8705c'
DEAD ='#110e18 #1f1926 #332a38 #4b404a #685a5c #8a7a74'
PALE ='#1a1822 #2f2c38 #4d4852 #75706f #a39a8c #d2c8b0'
BONE ='#2a2430 #544a50 #8b7c70 #c0ae90 #ece0bd'
IRON ='#0d0f16 #1b202b #303846 #515d6b #8796a0'
STONE='#12151f #20262f #343c46 #525b62 #7c8584'
CLOAK='#1b1720 #37303a #5f5552 #8f8270 #c2b494 #eee3c3'
LEATH='#150f14 #2b1c1c #4a2f26 #754c35 #a3734c'
GORE ='#1c0a12 #3c0f18 #67161c #96261f #c24a33'
EYE='#ff4a1f'; EYEH='#ffd27a'

def archer():
    s=Sculpt(44,44)
    for n,r in dict(cloak=CLOAK,bone=BONE,leath=LEATH,iron=IRON,dark='#0a0810 #120e18 #1c1622').items(): s.mat(n,r)
    # legs: braced stance
    s.limb([(18,30,2.6),(15,35,2.0),(13,39,1.7)],'leath'); s.limb([(13,40,1.6),(15,40.4,1.3)],'iron')
    s.limb([(21,30,2.6),(25,35,2.0),(26,39,1.7)],'leath',off=.05); s.limb([(26,40,1.6),(29,40.4,1.3)],'iron')
    # torn cape flowing back (left)
    y,x=np.mgrid[0:44,0:44]
    f=np.sin((x*1.0-y*.35)*1.15)*.55
    s.poly([(17,15),(21,18),(20,27),(17,31),(15,36),(13,32),(10,37),(9,32),(5,34),(7,28),(10,21),(13,16)],'cloak',z=1,round=3,folds=f,off=-.12)
    # quiver with arrows on back
    s.limb([(11,16,2.1,4),(14,25,1.8,4)],'leath')
    # torso
    s.limb([(19,18,4.0,3),(19.5,24,3.4,3),(19.5,30,4.0,3)],'leath')
    s.poly([(14,26),(24,26),(26,34),(23,32),(21,35),(19,32),(16,35),(14,32)],'cloak',z=5,round=2,folds=f*.8,off=-.05)
    s.limb([(15,26.5,1.0,9),(24,26.5,1.0,9)],'iron')
    # mantle
    s.poly([(13,17),(17,14),(23,14),(26,18),(24,22),(20,23),(16,22),(12,21)],'cloak',z=7,round=3,off=.02)
    # hood
    s.limb([(19,10,5.4,8),(17,12,4.6,8)],'cloak'); s.limb([(16,7,3.2,8),(12.5,8.5,1.2,8)],'cloak',new=False)
    s.limb([(22,11.2,2.9,13)],'dark')
    # front arm holding bow, straight out
    s.limb([(23,18,2.3,11),(28,18,1.8,11),(33,18,1.5,11)],'cloak',off=.05); s.limb([(30,18,1.8,12),(33,18,1.5,12)],'leath'); s.limb([(35,18,1.5,13)],'bone')
    # back arm, hand by the cheek just after release
    s.limb([(16,18,2.3,12),(11.5,17.5,2.0,13),(16,15.5,1.6,14)],'cloak'); s.limb([(17,15.3,1.5,15)],'bone')
    # quiver arrows
    for dx,dy in ((9,11),(11,10),(13,11)): s.line(dx,dy,dx+1,dy+4,'#8b7c70'); s.px([(dx,dy),(dx-1,dy),(dx,dy+1)],'#c0ae90')
    # eyes in hood
    s.px([(22,11),(24,11)],'#f4e7c0')
    # bone bow
    p=s.curve((31,4),(41,10),(36,18),'#ece0bd'); q=s.curve((36,18),(41,26),(31,32),'#c0ae90')
    s.px([(a-1,b) for a,b in p[2:-2]],'#8b7c70'); s.px([(a-1,b) for a,b in q[2:-2]],'#544a50')
    s.px([(30,3),(29,3),(30,33),(29,33)],'#ece0bd'); s.px([(36,17),(36,18),(36,19)],'#754c35')
    s.line(30,4,30,32,'#70767c')
    return s.render(tex=.10,seed=4)

def small(v=0):
    """Skitter: a flayed hound thing, spine out, too many legs, runs to the right"""
    s=Sculpt(38,26)
    for n,r in dict(f=FLESH,b=BONE,g=GORE).items(): s.mat(n,r)
    if v: return small_run(s,v)
    # far legs
    s.limb([(11,12,1.7,-4),(8,16,1.1,-4),(10,20,.8,-4)],'f',off=-.25); s.limb([(20,12,1.7,-4),(24,15,1.1,-4),(22,20,.8,-4)],'f',off=-.25)
    # body
    s.limb([(8,10,3.0),(13,8.5,3.6),(19,9,4.2),(23,10,3.0)],'f')
    # near legs: bent above the back like a spider
    s.limb([(10,12,2.0,3),(4,13,1.3,3),(5,17,1.0,3),(3,21,.7,3)],'f'); s.limb([(15,12,1.7,3),(13,16,1.2,3),(16,21,.7,3)],'f')
    s.limb([(21,11,2.0,3),(25,16,1.3,3),(27,21,.7,3)],'f')
    # head, long split jaw
    s.limb([(24,9,3.0,4),(28,10.5,1.9,4),(31,11,1.1,4)],'b',off=-.1); s.limb([(25,13,1.5,3),(30,15,.9,3)],'b',off=-.2)
    s.px([(27,13),(29,13),(28,12),(30,13)],'#3c0f18')
    s.px([(27,12),(29,12),(31,12)],'#ece0bd')
    # spine spikes
    for x,y,h in ((8,6,2),(11,4,3),(14,3,3),(17,3,3),(20,4,2)): s.line(x,y+1,x-1,y+1-h,'#c0ae90'); s.px([(x-1,y+1-h)],'#ece0bd')
    s.px([(25,8),(26,8)],EYE); s.px([(26,8)],EYEH)
    # ribs
    s.px([(14,9),(14,10),(17,9),(17,10),(17,11)],'#93625a')
    return s.render(tex=.16,seed=7)

def small_run(s,v):
    if v==1:   # full stretch, all feet off the ground but one
        s.limb([(12,13,1.7,-4),(6,16,1.1,-4),(2,15,.8,-4)],'f',off=-.25); s.limb([(23,12,1.7,-4),(29,16,1.1,-4),(34,17,.8,-4)],'f',off=-.25)
        s.limb([(9,11,2.8),(14,9,3.3),(20,9,4.0),(25,9,2.9)],'f')
        s.limb([(10,13,2.0,3),(5,18,1.3,3),(1,21,.8,3)],'f'); s.limb([(16,12,1.7,3),(13,18,1.1,3),(9,22,.7,3)],'f'); s.limb([(23,11,2.0,3),(28,17,1.3,3),(32,22,.7,3)],'f')
        hx0,hy0=3,-1
    else:      # coiled, head low, about to jump
        s.limb([(12,13,1.7,-4),(13,18,1.1,-4),(16,22,.8,-4)],'f',off=-.25); s.limb([(22,13,1.7,-4),(20,18,1.1,-4),(24,22,.8,-4)],'f',off=-.25)
        s.limb([(9,9,3.6),(14,8,4.0),(20,11,4.0),(24,13,2.9)],'f')
        s.limb([(9,11,2.4,3),(4,15,1.5,3),(7,19,1.1,3),(5,23,.7,3)],'f'); s.limb([(15,12,1.7,3),(17,18,1.1,3),(14,23,.7,3)],'f'); s.limb([(22,14,2.0,3),(27,18,1.3,3),(28,23,.7,3)],'f')
        hx0,hy0=1,4
    a,b=hx0,hy0
    s.limb([(24+a,9+b,3.0,4),(28+a,9.5+b,1.9,4),(31+a,10+b,1.1,4)],'b',off=-.1); s.limb([(25+a,13+b,1.5,3),(29+a,16+b,.9,3)],'b',off=-.2)
    s.px([(27+a,12+b),(28+a,12+b),(28+a,13+b),(29+a,13+b),(30+a,13+b),(29+a,14+b)],'#3c0f18'); s.px([(27+a,11+b),(29+a,11+b),(31+a,11+b),(28+a,14+b),(30+a,15+b)],'#ece0bd')
    top={1:((9,8,2),(12,6,3),(15,5,3),(18,5,3),(21,5,2)),2:((8,5,3),(11,4,3),(14,4,3),(17,6,3),(21,8,2))}[v]
    for x,y,h in top: s.line(x,y+1,x-1,y+1-h,'#c0ae90'); s.px([(x-1,y+1-h)],'#ece0bd')
    s.px([(25+a,8+b),(26+a,8+b)],EYE); s.px([(26+a,8+b)],EYEH)
    return s.render(tex=.16,seed=7+v)

def medium(poison=False):
    """Penitent: a hunched temple servant, head split into a maw, one arm grown into a blade of bone"""
    s=Sculpt(52,52)
    fl,cl,bo=(PALE,'#120c16 #24161f #3c232b #5a3535 #7d5146',BONE) if not poison else ('#0b1512 #14251b #213c23 #37592b #577c35 #86a84a','#0b120f #141f17 #223022 #35472b #4f6336','#15211a #2b4028 #4c6735 #7a944a #b0c070')
    for n,r in dict(f=fl,c=cl,b=bo,g=GORE,i=IRON,dark='#08060c #0e0a12').items(): s.mat(n,r)
    y,x=np.mgrid[0:52,0:52]; f=np.sin(x*1.3+y*.2)*.6
    # legs
    s.limb([(21,34,3.2),(17,40,2.2),(18,47,1.5)],'f',off=-.18); s.limb([(18,48,1.5),(21,48.4,1.2)],'f',off=-.1)
    s.limb([(26,34,3.2),(30,40,2.3),(28,47,1.6)],'f'); s.limb([(28,48,1.6),(32,48.4,1.2)],'f')
    # far arm, thin and too long
    s.limb([(28,18,2.6,-2),(36,24,1.8,-2),(39,32,1.3,-2)],'f',off=-.18)
    for a,b in ((41,36),(39,37),(37,36)): s.limb([(39,32,1,-2),(a,b,.5,-2)],'b',off=-.1)
    # body: hunch and ribs
    s.limb([(23,33,4.0),(21,27,4.4),(21,20,6.2),(25,16,5.2)],'f')
    # ragged robe
    s.poly([(17,29),(28,29),(31,36),(29,42),(27,38),(25,44),(23,39),(20,43),(19,38),(16,41),(15,35)],'c',z=6,round=2,folds=f)
    s.limb([(17,29.5,1.0,10),(28,30,1.0,10)],'i')
    # hood rag over hunch
    s.poly([(13,17),(17,12),(23,10),(28,12),(28,17),(24,20),(22,25),(19,21),(16,26),(14,22)],'c',z=7,round=4,folds=f*.5)
    # head: split vertically, hanging forward
    s.limb([(30,15,4.2,10),(33,18,3.0,10)],'f'); s.limb([(31,18,2.4,14),(35,23,1.4,14)],'g',off=-.1)
    s.limb([(33,13,2.0,15),(37,17,1.3,15),(38,21,.7,15)],'f',off=.1); s.limb([(29,20,1.8,15),(32,25,.9,15)],'f',off=-.1)
    s.px([(36,20),(35,18),(34,22),(32,21),(33,23)],'#ece0bd')
    # near arm -> heavy bone cleaver
    s.limb([(18,19,3.6,12),(12,26,2.8,12),(11,32,2.4,12)],'f')
    s.poly([(8,30),(14,31),(15,37),(12,43),(6,48),(3,48),(5,42),(6,36)],'b',z=13,round=3,off=-.05)
    s.limb([(11,31,2.6,16)],'g',off=.05)
    s.px([(5,46),(6,44),(4,47),(7,42)],'#96261f')
    # eyes
    s.px([(30,13),(32,12),(29,16)],EYE); s.px([(32,12)],EYEH)
    # nails / spikes in the back
    for a,b,c,d in ((14,15,10,11),(17,12,14,7),(21,10,20,5)): s.line(a,b,c,d,'#515d6b'); s.px([(c,d)],'#8796a0')
    if poison:
        V='#7dff3a'; v='#3fd12e'; h='#eaffb0'
        s.curve((16,18),(12,24),(12,31),V); s.curve((12,34),(11,39),(7,44),v); s.curve((30,37),(31,41),(29,45),v)
        for x,y,l in ((34,24,4),(40,38,3)):
            s.px([(x,y+k) for k in range(l)],V); s.px([(x,y+l)],h)
    return s.render(tex=.12,seed=3)

def big():
    """Idol-bearer: a bloated brute, a broken temple idol has grown into its back and is turning it to stone"""
    s=Sculpt(84,86,.84); s.oy=4.5
    for n,r in dict(f=DEAD,p=PALE,st=STONE,b=BONE,g=GORE,i=IRON,k='#07060b #0d0a12 #150e18',c='#0e0a13 #1b121b #2d1c24 #43292c #5f3c38').items(): s.mat(n,r)
    y,x=np.mgrid[0:86,0:84]; f=np.sin(x*1.1+y*.18)*.6
    # legs
    s.limb([(38,64,9,-3),(33,74,7,-3),(33,86,5.5,-3)],'f',off=-.2); s.limb([(32,89,5,-2),(38,90,3.5,-2)],'f',off=-.15)
    s.limb([(58,64,9.5),(62,76,7.5),(60,87,6)],'f',off=-.05); s.limb([(60,89.5,5.2),(67,90.5,3.6)],'f',off=-.05)
    # idol on the back: cracked stone head-slab, leaning out
    s.oy=-1.5
    # horned crown, one side snapped off
    s.limb([(11,10,3.0,-3),(5,3,2.0,-3),(6,-1,.8,-3)],'st',off=-.05); s.limb([(36,9,2.8,-3),(41,5,2.2,-3)],'st',off=-.1)
    s.limb([(24,6,3.0,-2),(24,1,1.2,-2)],'st',off=.02)
    s.poly([(8,15),(13,7),(24,4),(35,7),(41,15),(42,27),(37,40),(30,48),(17,46),(10,36),(7,26)],'st',z=-4,round=6)
    # angry brow: low in the middle
    s.limb([(9,14,2.0,6),(16,16,2.4,7),(22,20,2.0,8)],'st',off=.06); s.limb([(40,14,2.0,6),(33,16,2.4,7),(27,20,2.0,8)],'st',off=.06)
    s.limb([(24.5,18,1.5,7),(24.5,26,2.2,8)],'st',off=.05)
    s.poly([(9,18),(14,18.5),(21,23),(18,26.5),(11,24)],'k',z=6,round=1); s.poly([(40,18),(35,18.5),(28,23),(31,26.5),(38,24)],'k',z=6,round=1)
    # sunken cheeks and a screaming mouth
    s.poly([(17,31),(24,29.5),(32,31),(34,39),(28,47),(20,46),(15,39)],'k',z=7,round=1)
    for a in (19.5,24.5,29.5): s.limb([(a,31,1.5,10),(a,35,.7,10)],'st',off=.12)
    s.oy=4.5
    # torso
    s.limb([(48,64,13),(46,53,17),(47,40,16.5),(54,31,12)],'f')
    s.limb([(53,58,13,6),(55,50,11,6)],'f',new=False,off=.02)
    # far arm, dragging
    s.limb([(66,33,8,-2),(77,44,6.5,-2),(81,57,5.5,-2)],'f',off=-.2); s.limb([(81,61,5.3,-1)],'f',off=-.16)
    for a,b in ((77,69),(81,71),(86,69)): s.limb([(a,63,2.0,1),(a,b,1.0,1)],'b',off=-.16)
    # loin cloth and iron belt
    s.poly([(36,65),(62,63),(66,74),(60,86),(55,77),(51,89),(46,78),(41,86),(37,76),(33,74)],'c',z=17,round=3,folds=f)
    s.limb([(35,64,1.8,21),(49,67,2.0,24),(63,62.5,1.8,21)],'i')
    # split belly: ribs turned into teeth
    s.poly([(38,49),(45,45),(54,46),(61,50),(62,57),(56,62),(48,61),(41,57)],'k',z=19,round=2)
    s.poly([(42,52),(49,50),(57,53),(57,58),(51,58),(45,56)],'g',z=20,round=3,off=-.3)
    for a,b,c,d in ((40,47,43,56),(47,44,49,54),(54,45,55,55),(60,49,60,57)): s.limb([(a,b,1.8,26),(c,d,.5,26)],'b')
    # head: skull sunk between the shoulders, jaw torn and hanging
    s.limb([(64,24,6.4,12),(69,28,4.6,12)],'p',off=-.05); s.poly([(64,31),(73,31),(73,41),(69,44),(65,40)],'k',z=13,round=2)
    s.limb([(63,33,1.8,17),(66,42,2.0,17),(71,43,1.7,17),(74,36,1.2,17)],'p',off=-.14)
    for a in (66,69,72): s.limb([(a,31,.8,19),(a,34.5,.4,19)],'b')
    for a in (67,70): s.limb([(a,41,.7,20),(a,38,.4,20)],'b')
    # nails hammered in the shoulders
    s.limb([(50,24,.9,24),(47,17,.6,24)],'i',off=.1); s.limb([(56,21,.9,24),(55,14,.6,24)],'i',off=.1)
    # near arm, huge, stone scabs
    s.limb([(33,35,10.5,14),(22,49,8.3,15),(20,64,7.2,16)],'f'); s.limb([(20,71,7,17),(23,76,5.6,17)],'f')
    s.poly([(30,40),(37,36),(41,42),(36,48),(30,47)],'st',z=25,round=2,off=-.04); s.poly([(17,42),(25,41),(27,49),(20,52)],'st',z=24,round=2,off=-.05)
    pass
    for a,b in ((14,84),(20,86),(27,84)): s.limb([(a+1,76,2.5,22),(a,b,1.2,22)],'b',off=-.06)
    s.limb([(13,62,1.8,22),(20,65,2.2,26),(27,63,1.8,22)],'i')
    return s
def big_r():
    s=big()
    im=s.render(tex=.16,texscale=5,seed=9)
    def p(x,y,c): im[y,x]=(*hx(c),255)
    for x,y in ((53,22),(54,22),(53,23),(54,23),(58,24),(59,24),(58,25),(51,19)): p(x,y,EYE)
    p(54,22,EYEH);p(59,24,EYEH)
    for x,y in ((13,17),(14,18),(28,17),(27,18)): p(x,y,'#c2431a')
    for x,y in ((31,3),(30,4),(30,5),(31,6),(31,7),(30,8),(29,9),(29,10),(28,11)): p(x,y,'#07070c')
    return im

def arrow():
    s=Sculpt(22,5)
    a=np.zeros((5,22,4),np.uint8)
    def p(x,y,c): a[y,x]=(*hx(c),255)
    for x in range(3,19): p(x,2,'#c0ae90' if x%5 else '#8b7c70')
    for x,y in ((0,1),(1,1),(2,1),(0,3),(1,3),(2,3),(1,2),(2,2)): p(x,y,'#ece0bd' if y==1 else '#93625a')
    for x,y in ((18,1),(18,2),(18,3),(19,2),(20,2),(19,1),(19,3),(21,2)): p(x,y,'#eef4f0' if y<3 else '#8796a0')
    return a
if __name__=='__main__':
    import os; os.makedirs('sprites',exist_ok=True)
    for n,a in {'archer':archer(),'small-1':small(0),'small-2':small(1),'small-3':small(2),'medium':medium(),'medium-poisoned':medium(True),'big':big_r(),'arrow':arrow()}.items():
        Image.fromarray(a,'RGBA').save('sprites/%s.png'%n)
