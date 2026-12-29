"""Real-browser test. Run: python3 -m http.server 8123, then python3 tools/test.py http://localhost:8123/ [screenshot folder]"""
import sys,time,tempfile,os
from playwright.sync_api import sync_playwright
URL=sys.argv[1]; S=(sys.argv[2] if len(sys.argv)>2 else tempfile.mkdtemp())+'/'
ok=True
def chk(n,c,info=''):
    global ok; ok&=bool(c); print('PASS' if c else 'FAIL',n,info)
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome')
    pg=b.new_page(viewport={'width':1920,'height':1080})
    errs=[]
    pg.on('console',lambda m: errs.append(m.text) if m.type in('error','warning') else None)
    pg.on('pageerror',lambda e: errs.append(str(e)))
    pg.on('requestfailed',lambda r: errs.append(r.url))
    pg.on('response',lambda r: errs.append(f'{r.status} {r.url}') if r.status>=400 else None)
    pg.goto(URL); time.sleep(.6)
    ev=pg.evaluate
    # quiet(): a round where nothing spawns and the wave cannot end, to test one thing alone
    ev("""window.quiet=(...ups)=>{newGame('play');ground.size=260;shapeGround(0);game.queue=[{type:'normal',at:1e9}];for(const u of ups)Array.isArray(u)?game.has[u[0]]=u[1]:game.has[u]=1}
      // cards(): the choice screen with these cards. go(): n steps of simulated time. pair(): both upgrades of a combo. big(): sets the ground
      window.cards=(...c)=>{game.offer=c.map(([id,to])=>({id,from:game.has[id]||0,to,rarity:to-(game.has[id]||0)}));game.cursor=0;game.state='choose';game.chooseTime=1}
      window.pixels=(image,w=image.width,h=image.height)=>{const c=window.pixelCanvas||(window.pixelCanvas=document.createElement('canvas'));c.width=w;c.height=h;const g=c.getContext('2d',{willReadFrequently:true});g.drawImage(image,0,0);return g.getImageData(0,0,w,h).data};window.still=(t,x,y,hp=99)=>{const e=addEnemy(t,x,y);e.speed=0;e.push=0;e.hp=e.hpMax=hp;return e};window.go=n=>{for(let i=0;i<n;i++)update(1/90)};window.pair=(id,l=1)=>COMBOS[id].of.map(u=>[u,l]);window.big=g=>{ground.goal=ground.size=g;shapeGround(0)};0""")
    # until(): real time, waits for something to become true
    def until(js,sec=5):
        t=time.time()
        while time.time()-t<sec:
            if ev(js): return True
            time.sleep(.03)
        return False
    chk('waits for first move',ev("game.state")=='ready' and ev("game.enemies.length")==0)
    pg.screenshot(path=S+'1_start.png')
    pg.keyboard.press('w',delay=90); chk('first move starts wave 1',until("game.state=='play'&&game.wave==0")); ev('quiet()')
    # every key moves the right way, all 8 keys
    for k,(ax,sg) in {'w':('y',-1),'s':('y',1),'a':('x',-1),'d':('x',1),'ArrowUp':('y',-1),'ArrowDown':('y',1),'ArrowLeft':('x',-1),'ArrowRight':('x',1)}.items():
        ev("game.player.x=CX;game.player.y=CY;game.player.vx=game.player.vy=0;game.enemies=[];game.player.safe=99")
        a=ev("game.player."+ax); pg.keyboard.down(k); time.sleep(.2); pg.keyboard.up(k)
        d=(ev("game.player."+ax)-a)*sg; chk('key '+k,d>15,round(d))
    # Arabic layout: letter differs, physical key same
    ev("game.player.x=CX;game.player.vx=0"); a=ev("game.player.x")
    ev("dispatchEvent(new KeyboardEvent('keydown',{code:'KeyD',key:'ي'}))"); time.sleep(.2); ev("dispatchEvent(new KeyboardEvent('keyup',{code:'KeyD',key:'ي'}))")
    chk('Arabic layout',ev("game.player.x")>a+15)
    # stays on ground: ram the edge in all directions, sample every frame
    ev("""window.worst=-1e9;window.mon=1;(function m(){const p=game.player,ox=p.x-CX,oy=p.y-CY;worst=Math.max(worst,Math.hypot(ox,oy)+CFG.player.radius-rimAt(Math.atan2(oy,ox)));if(mon)requestAnimationFrame(m)})()""")
    for ks in (['w'],['w','d'],['d'],['s','d'],['s'],['a','s'],['a'],['a','w']):
        ev("game.enemies=[];game.player.safe=99")
        for k in ks: pg.keyboard.down(k)
        time.sleep(.7)
        for k in ks: pg.keyboard.up(k)
    chk('never leaves ground',ev("worst")<1.0,round(ev("worst"),3))
    # real kill grows
    ev("quiet();addEnemy('normal',CX+280,CY)")
    g0=ev("ground.goal"); time.sleep(1.0); pg.screenshot(path=S+'2_kill.png'); time.sleep(1.2)
    chk('kill grows ground',ev("ground.goal")==g0+4 and ev("ground.size")>g0+2,ev("ground.size"))
    # real hit shrinks, one touch = one hit
    ev("game.player.reload=1e9;addEnemy('normal',game.player.x+90,CY)")
    g1=ev("ground.goal"); time.sleep(.75); pg.screenshot(path=S+'3_hit.png'); 
    chk('hit shrinks ground',ev("ground.goal")==g1-60,ev("ground.goal"))
    # surrounded: a hit throws the crowd back and leaves time to get out
    ev("quiet();game.player.reload=1e9;for(let i=0;i<14;i++){const a=i/14*TAU;addEnemy('normal',CX+Math.cos(a)*(i?120:30),CY+Math.sin(a)*(i?120:30))}")
    until("ground.goal<260"); time.sleep(.5)
    chk('a hit clears space around you',ev("Math.min(...game.enemies.map(e=>Math.hypot(e.x-game.player.x,e.y-game.player.y)))>180"),ev("Math.min(...game.enemies.map(e=>Math.hypot(e.x-game.player.x,e.y-game.player.y)))"))
    time.sleep(.6); chk('no second hit for over a second',ev("ground.goal")>195,ev("ground.goal"))
    # cap
    ev("game.enemies=[];for(let i=0;i<120;i++)feedGround(i)"); time.sleep(1.2)
    chk('growth capped',ev("ground.goal")==360 and ev("Math.max(...ground.rim)")<540,ev("Math.max(...ground.rim)"))
    pg.screenshot(path=S+'4_max.png')
    # lose for real, standing still, real time
    ev("newGame('play');ground.goal=60;addEnemy('normal',CX+250,CY)"); ev("game.player.reload=1e9")
    t=time.time()
    while ev("game.state")!='over' and time.time()-t<30: time.sleep(.05)
    chk('losing -> over',ev("game.state")=='over'); time.sleep(1); pg.screenshot(path=S+'5_over.png')
    chk('ground gone',ev("ground.size")<1)
    pg.keyboard.press('w'); chk('other keys do not restart',ev("game.state")=='over')
    pg.keyboard.press('Space'); chk('space restarts at once',ev("game.state")=='play' and ev("game.wave")==0 and ev("ground.goal")==260 and ev("game.enemies.length")==0); time.sleep(.7)
    chk('ground back',ev("ground.size")>250)
    # ---- three enemies ----
    sz=ev("Object.values(CFG.enemy).map(e=>[e.radius,e.speed,e.hp])"); chk('3 enemies, clearly different sizes',sz[1][0]*1.5<sz[0][0] and sz[0][0]*2<sz[2][0],sz)
    ev("quiet();game.player.safe=99;game.player.reload=1e9;addEnemy('normal',CX-190,CY-60);addEnemy('fast',CX+60,CY-190);addEnemy('heavy',CX+200,CY+90)")
    time.sleep(.12); pg.screenshot(path=S+'8_enemies.png')
    ev("quiet();game.player.reload=1e9;addEnemy('heavy',CX+80,CY)"); chk('heavy takes more ground',until("ground.goal<260") and ev("260-ground.goal")==110,ev("ground.goal"))
    # ---- crowds: a limit on how many live at once, and they keep apart ----
    n=ev("""[0,4,9,12].map(w=>{quiet();startWave(w);const all=game.queue.length;game.player.safe=1e9;game.player.reload=1e9;let most=0,sum=0;for(let i=0;i<90*45;i++){update(1/90);game.player.still=0;most=Math.max(most,game.enemies.length)}return [most,waveSpec(w).live,all,game.enemies.length+game.queue.length]})""")
    chk('never more alive than the limit, the rest wait and none is lost',all(x[0]==min(x[1],x[2]) and x[2]==x[3] for x in n) and n[2][1]==40,n)
    n=ev("""(()=>{quiet();game.player.safe=1e9;game.player.reload=1e9;for(let i=0;i<40;i++)addEnemy(['normal','fast','normal','heavy','normal'][i%5],CX+300+i%7*8,CY-30+Math.floor(i/7)*8);
      for(let i=0;i<360;i++){update(1/90);game.player.still=0}const g=game.enemies;let deep=0,pairs=0;g.forEach((a,i)=>g.slice(i+1).forEach(b=>{const r=a.radius+b.radius,d=Math.hypot(a.x-b.x,a.y-b.y);if(d<r*1.5)pairs++;if(d<r*.8)deep++}));return [g.length,pairs,deep]})()""")
    chk('40 enemies dropped on one spot spread out: almost none lies on another',n[0]==40 and n[2]<=3,n)
    # ---- every hit shows ----
    n=ev("""(()=>{quiet();game.player.safe=99;const e=addEnemy('heavy',CX+200,CY),x=e.x;e.speed=0;let flash=0,chips=0,aimed=0;for(let i=0;i<30;i++){update(1/90);flash=Math.max(flash,e.flash);aimed=Math.max(aimed,e.aimed);chips=Math.max(chips,game.bits.filter(b=>b.color===COLOR.bone).length)}
      const near=e.hp<e.hpMax&&e.x>x+2;hurt(e,99);return [flash>.05,aimed>0,chips>=3,near,game.pops.length]})()""")
    chk('a hit: flash, pale edge on the target, chips, a push, less health. A kill: the body bursts',n==[True,True,True,True,1],n)
    chk('a hurt enemy looks different from a healthy one, all three kinds',ev("['normal','fast','heavy'].every(t=>{const px=c=>{return pixels(enemyPicture(t,'',c,0)).join()};return px(CORES[t])!==px(1)})"))
    # ---- upgrades: each one against the same scene without it ----
    chk('12 upgrades, a name and one line of at most 6 words',ev("Object.values(UPGRADES).length==12&&Object.values(UPGRADES).every(u=>u.name&&u.line.split(' ').length<=6)"))
    def effect(name,up,scene,js,good,shot=.35):
        out=[]
        for u in ('',f"'{up}'"):
            ev(f"quiet({u});game.player.safe=99;{scene}"); time.sleep(shot)
            if u: pg.screenshot(path=S+f'up_{up}.png')
            out.append(ev(js))
        chk('upgrade '+name,good(*out),out)
    # simulated time, so both sides get exactly the same number of steps
    go="for(let i=0;i<%d;i++)update(1/90);"; hurtN="game.enemies.filter(e=>e.hp<e.hpMax).length"
    effect('twin','twin',"addEnemy('heavy',CX+200,CY);addEnemy('heavy',CX-210,CY);"+go%60,hurtN,lambda a,b:a==1 and b==2,.05)
    effect('pierce','pierce',"addEnemy('heavy',CX+130,CY);addEnemy('heavy',CX+260,CY);"+go%30,hurtN,lambda a,b:a==1 and b==2,.03)
    effect('trail','trail',"game.player.reload=1e9;addEnemy('heavy',CX-150,CY);held.add('KeyD');"+go%50+"held.clear();"+go%50,"game.enemies[0].hp",lambda a,b:a==8 and b<8,.03)
    effect('ring','ring',"game.player.reload=1e9;addEnemy('heavy',CX+340,CY);"+go%100,"game.enemies[0].hp",lambda a,b:a==8 and abs(b-8*(1-ev("CFG.ring.share[0]")))<1e-9,.05)
    effect('walker','walker',"game.player.x=CX+230;still('heavy',CX+420,CY);"+go%300,"99-game.enemies[0].hp",lambda a,b:b>=a*1.4,.03)
    effect('burst','burst',"game.player.reload=1e9;const e=addEnemy('normal',CX+200,CY);still('normal',CX+260,CY+40,.5);still('normal',CX+150,CY-60,.5);hurt(e,9);"+go%3,"game.enemies.length",lambda a,b:a==2 and b==0,.05)
    # OVERFLOW: enemies just outside the edge, one kill elsewhere
    full="ground.goal=ground.size=360;shapeGround(0);game.player.reload=1e9;"
    effect('overflow','overflow',full+"for(let i=0;i<4;i++)still('heavy',CX+Math.cos(i*TAU/4)*(rimAt(i*TAU/4)+90),CY+Math.sin(i*TAU/4)*(rimAt(i*TAU/4)+90));hurt(addEnemy('normal',CX+250,CY+100),9);"+go%16,"game.enemies.filter(e=>e.hp<99).length",lambda a,b:a==0 and b==4,.05)
    chk('overflow needs a full ground',ev("(()=>{quiet('overflow');game.player.reload=1e9;hurt(addEnemy('normal',CX+200,CY),9);return game.pulses.length})()")==0)
    n=ev("(()=>{quiet('overflow');"+full+"let last=-1e6,least=1e6,rings=0;for(let t=0;t<900;t++){const n=game.pulses.length,r=overflowReady();if(t%5==0)hurt(addEnemy('fast',CX+200,CY),9);ground.goal=360;if(game.pulses.length>n){if(!r)return 'not ready';least=Math.min(least,t-last);last=t;rings++}update(1/90)}return [least/90,rings]})()")
    chk('overflow: at most once a second, always when the edge says ready',n[0]>=.99 and 8<=n[1]<=11,n)
    # the teeth: count orange pixels just outside the edge in the three states
    n=ev("[[200,0],[360,.9],[360,0]].map(([g,wait])=>{quiet('overflow');big(g);game.pulseIn=wait;draw();const d=pixels(canvas);let c=0;for(let i=0;i<360;i++){const a=i/360*TAU,r=rimAt(a)+18,p=4*(Math.round(view.y+(CY+Math.sin(a)*r)*view.scale)*canvas.width+Math.round(view.x+(CX+Math.cos(a)*r)*view.scale));if(d[p]>230&&d[p+1]>140&&d[p+2]<90)c++}return c})")
    chk('overflow: the edge shows teeth only when it is ready',n[0]==0 and n[1]==0 and n[2]>60,n)
    # LAST STAND: rises smoothly, real shots match
    rate="gunStats(game.has,{size:%s}).rate*CFG.gun.delay"
    ev("quiet('last')"); v=[ev(rate%g) for g in (360,300,220,130,45,0)]
    chk('last stand: normal on a full ground, rises evenly, never past its top',v[0]==1 and v[0]<v[1]<v[2]<v[3]<v[4]==v[5] and abs(v[5]-ev("CFG.lastStand.rate[0]"))<1e-9,v)
    effect('last','last',"ground.goal=ground.size=110;shapeGround(0);still('heavy',CX+230,CY);"+go%400,"99-game.enemies[0].hp",lambda a,b:b>=a*1.5,.03)
    # QUAKE: a real hit hurts all it reaches, nobody further out
    effect('quake','quake',"game.player.safe=0;game.player.reload=1e9;addEnemy('heavy',CX+40,CY);addEnemy('heavy',CX-200,CY);addEnemy('heavy',CX,CY-440);update(1/90);game.freeze=0;"+go%14,"game.enemies.map(e=>e.hp<8).join()",lambda a,b:a=='false,false,false' and b=='true,true,false',.03)
    chk('quake kills are gone at once and feed the ground',ev("(()=>{quiet('quake');game.player.reload=1e9;addEnemy('normal',CX+20,CY);addEnemy('normal',CX+90,CY);update(1/90);return [game.enemies.length,game.seeds.length]})()")==[0,2])
    # DEEP ROOTS
    effect('roots','roots',"still('heavy',CX+240,CY);"+go%180,"99-game.enemies[0].hp",lambda a,b:b>=a*2,.03)
    st=ev("""(()=>{quiet('roots');game.player.safe=99;game.player.reload=1e9;const e=addEnemy('heavy',CX+400,CY);e.speed=0;const go=s=>{for(let i=0;i<s*90;i++)update(1/90);return gunNow().damage>1};
      const o=[go(.2),go(.3),go(5)];o.push(go(.8),go(1));held.add('KeyA');o.push(go(.3));held.clear();o.push(go(.25),go(.4));return o})()""")
    chk('roots: after a moment, ends when the edge crumbles, back after moving',st==[False,True,True,False,False,False,False,True],st)
    chk('all 12 at once: numbers multiply',ev("(()=>{quiet(...Object.keys(UPGRADES));const g=gunStats(game.has,{edge:true,size:45,standing:true});return Math.abs(g.damage-CFG.pierce.damage[0]*CFG.roots.damage[0])<1e-9&&Math.abs(g.rate*CFG.gun.delay-CFG.edgeWalk.rate[0]*CFG.lastStand.rate[0])<1e-9&&g.targets==2})()"))
    chk('walker does nothing in the middle',ev("quiet('walker'),addEnemy('normal',CX+250,CY),update(1/90),game.player.quick")==False)
    # ---- drying: nothing for 2 s, cracks until 6 s, then a loss that starts gently and grows ----
    ev("quiet();game.player.safe=99;game.player.reload=1e9;addEnemy('heavy',CX+500,CY).speed=0"); live="game.cracks.find(c=>c.live)"; clay="game.bits.some(b=>b.color==COLOR.clay)"
    until("game.player.still>1.7"); chk('no cracks in the first 2 s',ev("game.player.still<2&&game.cracks.length==0"))
    until("game.player.still>3"); pg.screenshot(path=S+'9_dry1.png'); k1=ev(live+".k")
    chk('cracks start at the feet and are partly out',.15<k1<.5 and ev(live+".x==game.player.x"),k1)
    until("game.player.still>5.5"); pg.screenshot(path=S+'9_dry2.png'); st,k2,g,c=ev("[game.player.still,"+live+".k,ground.goal,"+clay+"]")
    chk('cracks spread, still no loss and no crumbling',st<6 and k2>k1 and g==260 and not c,(st,k2,g,c))
    until("game.player.still>8"); pg.screenshot(path=S+'9_dry3.png')
    st,g,k,c,lo,hi,ra=ev("[game.player.still,ground.goal,"+live+".k,"+clay+",CFG.dry.lossFrom,CFG.dry.loss,CFG.dry.ramp]"); t=st-6; want=260-(lo*t+(hi-lo)*t*t/2/ra)
    chk('the loss starts gently and grows, cracks at the edge',k>=1 and abs(g-want)<1 and c and 10<260-g<20,(st,g,want))
    pg.keyboard.down('d'); until("game.player.still<.5"); g1=ev("ground.goal"); time.sleep(.2); k3=ev("Math.max(...game.cracks.map(c=>c.k))"); pg.screenshot(path=S+'9_dry4.png'); time.sleep(.1); pg.keyboard.up('d')
    chk('moving away stops the loss, cracks heal smoothly',0<k3<1 and ev("ground.goal")==g1,(k3,g1)); time.sleep(.7)
    chk('old cracks are gone',ev("game.cracks.length==0"))
    ev("game.player.still=0;for(let i=0;i<7*120;i++)update(1/120)"); chk('the next loss starts gently again',4<=g1-ev("ground.goal")<6,g1-ev("ground.goal"))
    ev("quiet();shapeGround(0)"); a=ev("JSON.stringify(crackLines(CX,CY))"); chk('a new random pattern each time',a!=ev("JSON.stringify(crackLines(CX,CY))"))
    few=ev("(()=>{let low=1e9;for(const g of [1,30,46,60,90,150,260,360])for(let i=0;i<30;i++){ground.goal=ground.size=g;shapeGround(0);const a=Math.random()*TAU,r=Math.max(0,rimAt(a)-17)*Math.random();const l=crackLines(CX+Math.cos(a)*r,CY+Math.sin(a)*r);low=Math.min(low,l.length);if(l.some(c=>c.points.some(p=>!isFinite(p.x+p.y+p.k))))low=-1}return low})()")
    chk('a pattern works on any ground size and spot',few>0,few)
    ms=ev("(()=>{ground.goal=ground.size=460;shapeGround(0);const t=[];for(let i=0;i<41;i++){const a=performance.now();crackLines(CX+i*7,CY);t.push(performance.now()-a)}return t.sort((a,b)=>a-b)[20]})()"); chk('making a pattern fits well inside one frame',ms<12,round(ms,1))
    ev("quiet();game.player.safe=99;game.player.reload=1e9;addEnemy('heavy',CX+500,CY).speed=0")
    for k in 'adadadadad': pg.keyboard.down(k); time.sleep(.42); pg.keyboard.up(k)
    chk('moving keeps it',ev("ground.goal")==260,ev("ground.goal"))
    # ---- pause ----
    snap="JSON.stringify([game.time,game.clock,game.waveTime,game.player,game.enemies,ground.goal,ground.size])"
    for key in ('p','Escape'):
        ev("quiet('walker','pierce');game.player.safe=99;game.player.reload=1e9;addEnemy('heavy',CX+500,CY)")
        pg.keyboard.down('d'); time.sleep(.1); pg.keyboard.press(key); a=ev(snap); time.sleep(.5)
        chk(key+' pauses, everything stops',ev("game.state")=='pause' and ev(snap)==a)
        if key=='p': pg.screenshot(path=S+'12_pause.png')
        pg.keyboard.press('Space'); pg.keyboard.press('1'); chk('other keys do not resume',ev("game.state")=='pause')
        pg.keyboard.press(key); pg.keyboard.down('d'); time.sleep(.3)   # this second down is a repeat: d was never let go
        chk(key+' resumes, a held key moves nobody',ev("game.state")=='play' and ev("game.time")>0 and ev("held.size")==0)
        pg.keyboard.up('d'); x=ev("game.player.x"); pg.keyboard.down('d'); time.sleep(.2); pg.keyboard.up('d'); chk('a new press moves again',ev("game.player.x")>x+15)
    ev("dispatchEvent(new Event('blur'))"); a=ev("game.state"); ev("dispatchEvent(new Event('focus'))"); time.sleep(.3)
    chk('losing focus pauses, coming back does not resume',a=='pause' and ev("game.state")=='pause'); pg.keyboard.press('p')
    for st in ('ready','choose','over','won'):
        ev(f"newGame('ready');game.state='{st}';cards(['twin',1],['ring',2],['burst',3]);game.state='{st}'"); pg.keyboard.press('p'); chk('P does nothing in '+st,ev("game.state")==st)
    # ---- wave bar: enemies left, not time ----
    ev("newGame('play');game.player.safe=1e9;game.player.reload=1e9;game.queue.forEach(q=>q.at+=1e9)")
    a=ev("waveLeft()"); time.sleep(.4); b1=ev("waveLeft()"); ev("addEnemy(game.queue.shift().type,CX+700,CY)"); c=ev("waveLeft()"); ev("hurt(game.enemies[0],99)"); time.sleep(.5); d=ev("waveLeft()")
    chk('bar: full, time and spawning do not move it, a kill does',a==b1==c==1 and abs(d-23/24)<1e-9 and abs(ev("game.bar")-d)<.01,(a,b1,c,d))

    # ---- numbers come from the game: change the setting, the screens follow ----
    ev("window.said=[];if(!window.fill0){window.fill0=ctx.fillText.bind(ctx);ctx.fillText=(t,x,y)=>{const m=ctx.measureText(t),w=m.width,l=ctx.textAlign=='left'?x:ctx.textAlign=='right'?x-w:x-w/2;said.push({t,l,r:l+w,a:y-m.actualBoundingBoxAscent,b:y+m.actualBoundingBoxDescent});fill0(t,x,y)}};0")
    # every text drawn in one frame, and the pairs that overlap or leave the screen
    clash="(()=>{said.length=0;draw();const o=[];said.forEach((p,i)=>{if(p.l<0||p.r>W||p.a<0||p.b>H)o.push(p.t);said.slice(i+1).forEach(q=>{if(p.l<q.r&&q.l<p.r&&p.a<q.b&&q.a<p.b)o.push(p.t+' x '+q.t)})});return o})()"
    listed="Object.keys(game.has).every(id=>said.some(s=>s.t==UPGRADES[id].line))&&activeCombos().every(id=>said.some(s=>s.t==COMBOS[id].name)&&said.some(s=>s.t==COMBOS[id].line))"
    say="(said.length=0,draw(),said.map(s=>s.t))"

    ev("quiet('twin','pierce','walker','ring');pauseGame()"); t=ev(say)
    chk('pause shows upgrades and the 4 stats',all(x in t for x in('PAUSED','YOU HAVE','COMBOS','ONE CARD AWAY','DAMAGE','13','FIRE RATE','2.4','3.8 near the edge','RANGE','300','GROUND','360','SPLINTER','TWIN SHOT','PIERCE','EDGE WALKER','RING OF FIRE')) and ev(listed),t)
    chk('pause: no overlapping text',not ev(clash),ev(clash))
    ev("game.stats.damage=3;game.stats.rate=2;game.stats.range=480;game.stats.ground=430"); t=ev(say); chk('pause numbers follow the stats',all(x in t for x in('39','4.8','480','430','7.6 near the edge')),t)
    ev("resumeGame()"); t=ev(say); chk('play: no numbers, no upgrade names',set(t)=={'WAVE 1 OF 10','P  PAUSE'},t)
    chk('a mark for every upgrade and every stat',ev("[...Object.keys(UPGRADES),...Object.keys(STATS)].every(id=>MARKS[id])"))
    # the two halves of a combo: together they fill one shape, they never cover each other, and no other half fits as well
    n=ev("""(()=>{const c=document.createElement('canvas');c.width=c.height=200;const g=c.getContext('2d',{willReadFrequently:true});
      const px=(id,side)=>{g.setTransform(1,0,0,1,0,0);g.clearRect(0,0,200,200);g.setTransform(70,0,0,70,100,100);g.beginPath();MARKS[id](g);g.fill('evenodd');const d=g.getImageData(0,0,200,200).data,o=[];for(let i=3;i<d.length;i+=4)o.push(d[i]>128);return o};
      const L=Object.values(COMBOS).map(c=>px(c.of[0])),R=Object.values(COMBOS).map(c=>px(c.of[1])),over=(a,b)=>a.reduce((n,x,i)=>n+(x&&b[i]),0);
      // the gap along the cut: how evenly far the right half starts after the left one ends, row by row
      const gap=(a,b)=>{const w=[];for(let y=45;y<155;y++){let l=-1,r=-1;for(let x=60;x<140;x++){if(a[y*200+x]&&x<=125)l=Math.max(l,x);}for(let x=l+1;x<175;x++)if(b[y*200+x]){r=x;break}if(l>0&&r>0&&r-l<=20)w.push(r-l)}const m=w.reduce((p,q)=>p+q,0)/(w.length||1);return Math.round(w.reduce((p,q)=>p+Math.abs(q-m),0)/(w.length||1)*10)/10+(110-w.length)/15};
      return [L.map((l,i)=>over(l,R[i])),L.map((l,i)=>R.map(r=>gap(l,r)+over(l,r)/40))]})()""")
    chk('marks: the two halves of a pair never cover each other',max(n[0])<=40,n[0])
    chk('marks: every left half fits its own right half better than any other',all(row[i]<=min(row) for i,row in enumerate(n[1])),n[1])
    # pause: every set of up to 5 upgrades, at mixed levels: nothing overlaps, everything is listed, nothing promised that cannot come
    n=ev("""(()=>{const all=Object.keys(UPGRADES),bad=[];let i=0;for(let m=0;m<4096;m++){const own=all.filter((u,k)=>m>>k&1);if(own.length>CFG.places)continue;i++;quiet(...own.map((u,k)=>[u,(k+i)%3+1]));game.stats.damage=9.5;game.stats.rate=5.2;ground.goal=120;pauseGame();
      const c=CLASH,near=said.filter(x=>x.t.startsWith('needs ')).length,want=own.length<CFG.places?Object.values(COMBOS).filter(c=>c.of.filter(u=>game.has[u]).length===1).length:0;
      if(c.length||!(LISTED)||near!==want||said.some(x=>x.r>1276&&x.l<1276&&x.a>430)||said.some(x=>x.b>1046))bad.push([own,c,near,want])}return [i,bad.length,bad.slice(0,2)]})()""".replace('CLASH',clash).replace('LISTED',listed))
    chk('pause: all 1586 sets of upgrades: no overlap, his and not his are right',n[:2]==[1586,0],n)
    ev("quiet(['roots',3],['quake',3],['last',2],['harvest',2],['pierce',1]);ground.goal=120;pauseGame()"); t=ev(say); pg.wait_for_timeout(60); pg.screenshot(path=S+'12_pause5.png')
    chk('pause with 5 places full: nothing he can no longer get','ONE CARD AWAY' not in t and 'TREMOR' in t and 'SECOND LIFE' in t,t)
    ev("quiet(['roots',2],'quake','trail');pauseGame()"); t=ev(say); pg.wait_for_timeout(60); pg.screenshot(path=S+'12_pause3.png')
    chk('pause with places left: what is one card away','ONE CARD AWAY' in t and 'needs BURST' in t and 'WILDFIRE' in t,t)
    chk('fewer words than before: at most 40 texts on a full pause screen',ev("(()=>{quiet('roots','quake','last','harvest','pierce');pauseGame();return SAY.length})()".replace('SAY',say))<=40)
    # every card in every state: the partner missing, owned, no longer possible. Places free, one left and full. All three positions of the mark
    bad=ev("""(()=>{const bad=[];let n=0;for(const id in UPGRADES)for(const mate of [0,1,3])for(const more of [0,2,3,4])for(const [from,to] of [[0,1],[0,2],[0,3],[1,2],[1,3],[2,3]]){
        const own=[...(mate?[[PARTNER[id],mate]]:[]),...(from?[[id,from]]:[])];for(const u in UPGRADES)if(u!==id&&u!==PARTNER[id]&&own.length<more)own.push([u,1]);if(!from&&own.length>=CFG.places)continue;
        quiet(...own);game.stats.damage=9.5;game.stats.rate=6;cards([id,to],[id,to],[id,to]);n++;const room=CFG.places-own.length-(from?0:1);
        const want=mate?(from?'owned':'joins'):room>0?'missing':'';if(partnerNews(game.offer[0])!==want)bad.push([id,own,partnerNews(game.offer[0]),want]);
        for(game.cursor=0;game.cursor<3;game.cursor++){const c=CLASH,inside=said.filter(s=>s.a>200&&s.b<900),wide=inside.filter(s=>s.r-s.l>CARD.w-16).map(s=>s.t),low=said.filter(s=>s.a>CARD.top&&s.a<CARD.top+CARD.h&&s.b>CARD.top+CARD.h).map(s=>s.t),t=said.map(s=>s.t);
          const words=t.includes(COMBOS[COMBO_OF[id]].name)===(want==='joins')&&t.includes(UPGRADES[id].line)===!from&&!t.some(x=>x.includes('>'));
          if(c.length||wide.length||low.length||!words)bad.push([id,from,to,own,c,wide,low,words])}}return [n,bad.length,bad.slice(0,2)]})()""".replace('CLASH',clash)); chk('every card in every state: no overlap, inside the card, a line only when new, the combo name only when it joins',bad[0]>700 and bad[1]==0,bad)
    bad=ev("""(()=>{const bad=[];for(const id in STATS)for(const r of [1,2,3])for(const times of [0,1,2,30]){quiet();for(let i=0;i<times;i++)if(!(game.stats[id]>=CFG.limit[id]))game.stats[id]=rollStat(id,1).to;if(game.stats[id]>=CFG.limit[id])continue;game.offer=[0,1,2].map(()=>rollStat(id,r));game.cursor=1;game.state='choose';game.chooseTime=1;
        const c=CLASH;if(c.length||said.filter(s=>s.t===STATS[id]).length!==3||game.offer[0].to<=game.offer[0].from)bad.push([id,r,times,c])}return bad})()""".replace('CLASH',clash)); chk('stat cards: no overlap, always more than before',not bad,bad)
    ev("quiet()"); chk('every level changes what the card shows',ev("Object.keys(UPGRADES).every(id=>new Set([0,1,2,3].map(l=>String(CHANGES[id](l)[1]))).size==4)"))
    ev("quiet('quake','trail');game.offer=[{id:'roots',from:0,to:1,rarity:1},{id:'trail',from:1,to:3,rarity:2},rollStat('ground',3)];game.cursor=1;game.state='choose';game.chooseTime=1"); t=ev(say); pg.wait_for_timeout(80); pg.screenshot(path=S+'14_cards.png')
    chk('cards: rarity, combo, stat',all(x in t for x in('COMMON','RARE','CROWN','TREMOR','DEEP ROOTS','FIRE TRAIL','GROUND','360','460','Full again now')) and not ev(clash),t)
    # the shown rate is the real one: count shots in simulated time
    ev("quiet('walker');game.player.safe=1e9;still('heavy',CX+240,CY,1e9);window.n=0;for(let i=0;i<900;i++){const r=game.player.reload;update(1/90);if(game.player.reload>r)n++}")
    chk('real shots per second match',abs(ev("n")/10-2.38)<.12,ev("n")/10)
    # ---- the choice ----
    ev("quiet();game.queue=[]"); chk('wave end stops for a choice',until("game.state=='choose'"))
    ev("held.clear()"); chk('3 different cards',ev("new Set(game.offer.map(c=>c.id)).size")==3)
    c=ev("[game.cursor,game.wave]"); pg.keyboard.press('1'); chk('ignores keys for the first moment',ev("game.state")=='choose')
    time.sleep(.6); t0=ev("game.time"); x0=ev("game.player.x"); pg.keyboard.press('d'); pg.screenshot(path=S+'10_choose.png'); time.sleep(.3)
    chk('game is stopped, arrows move the cursor',ev("game.time")==t0 and ev("game.player.x")==x0 and ev("game.cursor")==2)
    ev("game.offer=[rollCard('twin'),rollCard('ring'),rollStat('rate')]"); pg.keyboard.press('a'); pg.keyboard.press('Space')
    chk('SPACE picks the marked one, wave 2 starts',ev("game.has.ring>0&&Object.keys(game.has).length==1&&game.state=='play'&&game.wave==1"))
    for i,key in ((0,'1'),(1,'2'),(2,'3')):
        ev("quiet();game.queue=[]"); until("game.state=='choose'"); time.sleep(.45); want=ev(f"game.offer[{i}]"); pg.keyboard.press(key)
        chk('key '+key+' picks',ev("game.state")=='play' and ev(("game.stats" if want.get('stat') else "game.has")+f".{want['id']}")==want['to'],want)
    # everything at level 3: only stats are left, and there is always a choice
    fulls="...['roots','quake','last','trail','sand'].map(u=>[u,3])"
    ev(f"quiet({fulls});game.wave=8;game.queue=[]"); until("game.state=='choose'"); time.sleep(.45); chk('no upgrade left: 3 stats',ev("game.offer.length==3&&game.offer.every(c=>c.stat)&&new Set(game.offer.map(c=>c.id)).size==3"))
    ev(f"quiet({fulls});game.stats.range=540;game.stats.ground=460;game.wave=8;game.queue=[]"); until("game.state=='choose'"); time.sleep(.45); pg.screenshot(path=S+'10_choose2.png')
    pg.keyboard.press('3'); chk('RANGE and GROUND at their limit: the other two are offered, key 3 does nothing',ev("game.offer.length==2&&game.state=='choose'&&game.offer.map(c=>c.id).sort().join()=='damage,rate'") and not ev(clash))
    pg.keyboard.press('2'); chk('key 2 picks, next wave',ev("game.state=='play'&&game.wave==9"))
    # a whole game by keyboard: 9 choices, then the win screen, then a clean restart
    ev("quiet();game.queue=[]"); n=0
    while n<9 and until("game.state=='choose'"):
        chk(f'choice {n+1} offers 3 that still give something, upgrades and stats',ev("game.offer.length==3&&game.offer.every(c=>c.to>c.from)&&[1,2].includes(game.offer.filter(c=>c.stat).length)"),ev("game.offer")); time.sleep(.42)
        pg.keyboard.press('2'); n+=1; ev("game.queue=[]")
    chk('9 choices then win',n==9 and until("game.state=='won'") and ev("game.wave")==9)
    chk('KEEP GOING is marked first',ev("game.cursor==0&&ENDINGS[0].name=='KEEP GOING'")); pg.keyboard.press('2'); pg.keyboard.press('Space'); chk('win: ignores keys for the first moment',ev("game.state")=='won')
    time.sleep(1.2); pg.screenshot(path=S+'11_win.png'); chk('win: no overlapping text',not ev(clash),ev(clash))
    pg.keyboard.press('w'); chk('win: up does nothing',ev("game.state")=='won')
    pg.keyboard.press('d'); chk('win: arrows move the mark',ev("game.cursor")==1); pg.screenshot(path=S+'11_win2.png'); pg.keyboard.press('Space')
    clean="game.state=='play'&&game.wave==0&&Object.keys(game.has).length==0&&ground.goal==260&&game.enemies.length+game.shots.length+game.fires.length+game.blasts.length+game.seeds.length+game.pulses.length+game.moments.length+game.flares.length+game.pops.length==0&&game.queue.length==CFG.waves[0].normal&&game.player.x==CX&&game.tough.hp==1&&JSON.stringify(game.stats)=='{\"damage\":1,\"rate\":1,\"range\":300,\"ground\":360}'"
    chk('NEW RUN resets everything',ev(clean))
    for key in ('1','Space'):
        ev("quiet('twin','pierce','ring','burst');game.stats.damage=2;game.wave=9;game.queue=[]"); until("game.state=='won'"); time.sleep(1); pg.keyboard.press(key)
        chk(key+': KEEP GOING, normal ground, a card',ev("game.state=='choose'&&ground.goal==260&&game.offer.length==3")); time.sleep(1); pg.screenshot(path=S+'11_after.png')
        ev("game.offer[0]=rollStat('damage',1)"); pg.keyboard.press('1'); chk('then wave 11 with one more',ev("game.state=='play'&&game.wave==10&&game.stats.damage==2.5&&Math.abs(ground.size-260)<5") and 'WAVE 11' in ev(say),ev("ground.size"))
    ev("quiet('twin');game.wave=9;game.queue=[]"); until("game.state=='won'"); time.sleep(1); pg.keyboard.press('2'); chk('key 2 is NEW RUN',ev(clean))
    # ---- the 10 waves ----
    w=ev("CFG.waves.map((x,i)=>waveSpec(i))"); chk('10 waves, each one harder than the one before in every way',len(w)==10 and all(b['normal']>a['normal'] and b['fast']>=a['fast'] and b['heavy']>=a['heavy'] and b['hp']>a['hp'] and b['speed']>=a['speed'] and b['live']>a['live'] for a,b in zip(w,w[1:])))
    chk('wave 10: about 40 alive, health about x4, at most 15% faster',w[9]['live']==40 and 3.8<=w[9]['hp']<=4.4 and w[9]['speed']<=1.15,w[9])
    chk('after wave 10 every wave is a little harder, none is ever easier',ev("(()=>{for(let n=10;n<60;n++){const a=waveSpec(n-1),b=waveSpec(n);if(!(b.hp>a.hp&&b.hp<a.hp*1.35&&b.speed>=a.speed&&b.normal>=a.normal&&b.fast>=a.fast&&b.heavy>=a.heavy&&b.live>=a.live))return false}return true})()"),ev("[10,14].map(n=>JSON.stringify(waveSpec(n)))"))
    chk('tougher enemies: health and speed really used, core starts full',ev("(()=>{quiet();startWave(7);const w=waveSpec(7);for(let i=0;i<50;i++){const h=addEnemy('heavy',0,0);if(!(h.hp>=8*w.hp*.85&&h.hp<=8*w.hp*1.15&&h.hpMax==h.hp&&Math.abs(h.speed-95*w.speed)<1e-9))return false}return true})()"))
    chk('a kill feeds less in later waves',ev("[0,9].map(w=>{quiet();startWave(w);game.queue=[{type:'normal',at:1e9}];big(200);game.player.reload=1e9;game.player.safe=99;hurt(addEnemy('normal',CX+100,CY),99);go(90);return Math.round((ground.goal-200)*100)/100})")==[4,round(4*w[9]['feed'],2)])
    ev("quiet();game.wave=2"); a=ev(say); ev("game.wave=11"); chk('top text',"WAVE 3 OF 10" in a and "WAVE 12" in ev(say))
    ev("quiet();game.wave=11;ground.goal=50;game.player.reload=1e9;addEnemy('normal',CX+60,CY)"); until("game.state=='over'"); time.sleep(1); pg.screenshot(path=S+'5_over12.png')
    chk('game over shows the wave, no overlap','WAVE 12' in ev(say) and not ev(clash),ev(clash))
    ev("quiet('ring','roots','twin');game.stats.rate=3;game.wave=3;ground.goal=50;game.player.reload=1e9;addEnemy('normal',CX+60,CY)"); until("game.state=='over'"); pg.keyboard.press('Space')
    chk('SPACE after a loss resets everything',ev("game.state=='play'&&game.wave==0&&Object.keys(game.has).length==0&&ground.goal==260&&game.stats.rate==1"))
    # ---- levels: each one is stronger in play, not only on the card ----
    def levels(name,up,scene,js,rising=True):
        v=[]
        for l in (0,1,2,3):
            ev(f"(()=>{{quiet(...({l}?[['{up}',{l}]]:[]));game.player.safe=99;{scene}}})()"); v.append(ev(js))
        w=v if rising else v[::-1]; chk('levels: '+name,w[0]<w[1]<w[2]<w[3],[round(x,2) for x in v])
    row="for(let i=0;i<6;i++)still('heavy',CX+Math.cos(i+.3)*200,CY+Math.sin(i+.3)*200);"; hurtAll="game.enemies.reduce((a,e)=>a+99-e.hp,0)"
    levels('TWIN SHOT','twin',row+"go(12)",hurtAll); levels('PIERCE','pierce',row+"go(12)",hurtAll)
    levels('EDGE WALKER','walker',"game.player.x=CX+230;"+row+"go(400)",hurtAll); levels('LAST STAND','last',"big(100);"+row+"go(400)",hurtAll); levels('DEEP ROOTS','roots',row+"go(400)",hurtAll)
    levels('FIRE TRAIL','trail',"game.player.reload=1e9;still('heavy',CX+60,CY+60);held.add('KeyD');go(40);held.clear();go(200)",hurtAll)
    levels('RING OF FIRE','ring',"game.player.reload=1e9;addEnemy('heavy',CX+340,CY);go(140)","8-game.enemies[0].hp")
    levels('BURST','burst',"game.player.reload=1e9;still('heavy',CX+150,CY);hurt(addEnemy('normal',CX,CY),9);go(1)",hurtAll)
    levels('OVERFLOW','overflow',"big(360);game.player.reload=1e9;for(const d of [100,200])still('heavy',CX+rimAt(0)+d,CY);hurt(addEnemy('normal',CX-200,CY),9);go(60)",hurtAll)
    levels('QUAKE','quake',"game.player.safe=0;game.player.reload=1e9;for(const d of [250,350,380])still('heavy',CX,CY+d);addEnemy('normal',CX+20,CY).hp=99;go(1)",hurtAll)
    levels('QUICKSAND','sand',"game.player.reload=1e9;addEnemy('normal',CX+230,CY);go(60)","230-(game.enemies[0].x-CX)",False)
    levels('HARVEST','harvest',"game.player.reload=1e9;for(let i=0;i<4;i++)hurt(addEnemy('normal',CX+100,CY+i*20),9);go(90)","ground.goal")
    chk('no level 3 is more than about twice level 1',ev("(()=>{const c=CFG;return [c.pierce.damage,c.trail.damage,c.ring.share,c.edgeWalk.rate,c.burst.damage,c.overflow.damage,c.lastStand.rate,c.quake.damage,c.roots.damage,c.harvest.grow].every(v=>v[2]/v[0]<=2)})()"))
    chk('quicksand: normal speed off the ground',ev("(()=>{quiet(['sand',3]);game.player.reload=1e9;const e=addEnemy('normal',CX+700,CY),x=e.x;go(30);return Math.abs(x-e.x-55)<1})()"))
    # ---- stats ----
    def stat(id,scene,js): return ev(f"[0,1,3].map(r=>{{quiet();game.player.safe=99;if(r){{game.offer=[rollStat('{id}',r)];pickCard(0);game.wave=0;game.tough={{hp:1,speed:1,feed:1}};game.queue=[{{type:'normal',at:1e9}}];big(260)}}{scene};return {js}}})")
    v=stat('damage',"still('heavy',CX+200,CY);go(400)","99-game.enemies[0].hp"); chk('DAMAGE: a COMMON card hits half as hard again, a CROWN more',v[1]>=v[0]*1.45 and v[2]>=v[0]*2.3,v)
    v=stat('rate',"still('heavy',CX+200,CY);go(900)","99-game.enemies[0].hp"); chk('FIRE RATE: a COMMON card is 30% faster, a CROWN twice',v[1]>=v[0]*1.22 and v[2]>=v[0]*1.8,v)
    v=stat('range',"let d=0;for(let x=200;x<700;x+=5){game.enemies=[];game.shots=[];game.player.reload=0;still('normal',CX+x,CY);update(1/90);if(game.shots.length)d=x}","d"); chk('RANGE: starts to shoot further away, and the shot gets there',v[1]>=v[0]+45 and v[2]>=v[0]+130 and ev("(()=>{quiet();game.stats.range=540;const e=still('normal',CX+530,CY);go(60);return e.hp<99})()"),v)
    n=ev("(()=>{quiet();ground.goal=90;game.offer=[rollStat('ground',1)];pickCard(0);const a=[game.stats.ground,ground.goal];for(let i=0;i<300;i++)feedGround(i);return [...a,ground.goal]})()"); chk('GROUND: a bigger limit, and full at once',n==[400,400,400],n)
    chk('DAMAGE makes everything stronger, not only the gun',ev("(()=>{const run=d=>{quiet('burst');game.stats.damage=d;game.player.reload=1e9;still('heavy',CX+150,CY);hurt(addEnemy('normal',CX+60,CY),99);return 99-game.enemies[0].hp};return Math.abs(run(2)-2*run(1))<1e-9})()"))
    n=ev("(()=>{const o=[];for(const id of ['range','ground']){quiet();let k=0;while(!(game.stats[id]>=CFG.limit[id])&&k++<20)game.stats[id]=rollStat(id).to;o.push(game.stats[id],k);let seen=0;for(let i=0;i<400;i++){offerCards();if(game.offer.some(c=>c.id===id))seen++}o.push(seen)}return o})()"); chk('RANGE stops at 540 and GROUND at 460, and then they are not offered',n[0]==540 and n[3]==460 and n[2]==0 and n[5]==0,n)
    chk('a full ground at its limit still fits the screen',ev("(()=>{quiet();game.stats.ground=460;big(460);game.player.safe=99;let m=0;for(let i=0;i<4000;i++){if(i%9==0)feedGround(Math.random()*TAU);ground.goal=460;update(1/90);game.player.still=0;for(let k=0;k<N;k++)m=Math.max(m,Math.abs(Math.sin(k/N*TAU)*ground.rim[k]))}return m<=CY-7.9})()"))
    n=ev("(()=>{const o=[0,0,0,0];for(let i=0;i<4000;i++){quiet('twin');offerCards();o[game.offer.filter(c=>c.stat).length]++}return o.map(x=>x/40)})()"); chk('usually 2 upgrades and 1 stat, sometimes 1 and 2',n[0]==0 and n[3]==0 and 75<n[1]<85,n)
    # ---- rarity and luck ----
    n=ev("""(()=>{const many=(own,wave)=>{const c=[0,0,0,0];for(let i=0;i<8000;i++){quiet(...own);game.wave=wave;const k=rollCard('twin');if(k.to-k.from!==k.rarity||k.to>3)throw k;c[k.rarity]++}return c.map(x=>x/80)};
      return [many([],0),many([],8),many([['twin',1]],0),many([['twin',2]],8)]})()""")
    chk('rarity: about 75, 21, 4 at first',abs(n[0][1]-75)<2.5 and abs(n[0][2]-21)<2.5 and abs(n[0][3]-4)<1.2,n[0]); chk('rarity: a little better later',n[1][2]>n[0][2]+3 and n[1][3]>n[0][3]+2 and n[1][1]>50,n[1])
    chk('level 1 never shows CROWN, level 2 is always COMMON',n[2][3]==0 and n[2][2]>15 and n[3][1]==100,n[2:])
    chk('a stat close to its limit never looks better than it is',ev("(()=>{quiet();game.stats.range=530;const a=rollStat('range',3);game.stats.range=460;const b=rollStat('range',3);return [a.rarity,a.to,b.rarity,b.to]})()")==[1,540,2,540])
    n=ev("""(()=>{let bad=0,full=0;for(let i=0;i<6000;i++){const own=Object.keys(UPGRADES).sort(()=>Math.random()-.5).slice(0,Math.floor(Math.random()*6)).map(u=>[u,1+Math.floor(Math.random()*3)]);quiet(...own);if(i%3==0)game.stats.range=540;if(i%4==0)game.stats.ground=460;const room=own.length<CFG.places;if(!room)full++;
      offerCards();const o=game.offer,ups=o.filter(c=>!c.stat);
      if(o.length<2||(o.length<3&&canCome().length>ups.length)||new Set(o.map(c=>c.id)).size!==o.length||o.some(c=>c.to<=c.from)||ups.some(c=>c.from!==(game.has[c.id]||0)||c.to>3||c.rarity!==c.to-c.from||(!room&&!c.from))||o.some(c=>c.stat&&c.to>CFG.limit[c.id]))bad++}return [bad,full]})()"""); chk('6000 offers: different, each gives something, only owned upgrades once 5 are full',n[0]==0 and n[1]>500,n)
    n=ev("(()=>{const c={};for(let i=0;i<12000;i++){quiet('roots');offerCards();for(const k of game.offer)if(!k.stat)c[k.id]=(c[k.id]||0)+1}const rest=Object.keys(UPGRADES).filter(u=>u!=='quake');const avg=rest.reduce((a,u)=>a+c[u],0)/rest.length;return [c.quake/avg,c.quake/12000]})()")
    chk('a card that completes a combo is about three times as likely, never sure',2.1<n[0]<3.2 and n[1]<.65,n)
    # ---- the 6 combos: on as soon as both are owned, at any level, and never before ----
    chk('6 combos, every upgrade in exactly one',ev("Object.keys(COMBOS).length==6&&Object.keys(UPGRADES).every(u=>Object.values(COMBOS).filter(c=>c.of.includes(u)).length==1&&PARTNER[PARTNER[u]]===u)&&Object.values(COMBOS).every(c=>c.line.split(' ').length<=7)"))
    chk('on with both, off with one',ev("Object.keys(COMBOS).every(id=>{const [a,b]=COMBOS[id].of;return [1,2,3].every(l=>active(id,{[a]:l,[b]:4-l}))&&!active(id,{[a]:3})&&!active(id,{[b]:3})})"))
    def combo(id,scene,js,good,l=1):   # the same scene with the combo and with its two upgrades but the combo switched off
        out=[]
        for off in (True,False):
            out.append(ev(f"(()=>{{const kept=COMBOS.{id}.of;quiet(...pair('{id}',{l}));"+(f"COMBOS.{id}.of=['off','off'];" if off else '')+f"game.player.safe=99;{scene};const r={js};COMBOS.{id}.of=kept;draw();return r}})()"))
            if not off: pg.screenshot(path=S+f'combo_{id}.png')
        chk('combo '+id,good(*out),out)
        return out[1]
    def grows(id,scene,js):   # the same scene at level 1 and level 3
        v=[]
        for l in (1,3): ev(f"quiet(...pair('{id}',{l}));(()=>{{game.player.safe=99;{scene}}})()"); v.append(ev(js))
        chk(f'combo {id} grows with its levels',v[1]>v[0],v)
    still="game.player.reload=1e9;"
    shakes="window.kinds=[];still('heavy',CX+420,CY);for(let i=0;i<120;i++){update(1/90);for(const b of game.blasts)if(!kinds.includes(b.kind))kinds.push(b.kind)}"
    combo('tremor',still+shakes,"[kinds.join(),game.enemies[0].hp<99]",lambda a,b:a==['',False] and b==['tremor,echo',True])
    chk('tremor: again and again while you stand, not while you walk',ev("(()=>{quiet(...pair('tremor'));game.player.safe=99;game.player.reload=1e9;go(5*90);const a=game.fired.tremor.n;for(let k=0;k<8;k++){held.clear();held.add(k%2?'KeyA':'KeyD');go(20)}held.clear();return [a,game.fired.tremor.n-a]})()") in ([2,0],[3,0]))
    grows('tremor',still+row+"go(400)",hurtAll)
    many="for(const [d,a] of [[130,0],[230,.3],[230,-.3],[330,.5],[330,-.5],[330,.1],[330,-.1]])still('normal',CX+d*Math.cos(a),CY+d*Math.sin(a));window.m=0;for(let i=0;i<30;i++){update(1/90);m=Math.max(m,...game.shots.map(s=>s.piece||0))}"
    combo('splinter',"game.has.twin=1;"+many,"[m,"+hurtAll+"]",lambda a,b:a[0]==0 and b[0]==2 and b[1]>a[1])
    grows('splinter',"still('normal',CX+130,CY);for(const a of [.3,-.3])still('normal',CX+260*Math.cos(a),CY+260*Math.sin(a));go(20);window.got=game.enemies[1].hp<99?(99-game.enemies[1].hp)/gunNow().damage:0","got")
    combo('secondLife',still+"big(150);hurt(addEnemy('heavy',CX+200,CY),9);go(60)","ground.goal",lambda a,b:b>a+15)
    grows('secondLife',still+"big(150);game.has.harvest=1;hurt(addEnemy('heavy',CX+200,CY),9);go(60)","ground.goal")
    lose="ground.goal=60;ground.size=60;shapeGround(0);game.player.safe=0;game.player.reload=1e9;addEnemy('normal',game.player.x+20,CY).hp=99;for(let i=0;i<30&&game.state=='play';i++)update(1/90)"
    ev("quiet(...pair('secondLife',1));"+lose+";go(40)"); t=ev(say); pg.wait_for_timeout(60); pg.screenshot(path=S+'combo_saved.png')
    chk('second life: survives losing everything, once',ev("[game.state,game.reborn,ground.goal>=200]")==['play',True,True] and 'YOU LIVE AGAIN' in t and not ev(clash),t); ev("game.enemies=[];"+lose); chk('the second time is the end',ev("game.state")=='over')
    ev("quiet(['last',3]);"+lose); chk('one half alone: no second life',ev("game.state")=='over')
    ev("quiet(...pair('secondLife',3));game.reborn=true;pauseGame()"); chk('pause says when it is used up','Your second life is used up' in ev(say) and not ev(clash)); ev("newGame('play')"); chk('a new run has it again',ev("game.reborn")==False)
    combo('borderland',still+"for(let i=0;i<4;i++)still('heavy',CX+rimAt(0)+40+i%2*170,CY-330+i*220);hurt(addEnemy('heavy',CX+rimAt(0)+40,CY),99);go(2)","[game.shots.filter(s=>s.shard).length,ground.goal]",lambda a,b:a[0]==0 and b[0]>=1)
    grows('borderland',still+"for(let i=0;i<4;i++)still('heavy',CX+rimAt(0)+40+i%2*170,CY-330+i*220);hurt(addEnemy('heavy',CX+rimAt(0)+40,CY),99)","game.shots.length")
    chk('borderland: no shard from a kill in the middle',ev("(()=>{quiet(...pair('borderland',3));game.player.reload=1e9;addEnemy('heavy',CX+150,CY);hurt(addEnemy('normal',CX+30,CY),9);return game.shots.length})()")==0)
    fire="for(let i=0;i<5;i++)still('heavy',CX+150+i*110,CY-200);game.fires.push({x:CX+150,y:CY-200,life:.2,full:1,radius:20,wild:true});go(60)"
    combo('wildfire',still+"hurt(addEnemy('normal',CX+150,CY),9);window.f=game.fires.length;"+fire,"[f,game.enemies.filter(e=>e.hp<99).length]",lambda a,b:a==[0,1] and b[0]==1 and b[1]>=2)
    grows('wildfire',still+fire,"game.enemies.filter(e=>e.hp<99).length")
    combo('stuck',still+"addEnemy('normal',CX+rimAt(0)+10,CY).hp=99;go(60)","game.enemies[0].x-CX",lambda a,b:b>a+50)
    chk('stuck: short, once per enemy',ev("(()=>{quiet(...pair('stuck'));game.player.reload=1e9;game.player.safe=99;const e=addEnemy('normal',CX+rimAt(0)+5,CY);e.hp=99;go(20);const a=e.frozen;go(160);const b=e.frozen;e.x=CX+400;go(120);return a>0&&b===0&&e.frozen===0})()"))
    n=ev("(()=>{quiet(...pair('stuck'));game.player.reload=1e9;const e=addEnemy('normal',CX+10,CY);e.frozen=.5;e.ringed=true;const o=addEnemy('heavy',CX+120,CY);o.ringed=true;go(9);const g=ground.goal;hurt(e,9);return [g,o.hp<8,o.frozen>.5,game.blasts.some(b=>b.kind=='shatter')]})()"); chk('stuck: a frozen enemy cannot hurt you. Killed, it shatters, hurts and freezes those near',n==[260,True,True,True],n)
    grows('stuck',still+"addEnemy('normal',CX+rimAt(0)+10,CY).hp=99;go(30)","game.enemies[0].frozen")
    n=ev("""(()=>{quiet(...Object.keys(UPGRADES).map(u=>[u,3]));big(360);game.stats.damage=3;game.player.safe=1e9;let most={shots:0,fires:0,blasts:0,pulses:0};for(let i=0;i<150;i++)addEnemy(['normal','fast','heavy'][i%3],CX+Math.cos(i)*(100+i*3),CY+Math.sin(i)*(100+i*3));
      for(let i=0;i<1200;i++){update(1/90);for(const k in most)most[k]=Math.max(most[k],game[k].length)}return [game.enemies.length,game.shots.length+game.pulses.length+game.sparks.length+game.fires.filter(f=>f.wild).length,most]})()""")
    chk('a crowd of 150 with everything: every chain ends',n[0]==0 and n[1]==0 and n[2]['pulses']<=1,n)
    # ---- the moment a combo starts: the halves meet, then the name ----
    ev("quiet('quake');cards(['roots',1]);pickCard(0);game.queue.forEach(q=>q.at+=99)"); time.sleep(.2); a0=ev(say); pg.screenshot(path=S+'13_apart.png'); time.sleep(.55); pg.screenshot(path=S+'13_moment.png'); t0=ev("game.time"); a=ev(say); time.sleep(.2)
    chk('a new combo: first the halves, then its name, the game goes on','TREMOR' not in a0 and 'TREMOR' in a and ev("game.time")>t0 and ev("game.state")=='play' and not ev(clash),(a0,a)); time.sleep(2); chk('then it is gone',ev("game.moments.length")==0 and 'TREMOR' not in ev(say))
    ev("quiet('quake','roots');cards(['roots',2]);pickCard(0)"); chk('a level up of an active combo does not show it again',ev("game.moments.length")==0)
    chk('every moment fits the screen',ev("""Object.keys(COMBOS).flatMap(id=>[{id,time:1},{id,time:1,saved:true}]).every(m=>{quiet();game.moments=[m];return CLASH.length==0})""".replace('CLASH',clash)))
    # ---- balance: simulated players through the real update(). The big samples are in tools/sim.js ----
    # lag = how late they react. idle never moves. stops = plays wave 1 well, then never moves again.
    ev(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'players.js')).read()+";window.simGame=simGame;window.FIVES=[['trail','burst','ring','sand','last'],['twin','pierce','walker','overflow','burst'],['last','roots','quake','harvest','twin'],['walker','overflow','trail','burst','pierce']];0")   # whole builds with 2 combos each
    r=ev("""()=>{const run=o=>{const g=simGame(o);return [g.won?'won':g.state,g.wave,g.time,g.most]};
    const many=(n,o)=>Array.from({length:n},()=>run(o)),out={idle:many(20,{lag:99}),stops:[]};
    for(const id in UPGRADES)out.stops.push(...many(5,{first:id,stop:true}));
    out.owns=[];for(const id in COMBOS)out.owns.push(...many(5,{lag:99,start:Object.fromEntries(pair(id,3))}));for(const five of FIVES)out.owns.push(...many(5,{lag:99,start:Object.fromEntries(five.map(u=>[u,3]))}));out.owns.push(...many(5,{lag:99,all:3}),...many(5,{lag:99,all:1}));out.random=many(20,{});out.builder=many(20,{pick:'builder'});return out}""")
    for k,v in r.items(): print(k,'wins',sum(x[0]=='won' for x in v),'of',len(v),'| lost in wave',sorted(x[1] for x in v if x[0]!='won'))
    chk('never moving always loses, in wave 1 or 2',all(x[0]=='over' and x[1]<3 for x in r['idle']),max(x[2] for x in r['idle']))
    chk('never moving always loses, whatever he owns',all(x[0]=='over' for x in r['owns']))
    chk('playing wave 1 then never moving loses',all(x[0]=='over' for x in r['stops']))
    chk('nobody has more than 40 alive in 10 waves',all(x[3]<=40 for v in r.values() for x in v))
    wins=[x[2] for k in('random','builder') for x in r[k] if x[0]=='won']
    chk('a win takes about 6 minutes',wins and 300<sorted(wins)[len(wins)//2]<450,sorted(wins))
    chk('choosing well matters, and it is neither lost nor won in advance',5<=sum(x[0]=='won' for x in r['builder'])<=16 and sum(x[0]=='won' for x in r['random'])<=10)
    chk('waves 1 to 3 are easy: most reach wave 4 even with random cards',sum(x[1]>3 for x in r['random']+r['builder'])>=32)
    # a player who keeps dodging rarely sees cracks
    seen=ev('''()=>[.15,.45].map(lag=>{let all=0,crack=0;for(let n=0;n<12;n++){newGame('play');held.clear();let think=0,i=0;
      while((game.state==='play'||game.state==='choose')&&i++<60000){if(game.state==='choose'){pickCard(Math.floor(Math.random()*game.offer.length));continue}
        think-=1/60;if(think<=0){think=lag;held.clear();const p=game.player;let fx=0,fy=0;
          for(const e of game.enemies){const dx=p.x-e.x,dy=p.y-e.y,d=Math.hypot(dx,dy),q=300+e.radius;if(d<q){fx+=dx/d*(q-d);fy+=dy/d*(q-d)}}
          fx+=(CX-p.x)*.35;fy+=(CY-p.y)*.35;if(fx>12)held.add('KeyD');if(fx<-12)held.add('KeyA');if(fy>12)held.add('KeyS');if(fy<-12)held.add('KeyW')}
        update(1/120);update(1/120);all++;if(game.cracks.length)crack++}}held.clear();return Math.round(crack/all*1000)/10})''')
    chk('a dodging player rarely sees cracks (% of the time)',all(x<14 for x in seen),seen)
    # mid-game view + frame cost
    ev("quiet('twin','trail','ring','burst');startWave(4);ground.goal=340;game.player.safe=999;for(let i=0;i<1300;i++){held.clear();held.add(['KeyW','KeyD','KeyS','KeyA'][Math.floor(i/55)%4]);update(1/90)}held.clear()")
    pg.screenshot(path=S+'6_mid.png')
    # wave 10 with finished builds and fast guns: real frames, and the cost of our own code
    slow=[]
    for f in range(4):
      ev(f"quiet(...FIVES[{f}].map(u=>[u,3]));game.stats.rate=1.9;game.stats.damage=1.5"); ev("startWave(9);game.player.safe=9999;const k=['KeyW','KeyD','KeyS','KeyA'];for(let i=0;i<1300;i++){held.clear();held.add(k[Math.floor(i/55)%4]);ground.goal=350;update(1/90)}held.clear()")
      pg.screenshot(path=S+f'6_late{f}.png')
      fps=ev("new Promise(ok=>{const t=[],k=['KeyW','KeyD','KeyS','KeyA'];let l=performance.now(),i=0;(function f(){const n=performance.now();t.push(n-l);l=n;held.clear();held.add(k[Math.floor(i++/30)%4]);game.player.safe=99;ground.goal=Math.max(350,ground.goal);t.length<200?requestAnimationFrame(f):(held.clear(),ok([game.enemies.length,200/t.reduce((a,b)=>a+b)*1000,t.sort((a,b)=>a-b)[190]]))})()})"); slow.append(fps); print('wave 10, build',f,': enemies, frames per second, slow frame ms',[round(x) for x in fps])
    chk('wave 10: above 50 frames a second with every finished build, even without a graphics card',all(x[1]>50 and x[2]<34 for x in slow))
    ms=ev("(()=>{ground.goal=390;game.player.safe=99;const t=performance.now();for(let i=0;i<200;i++)update(1/180);return (performance.now()-t)/100})()"); chk('late wave: the rules take under 2 ms a frame',ms<2,round(ms,2))
    ms=ev("(()=>{const t=performance.now();for(let i=0;i<100&&game.state=='play';i++){update(1/90);draw()}return (performance.now()-t)/100})()"); print('js ms per frame',round(ms,2))
    for w,h in((1366,768),(1280,1024),(2560,1080)):
        pg.set_viewport_size({'width':w,'height':h}); time.sleep(.2)
        v=ev("[view.scale*W<=canvas.width+1,view.scale*H<=canvas.height+1,document.documentElement.scrollWidth<=innerWidth]"); chk(f'fits {w}x{h}',all(v))
    ev("newGame('ready')"); pg.set_viewport_size({'width':1280,'height':1024}); time.sleep(.2); pg.screenshot(path=S+'7_small.png')
    chk('no errors',not errs,errs)
    b.close()
print('ALL OK' if ok else 'FAILED')
