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
      window.go=n=>{for(let i=0;i<n;i++)update(1/90)};window.pair=(id,l=1)=>COMBOS[id].of.map(u=>[u,l]);window.big=g=>{ground.goal=ground.size=g;shapeGround(0)};0""")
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
    chk('growth capped',ev("ground.goal")==400 and ev("Math.max(...ground.rim)")<540,ev("Math.max(...ground.rim)"))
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
    # ---- upgrades: each one against the same scene without it ----
    chk('12 upgrades, name and one short line at every level',ev("Object.values(UPGRADES).length==12&&Object.values(UPGRADES).every(u=>u.name&&[1,2,3].every(l=>u.line(l).length<=52&&!/undefined|NaN/.test(u.line(l))))"))
    def effect(name,up,scene,js,good,shot=.35):
        out=[]
        for u in ('',f"'{up}'"):
            ev(f"quiet({u});game.player.safe=99;{scene}"); time.sleep(shot)
            if u: pg.screenshot(path=S+f'up_{up}.png')
            out.append(ev(js))
        chk('upgrade '+name,good(*out),out)
    # simulated time, so both sides get exactly the same number of steps
    go="for(let i=0;i<%d;i++)update(1/90);"
    effect('twin','twin',"addEnemy('heavy',CX+200,CY);addEnemy('heavy',CX-210,CY);"+go%60,"game.enemies.filter(e=>e.hp<9).length",lambda a,b:a==1 and b==2,.05)
    effect('pierce','pierce',"addEnemy('heavy',CX+130,CY);addEnemy('heavy',CX+240,CY);"+go%30,"game.enemies.filter(e=>e.hp<9).length",lambda a,b:a==1 and b==2,.03)
    effect('trail','trail',"game.player.reload=1e9;addEnemy('heavy',CX-150,CY);held.add('KeyD');"+go%50+"held.clear();"+go%50,"game.enemies[0].hp",lambda a,b:a==9 and b<9,.03)
    effect('ring','ring',"game.player.reload=1e9;addEnemy('heavy',CX+340,CY);"+go%100,"game.enemies[0].hp",lambda a,b:a==9 and b==4.5,.05)
    effect('walker','walker',"game.player.x=CX+230;addEnemy('heavy',CX+420,CY);"+go%110,"9-game.enemies[0].hp",lambda a,b:b>=a*1.6,.03)
    effect('burst','burst',"game.player.reload=1e9;const e=addEnemy('normal',CX+200,CY);addEnemy('fast',CX+270,CY+40);addEnemy('normal',CX+150,CY-60);hurt(e,2);"+go%3,"game.enemies.length",lambda a,b:a==2 and b==0,.05)  # the blast chains
    # OVERFLOW: enemies just outside the edge, one kill elsewhere
    full="ground.goal=ground.size=400;shapeGround(0);game.player.reload=1e9;"
    effect('overflow','overflow',full+"for(let i=0;i<4;i++)addEnemy('heavy',CX+Math.cos(i*TAU/4)*(rimAt(i*TAU/4)+90),CY+Math.sin(i*TAU/4)*(rimAt(i*TAU/4)+90));hurt(addEnemy('normal',CX+250,CY+100),9);"+go%14,"game.enemies.filter(e=>e.hp==7).length",lambda a,b:a==0 and b==4,.05)
    chk('overflow needs a full ground',ev("(()=>{quiet('overflow');game.player.reload=1e9;hurt(addEnemy('normal',CX+200,CY),9);return game.pulses.length})()")==0)
    chk('overflow + burst cannot run away: a crowd dies, one ring a second',ev("(()=>{quiet('overflow','burst');"+full+"game.player.safe=99;let most=0,rings=0,last=null;for(let t=0;t<270;t++){if(t%3==0){const a=t*.7;addEnemy('fast',CX+Math.cos(a)*500,CY+Math.sin(a)*500)}ground.goal=400;if(t%20==0&&game.enemies[0])hurt(game.enemies[0],9);update(1/90);most=Math.max(most,game.pulses.length);const p=game.pulses[game.pulses.length-1];if(p&&p!==last){rings++;last=p}}return most==1&&rings>=2&&rings<=4})()"))
    # LAST STAND: rises smoothly, real shots match
    rate="gunStats(game.has,false,%s).rate*CFG.gun.delay"
    ev("quiet('last')"); v=[ev(rate%g) for g in (400,340,240,140,45,0)]
    chk('last stand: normal on big ground, rises evenly, never past its top',v[0]==1 and v[0]<v[1]<v[2]<v[3]<v[4]==v[5]==ev("CFG.lastStand.rate[0]"),v)
    effect('last','last',"ground.goal=ground.size=110;shapeGround(0);const e=addEnemy('heavy',CX+230,CY);e.speed=0;e.push=0;e.hp=e.hpMax=99;"+go%400,"99-game.enemies[0].hp",lambda a,b:b>=a*1.7,.03)
    # QUAKE: a real hit hurts all the shove reaches, nobody further out
    effect('quake','quake',"game.player.safe=0;game.player.reload=1e9;addEnemy('heavy',CX+40,CY);addEnemy('heavy',CX-200,CY);addEnemy('heavy',CX,CY-440);update(1/90);game.freeze=0;"+go%14,"game.enemies.map(e=>e.hp).join()",lambda a,b:a=='9,9,9' and b=='7,7,9',.03)
    chk('quake kills are gone at once and feed the ground',ev("(()=>{quiet('quake');game.player.reload=1e9;addEnemy('normal',CX+20,CY);addEnemy('normal',CX+90,CY);update(1/90);return [game.enemies.length,game.seeds.length]})()")==[0,2])
    # DEEP ROOTS
    effect('roots','roots',"const e=addEnemy('heavy',CX+240,CY);e.speed=0;e.push=0;e.hp=e.hpMax=99;"+go%180,"99-game.enemies[0].hp",lambda a,b:b>=a*2.3,.03)
    st=ev("""(()=>{quiet('roots');game.player.safe=99;game.player.reload=1e9;const e=addEnemy('heavy',CX+400,CY);e.speed=0;const go=s=>{for(let i=0;i<s*90;i++)update(1/90);return gunNow().damage};
      const o=[go(.2),go(.3),go(5)];o.push(go(.8),go(1));held.add('KeyA');o.push(go(.3));held.clear();o.push(go(.25),go(.4));return o})()""")
    chk('roots: after a moment, ends when the edge crumbles, back after moving',st==[1,3,3,1,1,1,1,3],st)
    ev("quiet('roots');game.player.safe=99;game.player.reload=1e9;addEnemy('heavy',CX+400,CY).speed=0"); until("game.player.still>5"); pg.screenshot(path=S+'up_roots_dry.png')
    # all ten together
    chk('all 12 at once: numbers multiply',ev("(()=>{quiet(...Object.keys(UPGRADES));const g=gunStats(game.has,true,45,true);return [g.damage,Math.round(g.rate*CFG.gun.delay*100)/100,g.targets]})()")==[6,4,4])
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
    few=ev("(()=>{let low=1e9;for(const g of [1,30,46,60,90,150,260,400])for(let i=0;i<30;i++){ground.goal=ground.size=g;shapeGround(0);const a=Math.random()*TAU,r=Math.max(0,rimAt(a)-17)*Math.random();const l=crackLines(CX+Math.cos(a)*r,CY+Math.sin(a)*r);low=Math.min(low,l.length);if(l.some(c=>c.points.some(p=>!isFinite(p.x+p.y+p.k))))low=-1}return low})()")
    chk('a pattern works on any ground size and spot',few>0,few)
    ms=ev("(()=>{ground.goal=ground.size=400;shapeGround(0);const t=[];for(let i=0;i<41;i++){const a=performance.now();crackLines(CX+i*7,CY);t.push(performance.now()-a)}return t.sort((a,b)=>a-b)[20]})()"); chk('making a pattern fits well inside one frame',ms<8,round(ms,1))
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
    chk('bar: full, time and spawning do not move it, a kill does',a==b1==c==1 and abs(d-24/25)<1e-9 and abs(ev("game.bar")-d)<.01,(a,b1,c,d))
    # ---- numbers come from the game: change the setting, the screens follow ----
    ev("window.said=[];if(!window.fill0){window.fill0=ctx.fillText.bind(ctx);ctx.fillText=(t,x,y)=>{const m=ctx.measureText(t),w=m.width,l=ctx.textAlign=='left'?x:ctx.textAlign=='right'?x-w:x-w/2;said.push({t,l,r:l+w,a:y-m.actualBoundingBoxAscent,b:y+m.actualBoundingBoxDescent});fill0(t,x,y)}};0")
    # every text drawn in one frame, and the pairs that overlap or leave the screen
    clash="(()=>{said.length=0;draw();const o=[];said.forEach((p,i)=>{if(p.l<0||p.r>W||p.a<0||p.b>H)o.push(p.t);said.slice(i+1).forEach(q=>{if(p.l<q.r&&q.l<p.r&&p.a<q.b&&q.a<p.b)o.push(p.t+' x '+q.t)})});return o})()"
    listed="Object.keys(game.has).every(id=>said.some(s=>s.t==UPGRADES[id].line(game.has[id])))&&activeCombos().every(id=>said.some(s=>s.t==COMBOS[id].name)&&said.some(s=>s.t==COMBOS[id].line))"
    say="(said.length=0,draw(),said.map(s=>s.t))"
    ev("quiet('twin','pierce','walker','ring');pauseGame()"); t=ev(say)
    chk('pause shows upgrades and numbers',all(x in t for x in('PAUSED','YOU HAVE','4 OF 5 PLACES','YOUR COMBOS','DAMAGE','2','2.4','4.8 near the edge','TARGETS','TWIN SHOT','PIERCE','EDGE WALKER','RING OF FIRE')) and ev(listed),t)
    chk('pause: no overlapping text',not ev(clash),ev(clash))
    ev("CFG.gun.damage=3;CFG.gun.delay=.2"); t=ev(say); ev("CFG.gun.damage=1;CFG.gun.delay=.42"); chk('pause numbers follow the settings','6' in t and '10 near the edge' in t)
    ev("resumeGame()"); t=ev(say); chk('play: no numbers, no upgrade names',set(t)=={'WAVE 1 OF 5','P  PAUSE'},t)
    chk('a mark for every upgrade',ev("Object.keys(UPGRADES).every(id=>MARKS[id])"))
    n=ev("""(()=>{const all=Object.keys(UPGRADES);let sets=0,bad=[];for(let m=0;m<4096;m++){const own=all.filter((u,i)=>m>>i&1);if(own.length>CFG.places)continue;sets++;const has=Object.fromEntries(own.map(u=>[u,1])),sit=seating(has);
      if(sit.length!==own.length||new Set(sit).size!==own.length||activeCombos(has).some(c=>{const [a,b]=COMBOS[c].of.map(u=>seatAt(sit.indexOf(u)));return Math.abs(Math.hypot(a[0]-b[0],a[1]-b[1])-84)>1}))bad.push(own)}return [sets,bad.length]})()""")
    chk('in every possible set of up to 5, combo partners sit next to each other',n==[1586,0],n)
    ev("quiet()"); t=ev("Object.keys(UPGRADES).map(id=>changeLine({id,from:0,to:1}))"); chk('the number on a new card',t==['TARGETS 1 > 2','DAMAGE 1 > 2','FIRE DAMAGE 1','HEALTH LOST 50%','SHOTS PER SECOND 2.4 > 4.8','BLAST DAMAGE 1','WAVE DAMAGE 2','TOP SHOTS PER SECOND 2.4 > 4.8','QUAKE DAMAGE 2','DAMAGE 1 > 3','ENEMY SPEED 100% > 75%','GROWTH PER KILL 100% > 200%'],t)
    chk('every level changes the number on the card',ev("Object.keys(UPGRADES).every(id=>new Set([1,2,3].map(l=>NUMBERS[id](l)[1])).size==3)"))
    # pause: every set of up to 5 upgrades, at mixed levels: nothing overlaps, everything is listed, nothing promised that cannot come
    n=ev("""(()=>{const all=Object.keys(UPGRADES),bad=[];let i=0;for(let m=0;m<4096;m++){const own=all.filter((u,k)=>m>>k&1);if(own.length>CFG.places)continue;i++;quiet(...own.map((u,k)=>[u,(k+i)%4===3?3:(k+i)%4+1]));ground.goal=120;pauseGame();
      const c=CLASH,near=said.filter(x=>x.t.startsWith('needs ')&&!x.t.endsWith('LV 3')).length,want=own.length<CFG.places?Object.values(COMBOS).filter(c=>c.of.filter(u=>game.has[u]).length===1).length:0;
      const crowns=said.filter(x=>x.t.startsWith('needs ')&&x.t.endsWith('LV 3')).length,open=activeCombos().filter(c=>!crowned(c)).length,full=activeCombos().filter(c=>crowned(c)).every(c=>said.some(x=>x.t===COMBOS[c].crown));
      if(c.length||!(LISTED)||near!==want||crowns!==open||!full||said.some(x=>x.r>1256&&x.l<1256&&x.a>450))bad.push([own,c,near,want,crowns,open])}return [i,bad.length,bad.slice(0,2)]})()""".replace('CLASH',clash).replace('LISTED',listed))
    chk('pause: all 1586 sets of upgrades: no overlap, his and not his are right',n[:2]==[1586,0],n)
    ev("quiet(['roots',3],['quake',3],['twin',2],['last',2],['pierce',1]);ground.goal=120;pauseGame()"); t=ev(say)
    chk('pause with 5 places full: what can still be crowned, nothing he can no longer get',all(x in t for x in('CAN BE CROWNED','needs TWIN SHOT at LV 3','needs LAST STAND at LV 3','needs PIERCE and TWIN SHOT at LV 3','A second, wider shake follows.')) and 'ONE CARD AWAY' not in t,t)
    chk('pause shows the values of this moment',any('standing still' in x for x in t) and any('on a tiny ground' in x for x in t) and ev("num(gunNow().rate)") in t,t[:12])
    pg.screenshot(path=S+'12_pause5.png'); ev("quiet(['roots',2],'quake','trail');pauseGame()"); t=ev(say); pg.wait_for_timeout(60); pg.screenshot(path=S+'12_pause3.png')
    chk('pause with places left: what is one card away',all(x in t for x in('ONE CARD AWAY','NOT YOURS YET','needs TWIN SHOT','needs BURST','needs LAST STAND','needs RING OF FIRE','needs DEEP ROOTS and QUAKE at LV 3')),t)
    ev("quiet('roots','walker');game.player.x=CX+230;go(60);pauseGame()"); t=ev(say); chk('pause while rooted at the edge',all(x in t for x in('3','standing still now','4.8','near the edge now')) and not ev(clash),t[:9])
    # every card at every level, alone and as a combo card, in both looks
    # with every state of its two partners (not owned, owned at 1, owned at 3), places free, one left and full
    bad=ev("""(()=>{const bad=[];let n=0;for(const id in UPGRADES){const mates=Object.keys(COMBOS).filter(c=>COMBOS[c].of.includes(id)).map(c=>partner(c,id)),rest=Object.keys(UPGRADES).filter(u=>u!==id&&!mates.includes(u));
      for(const [a,b] of [[0,0],[1,0],[0,1],[1,1],[3,0],[0,3],[3,3],[1,3]])for(const more of [0,2,4])for(const [from,to] of [[0,1],[0,2],[0,3],[1,2],[1,3],[2,3]]){
        const own=[...(a?[[mates[0],a]]:[]),...(b?[[mates[1],b]]:[]),...(from?[[id,from]]:[])];for(const u of rest)if(own.length<more)own.push([u,1]);if(!from&&own.length>=CFG.places)continue;
        quiet(...own);cards([id,to],[id,to],[id,to]);const news=comboNews(game.offer[0]);n++;
        for(game.cursor=0;game.cursor<3;game.cursor++){const c=CLASH,wide=said.filter(s=>s.a>240&&s.b<880&&s.r-s.l>CARD.w-20).map(s=>s.t),low=said.filter(s=>s.a>CARD.top&&s.a<CARD.top+CARD.h&&s.b>CARD.top+CARD.h).map(s=>s.t),t=said.map(s=>s.t);
          const words=news.every(k=>k.kind==='want'?t.includes('COMBO WITH')&&t.includes(UPGRADES[k.mate].name):t.includes(COMBOS[k.c].name)&&(k.kind!=='new'||t.includes(COMBOS[k.c].line)&&t.includes('COMBO WITH YOUR '+UPGRADES[k.mate].name))&&(k.kind!=='crown'||t.includes(COMBOS[k.c].crown)));
          if(c.length||wide.length||low.length||!words)bad.push([id,from,to,own,c,wide,low,words])}}}return [n,bad.length,bad.slice(0,2)]})()""".replace('CLASH',clash)); chk('every card in every state: no overlap, inside the card, the combos in words',bad[0]>1200 and bad[1]==0,bad)
    news="comboNews(game.offer[0]).map(n=>n.kind+' '+n.c).join()"
    def told(own,card): ev(f"quiet({own});cards({card})"); return ev(news)
    v=[told("'quake'","['roots',1]"),told("['quake',3],['roots',2],'twin'","['roots',3]"),told("['quake',3]","['roots',3]"),told("'quake',['roots',1]","['roots',2]"),told("'trail','burst','ring','sand'","['roots',1]"),told("'trail','burst','ring','sand','roots'","['roots',2]")]
    chk('a card knows what it completes, crowns, and what can no longer come',v==['new tremor,want fourWinds','crown tremor,grow fourWinds','crown tremor,want fourWinds','grow tremor,want fourWinds','',''],v)
    ev("quiet('quake',['roots',2],'twin','walker');cards(['pierce',1],['quake',2],['trail',1])"); t=ev(say); pg.wait_for_timeout(60); pg.screenshot(path=S+'14_last.png')
    chk('one place left: said on the choice screen, dead ends too','ONE PLACE LEFT' in t and 'No combo in this run' in t,t)
    ev("quiet(['quake',2],['roots',3],['twin',3],['pierce',1],['last',1]);cards(['quake',3],['pierce',3],['last',2])"); t=ev(say); pg.wait_for_timeout(60); pg.screenshot(path=S+'14_crowns.png')
    chk('places full: said, and a card that crowns says what changes',all(x in t for x in('ALL PLACES FULL. RAISE WHAT YOU HAVE.','CROWNS YOUR COMBO','A second, wider shake follows.','The pieces split again.','CROWNED IN 2 MORE LEVELS')),t)
    # the shown rate is the real one: count shots in simulated time
    ev("quiet('walker');game.player.safe=1e9;const e=addEnemy('heavy',CX+240,CY);e.speed=0;e.push=0;e.hp=1e9;window.n=0;const u=game.shots;for(let i=0,l=0;i<900;i++){const before=game.shots.length;game.player.reload<=1/90*gunStats(game.has,false).rate&&n++;update(1/90)}")
    chk('real shots per second match',abs(ev("n")/10-2.38)<.12,ev("n")/10)
    # ---- the choice ----
    ev("quiet();game.queue=[]"); chk('wave end stops for a choice',until("game.state=='choose'"))
    ev("held.clear()"); chk('3 different upgrades',ev("new Set(game.offer.map(c=>c.id)).size")==3)
    c=ev("[game.cursor,game.wave]"); pg.keyboard.press('1'); chk('ignores keys for the first moment',ev("game.state")=='choose')
    time.sleep(.6); t0=ev("game.time"); x0=ev("game.player.x"); pg.keyboard.press('d'); pg.screenshot(path=S+'10_choose.png'); time.sleep(.3)
    chk('game is stopped, arrows move the cursor',ev("game.time")==t0 and ev("game.player.x")==x0 and ev("game.cursor")==2)
    pg.keyboard.press('a'); want=ev("game.offer[game.cursor].id"); pg.keyboard.press('Space')
    chk('SPACE picks the marked one, wave 2 starts',ev("game.has[%r]>0&&Object.keys(game.has).length==1&&game.state=='play'&&game.wave==1"%want))
    for i,key in ((0,'1'),(1,'2'),(2,'3')):
        ev("quiet();game.queue=[]"); until("game.state=='choose'"); time.sleep(.45); want=ev(f"game.offer[{i}].id"); pg.keyboard.press(key)
        chk('key '+key+' picks',ev("game.state=='play'&&game.has[%r]>0"%want))
    # fewer left: fewer offered, and dead keys stay dead
    for left in (2,1):
        ev(f"quiet(...['roots','quake','last','trail','sand'].map((u,i)=>[u,i<{left}?2:3]));game.wave=8;game.queue=[]"); until("game.state=='choose'"); time.sleep(.45); pg.screenshot(path=S+f'10_choose{left}.png')
        pg.keyboard.press(str(left+1)); chk(f'{left} left: offers {left}, all COMMON, key {left+1} does nothing',ev(f"game.offer.length=={left}&&game.state=='choose'&&game.offer.every(c=>c.rarity==1)") and not ev(clash))
        want=ev("game.offer[game.offer.length-1].id"); pg.keyboard.press('d'); pg.keyboard.press('Space'); chk('picks the last one, next wave',ev(f"game.state=='play'&&game.wave==9&&game.has['{want}']==3"))
    ev("quiet(...['roots','quake','last','trail','sand'].map(u=>[u,3]));game.wave=8;game.queue=[]"); chk('all 5 at level 3: no choice, straight on',until("game.wave==9") and ev("game.state=='play'&&game.queue.length>0"))
    # a whole game by keyboard: 4 choices, then the win screen, then a clean restart
    ev("quiet();game.queue=[]"); n=0
    while n<4 and until("game.state=='choose'"):
        chk(f'choice {n+1} offers 3 that still give something',ev("game.offer.length==3&&game.offer.every(c=>c.to>(game.has[c.id]||0)&&c.to<=3)")); time.sleep(.45)
        pg.keyboard.press('2'); n+=1; ev("game.queue=[]")
    chk('4 choices then win',n==4 and until("game.state=='won'") and ev("game.wave")==4)
    chk('KEEP GOING is marked first',ev("game.cursor==0&&ENDINGS[0].name=='KEEP GOING'")); pg.keyboard.press('2'); pg.keyboard.press('Space'); chk('win: ignores keys for the first moment',ev("game.state")=='won')
    time.sleep(1.2); pg.screenshot(path=S+'11_win.png'); chk('win: no overlapping text',not ev(clash),ev(clash))
    pg.keyboard.press('w'); chk('win: up does nothing',ev("game.state")=='won')
    pg.keyboard.press('d'); chk('win: arrows move the mark',ev("game.cursor")==1); pg.screenshot(path=S+'11_win2.png'); pg.keyboard.press('Space')
    clean="game.state=='play'&&game.wave==0&&Object.keys(game.has).length==0&&ground.goal==260&&game.enemies.length+game.shots.length+game.fires.length+game.blasts.length+game.seeds.length+game.pulses.length+game.moments.length+game.flares.length==0&&game.queue.length==CFG.waves[0].normal&&game.player.x==CX&&game.tough.hp==1"
    chk('NEW RUN resets everything',ev(clean))
    for key in ('1','Space'):
        ev("quiet('twin','pierce','ring','burst');game.wave=4;game.queue=[]"); until("game.state=='won'"); time.sleep(1); pg.keyboard.press(key)
        chk(key+': KEEP GOING, normal ground, an upgrade',ev("game.state=='choose'&&ground.goal==260&&game.offer.length==3")); time.sleep(1); pg.screenshot(path=S+'11_after.png')
        pg.keyboard.press('1'); chk('then wave 6 with one more',ev("game.state=='play'&&game.wave==5&&Object.values(game.has).reduce((a,b)=>a+b)>4&&Math.abs(ground.size-260)<5") and 'WAVE 6' in ev(say),ev("ground.size"))
    ev("quiet('twin');game.wave=4;game.queue=[]"); until("game.state=='won'"); time.sleep(1); pg.keyboard.press('2'); chk('key 2 is NEW RUN',ev(clean))
    # ---- endless waves ----
    chk('waves 1 to 5 as they were',ev("JSON.stringify(CFG.waves)")=='[{"seconds":26,"normal":25},{"seconds":28,"normal":34,"fast":12},{"seconds":29,"normal":42,"fast":22,"heavy":8},{"seconds":30,"normal":80,"fast":60,"heavy":20},{"seconds":32,"normal":130,"fast":115,"heavy":44}]' and ev("[0,1,2,3,4].every(n=>waveSpec(n).hp==1&&waveSpec(n).speed==1)"))
    chk('every later wave is harder, none is ever easier',ev("(()=>{for(let n=5;n<60;n++){const a=waveSpec(n-1),b=waveSpec(n);if(!(b.hp>a.hp*1.2&&b.speed>=a.speed&&b.normal>=a.normal&&b.fast>=a.fast&&b.heavy>=a.heavy))return false}return true})()"),ev("[5,6,9].map(n=>JSON.stringify(waveSpec(n)))"))
    chk('tougher enemies: health and speed really used, core starts full',ev("(()=>{quiet();startWave(7);const h=addEnemy('heavy',0,0),w=waveSpec(7);return h.hp>=Math.floor(9*w.hp)&&h.hp<=9*w.hp+1&&h.hpMax==h.hp&&Math.abs(h.speed-95*w.speed)<1e-9})()"))
    chk('ring still takes half of a tougher enemy',ev("(()=>{quiet('ring');game.player.reload=1e9;game.tough={hp:4,speed:1};const e=addEnemy('heavy',CX+200,CY);update(1/90);return e.hp==e.hpMax/2})()"))
    ev("quiet();game.wave=2"); a=ev(say); ev("game.wave=6"); chk('top text',"WAVE 3 OF 5" in a and "WAVE 7" in ev(say))
    ev("quiet();game.wave=11;ground.goal=50;game.player.reload=1e9;addEnemy('normal',CX+60,CY)"); until("game.state=='over'"); time.sleep(1); pg.screenshot(path=S+'5_over12.png')
    chk('game over shows the wave, no overlap','WAVE 12' in ev(say) and not ev(clash),ev(clash))
    ev("quiet('ring','roots','twin');game.wave=3;ground.goal=50;game.player.reload=1e9;addEnemy('normal',CX+60,CY)"); until("game.state=='over'"); pg.keyboard.press('Space')
    chk('SPACE after a loss resets everything',ev("game.state=='play'&&game.wave==0&&Object.keys(game.has).length==0&&ground.goal==260"))
    # ---- levels: each one is stronger in play, not only on the card ----
    def levels(name,up,scene,js,rising=True):
        v=[]
        for l in (0,1,2,3):
            ev(f"(()=>{{quiet(...({l}?[['{up}',{l}]]:[]));game.player.safe=99;{scene}}})()"); v.append(ev(js))
        w=v if rising else v[::-1]; chk('levels: '+name,w[0]<w[1]<w[2]<w[3],[round(x,2) for x in v])
    row="for(let i=0;i<6;i++){const e=addEnemy('heavy',CX+Math.cos(i+.3)*200,CY+Math.sin(i+.3)*200);e.speed=0;e.push=0;e.hp=e.hpMax=99}"; hurtAll="game.enemies.reduce((a,e)=>a+99-e.hp,0)"
    levels('TWIN SHOT','twin',row+"go(12)",hurtAll); levels('PIERCE','pierce',row+"go(12)",hurtAll)
    levels('EDGE WALKER','walker',"game.player.x=CX+230;"+row+"go(400)",hurtAll); levels('LAST STAND','last',"big(100);"+row+"go(400)",hurtAll); levels('DEEP ROOTS','roots',row+"go(400)",hurtAll)
    levels('FIRE TRAIL','trail',"game.player.reload=1e9;const e=addEnemy('heavy',CX+60,CY+60);e.speed=0;e.hp=99;held.add('KeyD');go(40);held.clear();go(200)","99-game.enemies[0].hp")
    levels('RING OF FIRE','ring',"game.player.reload=1e9;addEnemy('heavy',CX+340,CY);go(140)","9-game.enemies[0].hp")
    levels('BURST','burst',"game.player.reload=1e9;"+row+"addEnemy('normal',CX,CY-10);hurt(game.enemies[6],9);go(1)","(()=>{let n=0;for(const d of [140,175,215]){game.enemies=[];const b=addEnemy('heavy',CX+d+42,CY);b.hp=99;game.has.ring=0;hurt(addEnemy('normal',CX,CY),9);n+=99-b.hp}return n})()")
    levels('OVERFLOW','overflow',"big(400);game.player.reload=1e9;for(const d of [100,220,290]){const e=addEnemy('heavy',CX+rimAt(0)+d,CY);e.speed=0;e.hp=99}hurt(addEnemy('normal',CX-200,CY),9);go(60)",hurtAll)
    levels('QUAKE','quake',"game.player.safe=0;game.player.reload=1e9;for(const d of [250,370,450]){const e=addEnemy('heavy',CX,CY+d);e.speed=0;e.hp=99}addEnemy('normal',CX+20,CY).hp=99;go(1)",hurtAll)
    levels('QUICKSAND','sand',"game.player.reload=1e9;addEnemy('normal',CX+230,CY);go(60)","230-(game.enemies[0].x-CX)",False)
    levels('HARVEST','harvest',"game.player.reload=1e9;for(let i=0;i<4;i++)hurt(addEnemy('normal',CX+100,CY+i*20),9);go(90)","ground.goal")
    chk('quicksand: normal speed off the ground',ev("(()=>{quiet(['sand',3]);game.player.reload=1e9;const e=addEnemy('normal',CX+700,CY),x=e.x;go(30);return Math.abs(x-e.x-55)<1})()"))
    # ---- rarity and luck ----
    n=ev("""(()=>{const many=(own,wave)=>{const c=[0,0,0,0];for(let i=0;i<8000;i++){quiet(...own);game.wave=wave;const k=rollCard('twin');if(k.to-k.from!==k.rarity||k.to>3)throw k;c[k.rarity]++}return c.map(x=>x/80)};
      return [many([],0),many([],8),many([['twin',1]],0),many([['twin',2]],8)]})()""")
    chk('rarity: about 75, 21, 4 at first',abs(n[0][1]-75)<2.5 and abs(n[0][2]-21)<2.5 and abs(n[0][3]-4)<1.2,n[0]); chk('rarity: a little better later',n[1][2]>n[0][2]+3 and n[1][3]>n[0][3]+2 and n[1][1]>50,n[1])
    chk('level 1 never shows CROWN, level 2 is always COMMON',n[2][3]==0 and n[2][2]>15 and n[3][1]==100,n[2:])
    n=ev("""(()=>{let bad=0,full=0;for(let i=0;i<6000;i++){const own=Object.keys(UPGRADES).sort(()=>Math.random()-.5).slice(0,Math.floor(Math.random()*6)).map(u=>[u,1+Math.floor(Math.random()*3)]);quiet(...own);const room=own.length<CFG.places;if(!room)full++;
      const left=room?12-own.filter(u=>u[1]===3).length:own.filter(u=>u[1]<3).length;if(!left)continue;offerUpgrades();const o=game.offer;
      if(o.length!==Math.min(3,left)||new Set(o.map(c=>c.id)).size!==o.length||o.some(c=>c.from!==(game.has[c.id]||0)||c.to<=c.from||c.to>3||c.rarity!==c.to-c.from||(!room&&!c.from)))bad++}return [bad,full]})()"""); chk('6000 offers: different, each gives something, only owned ones once 5 are full',n[0]==0 and n[1]>500,n)
    n=ev("Array.from({length:300},()=>{newGame('play');for(let i=0;i<25;i++){if(!canCome().length)break;offerUpgrades();pickUpgrade(Math.floor(Math.random()*game.offer.length))}return [Object.keys(game.has).length,Object.values(game.has).every(l=>l==3)]})"); chk('300 runs: always 5 different upgrades at most, and all reach level 3 in the end',all(x==[5,True] for x in n) and ev("CFG.places")==5)
    n=ev("(()=>{const c={};for(let i=0;i<12000;i++){quiet('roots');offerUpgrades();for(const k of game.offer)c[k.id]=(c[k.id]||0)+1}const rest=Object.keys(UPGRADES).filter(u=>!['quake','twin'].includes(u));const avg=rest.reduce((a,u)=>a+c[u],0)/rest.length;return [c.quake/avg,c.twin/avg,c.quake/12000]})()")
    chk('a card that completes a combo is about twice as likely, never sure',all(1.7<x<2.3 for x in n[:2]) and n[2]<.7,n)
    chk('picking a card gives its level, at once',ev("(()=>{quiet(['twin',1]);cards(['twin',3],['roots',2]);pickUpgrade(0);const a=game.has.twin;cards(['roots',2]);pickUpgrade(0);return [a,game.has.roots]})()")==[3,2])
    # ---- the 12 combos: on as soon as both are owned, at any level, and never before ----
    chk('12 combos, every upgrade in exactly two',ev("Object.keys(COMBOS).length==12&&Object.keys(UPGRADES).every(u=>Object.values(COMBOS).filter(c=>c.of.includes(u)).length==2)"))
    chk('on with both, off with one',ev("Object.keys(COMBOS).every(id=>{const [a,b]=COMBOS[id].of;return [1,2,3].every(l=>active(id,{[a]:l,[b]:4-l}))&&!active(id,{[a]:3})&&!active(id,{[b]:3})})"))
    def combo(id,scene,js,good):   # the same scene with the combo and with its two upgrades but the combo switched off
        out=[]
        for off in (True,False):
            ev(f"window.kept=COMBOS.{id}.of;quiet(...pair('{id}'));"+(f"COMBOS.{id}.of=['off','off'];" if off else ''))
            ev(f"(()=>{{game.player.safe=99;{scene}}})()"); out.append(ev(js)); time.sleep(.02)
            if not off: ev("draw()"); pg.screenshot(path=S+f'combo_{id}.png')
            ev(f"COMBOS.{id}.of=kept")
        chk('combo '+id,good(*out),out)
    still="game.player.reload=1e9;"
    combo('tremor',still+row+"go(40)",hurtAll,lambda a,b:a==0 and b==12)
    chk('tremor: once per planting, with a cooldown',ev("(()=>{quiet(...pair('tremor'));game.player.safe=99;game.player.reload=1e9;let n=0,b=null;const seen=s=>{for(let i=0;i<s*90;i++){update(1/90);const t=game.blasts.find(x=>x.kind=='tremor');if(t&&t!==b){n++;b=t}}return n};const o=[seen(4)];for(let k=0;k<6;k++){held.add(k%2?'KeyA':'KeyD');seen(.15);held.clear();seen(.6)}o.push(n);return o})()") in ([1,2],[1,3]))
    combo('fourWinds',row+"go(60)","game.enemies.filter(e=>e.hp<99).length",lambda a,b:a>=2 and b>=4 and b>a)
    chk('four winds: only while standing',ev("(()=>{quiet(...pair('fourWinds'));const a=gunNow().targets;go(60);return [a,gunNow().targets]})()")==[2,4])
    combo('wildfire',still+"hurt(addEnemy('normal',CX+150,CY),9);go(3)","game.fires.length",lambda a,b:a==0 and b==1)
    combo('slowBurn',still+"const e=addEnemy('heavy',CX+100,CY);e.speed=0;e.hp=e.hpMax=99;e.ringed=true;game.fires.push({x:e.x,y:e.y,life:.3,full:1,radius:30});go(300)","99-game.enemies[0].hp",lambda a,b:a==1 and 5<=b<=8)
    combo('fury',still+"game.player.safe=0;big(400);addEnemy('normal',CX+20,CY).hp=99;go(20)","gunNow().rate*CFG.gun.delay",lambda a,b:a<1.3 and b==2)
    chk('fury: 3 seconds',ev("(()=>{quiet(...pair('fury'));game.player.reload=1e9;addEnemy('normal',CX+20,CY).hp=99;go(1);game.enemies=[];game.player.safe=99;game.freeze=0;go(255);const a=game.player.fury>0;go(25);return a&&game.player.fury===0})()"))
    combo('secondLife',still+"big(120);hurt(addEnemy('heavy',CX+200,CY),9);go(60)","ground.goal",lambda a,b:a==140 and b==180)
    combo('borderland',still+"hurt(addEnemy('heavy',CX+rimAt(0)+40,CY),9);hurt(addEnemy('heavy',CX+60,CY),9);go(90)","ground.goal",lambda a,b:a==280 and b==300)
    combo('longArm',"game.player.x=CX+230;const e=addEnemy('heavy',game.player.x+470,CY);e.speed=0;e.hp=e.hpMax=99;go(60)","99-game.enemies[0].hp",lambda a,b:a==0 and b>0)
    combo('stuck',still+"addEnemy('normal',CX+rimAt(0)+10,CY).hp=99;go(60)","game.enemies[0].x-CX",lambda a,b:b>a+50)
    chk('stuck: short, once per enemy',ev("(()=>{quiet(...pair('stuck'));game.player.reload=1e9;game.player.safe=99;const e=addEnemy('normal',CX+rimAt(0)+5,CY);e.hp=99;go(20);const a=e.frozen;go(160);const b=e.frozen;e.x=CX+400;go(120);return a>0&&b===0&&e.frozen===0})()"))
    chk('stuck: a frozen enemy cannot hurt you, and shatters when killed',ev("(()=>{quiet(...pair('stuck'));game.player.reload=1e9;const e=addEnemy('normal',CX+10,CY);e.frozen=.5;e.ringed=true;const o=addEnemy('heavy',CX+120,CY);o.ringed=true;go(9);const g=ground.goal;hurt(e,9);return [g,o.hp,game.blasts.some(b=>b.kind=='shatter')]})()")==[260,8,True])
    chk('rising land: overflow waves come twice as often on the new land',ev("[390,460].map(g=>{quiet(...pair('rising'));big(g);ground.goal=g>400?g:400;hurt(addEnemy('normal',CX+100,CY),9);return game.pulseIn})")==[1,.5])
    combo('minefield',still+"const e=addEnemy('heavy',CX+225,CY);e.speed=0;e.hp=99;hurt(addEnemy('normal',CX,CY+20),9);go(4)","99-game.enemies[0].hp",lambda a,b:a==0 and b==2)
    combo('rising',still+"for(let i=0;i<200;i++)feedGround(i,4);go(200)","ground.goal",lambda a,b:a==400 and b==540)
    chk('rising land still fits the screen',ev("(()=>{quiet(...pair('rising'));big(540);game.player.safe=99;let m=0,w=0;for(let i=0;i<4000;i++){if(i%9==0)feedGround(Math.random()*TAU);ground.goal=540;update(1/90);for(let k=0;k<N;k++){const a=k/N*TAU;m=Math.max(m,Math.abs(Math.sin(a)*ground.rim[k]));w=Math.max(w,Math.abs(Math.cos(a)*ground.rim[k]))}}return [m<=CY-10,w<800,m,w]})()")[:2]==[True,True])
    combo('splinter',"for(const [d,a] of [[130,0],[250,.25],[250,-.25]]){const e=addEnemy('heavy',CX+d*Math.cos(a),CY+d*Math.sin(a));e.speed=0;e.push=0;e.hp=e.hpMax=99}go(20)",hurtAll,lambda a,b:b>a)
    chk('splinter: two pieces per shot, pieces never split',ev("(()=>{quiet(...pair('splinter'));game.player.safe=99;const e=addEnemy('heavy',CX+100,CY);e.speed=0;e.hp=1e6;for(let i=0;i<40;i++)addEnemy('normal',CX+140+i%8*30,CY-100+Math.floor(i/8)*50).hp=1e6;let m=0;for(let i=0;i<400;i++){update(1/90);m=Math.max(m,game.shots.filter(s=>s.piece).length)}return m})()") in range(2,13))
    n=ev("""(()=>{quiet(...Object.keys(UPGRADES).map(u=>[u,3]));big(540);game.player.safe=1e9;let most={shots:0,fires:0,blasts:0,pulses:0};for(let i=0;i<150;i++)addEnemy(['normal','fast','heavy'][i%3],CX+Math.cos(i)*(100+i*3),CY+Math.sin(i)*(100+i*3));
      for(let i=0;i<1200;i++){update(1/90);for(const k in most)most[k]=Math.max(most[k],game[k].length)}return [game.enemies.length,game.shots.length+game.blasts.length+game.pulses.length+game.sparks.length+game.fires.filter(f=>f.wild).length,most]})()""")
    chk('a crowd of 150 with everything: every chain ends',n[0]==0 and n[1]==0 and n[2]['pulses']<=1,n)
    # ---- crowned combos: only with both at level 3, and each one does something new ----
    chk('crowned: only with both at level 3',ev("Object.keys(COMBOS).every(id=>{const [a,b]=COMBOS[id].of;return crowned(id,{[a]:3,[b]:3})&&!crowned(id,{[a]:3,[b]:2})&&!crowned(id,{[a]:2,[b]:3})&&!crowned(id,{[a]:3})&&COMBOS[id].crown.length<=38})"))
    def crown(id,scene,js,good):   # the same scene with one upgrade at level 2 and with both at level 3
        out=[]
        for l in (2,3):
            ev(f"quiet(...COMBOS.{id}.of.map((u,i)=>[u,i?{l}:3]));(()=>{{game.player.safe=99;{scene}}})()"); out.append(ev(js)); time.sleep(.02)
            if l==3: ev("draw()"); pg.screenshot(path=S+f'crown_{id}.png')
        chk('crowned '+id,good(*out),out)
    far="const e=addEnemy('heavy',CX+600,CY);e.speed=0;e.push=0;e.hp=e.hpMax=99;"
    crown('tremor',still+"window.kinds=[];"+far+"for(let i=0;i<140;i++){update(1/90);for(const b of game.blasts)if(!kinds.includes(b.kind))kinds.push(b.kind)}","[kinds.join(),99-game.enemies[0].hp]",lambda a,b:a==['tremor',0] and b==['tremor,echo',10])
    crown('fourWinds',"const e=addEnemy('heavy',CX+240,CY);e.speed=0;e.push=0;e.hp=e.hpMax=1e6;go(45)","new Set(game.shots.map(s=>Math.round(Math.atan2(s.vy,s.vx)*10))).size",lambda a,b:a<=1 and b>=8)
    crown('wildfire',still+"for(let i=0;i<5;i++){const e=addEnemy('heavy',CX+150+i*110,CY-200);e.speed=0;e.hp=e.hpMax=99}game.fires.push({x:CX+150,y:CY-200,life:.2,full:1,radius:20,wild:true});go(60)","game.enemies.filter(e=>e.hp<99).length",lambda a,b:a==1 and 3<=b<=4)
    crown('slowBurn',still+"const o=addEnemy('heavy',CX+420,CY);o.speed=0;o.hp=99;const e=addEnemy('heavy',CX+320,CY);e.speed=0;e.ringed=o.ringed=true;e.alight=1;e.burnIn=9;hurt(e,99);go(4)","99-game.enemies[0].hp",lambda a,b:a==0 and b>2)
    crown('fury',"game.player.safe=0;for(let i=0;i<8;i++){const a=i/8*TAU,e=addEnemy('heavy',CX+Math.cos(a)*560,CY+Math.sin(a)*560);e.speed=0;e.hp=e.hpMax=99}game.player.reload=1e9;addEnemy('normal',CX+20,CY).hp=99;go(60)","game.enemies.filter(e=>e.type=='heavy'&&e.hp<99).length",lambda a,b:a==0 and b>=4)
    crown('borderland',still+"const o=addEnemy('heavy',CX+rimAt(0)+250,CY);o.speed=0;o.push=0;o.hp=99;hurt(addEnemy('heavy',CX+rimAt(0)+20,CY),99);go(30)","99-game.enemies[0].hp",lambda a,b:a==0 and b>4)
    chk('borderland: no shard from a kill in the middle',ev("(()=>{quiet(...pair('borderland',3));game.player.reload=1e9;addEnemy('heavy',CX+300,CY);hurt(addEnemy('normal',CX+60,CY),9);return game.shots.length})()")==0)
    crown('longArm',"game.player.x=CX+230;const e=addEnemy('heavy',game.player.x+300,CY);e.speed=0;e.push=0;e.hp=e.hpMax=999;update(1/90);game.player.reload=1e9;go(100)","(999-game.enemies[0].hp)/gunNow().damage",lambda a,b:a==1 and b==2)
    crown('stuck',still+"const o=addEnemy('heavy',CX+200,CY);o.ringed=true;o.hp=99;const e=addEnemy('normal',CX+120,CY);e.ringed=true;e.frozen=1;hurt(e,9);go(9)","game.enemies[0].frozen>.5",lambda a,b:(a,b)==(False,True))
    crown('minefield',still+"hurt(addEnemy('normal',CX+150,CY),9);go(60)","game.mines.length",lambda a,b:a==0 and b==1)
    chk('minefield: a mine waits, then goes off under an enemy, and there are never too many',ev("(()=>{quiet(...pair('minefield',3));game.player.safe=99;game.player.reload=1e9;hurt(addEnemy('normal',CX+150,CY),9);const e=addEnemy('heavy',CX+150,CY);e.speed=0;e.hp=99;go(20);const a=e.hp;go(60);const o=[a,game.mines.length,e.hp<99];for(let i=0;i<60;i++)hurt(addEnemy('normal',CX+i*3,CY),999);o.push(game.mines.length);return o})()")==[99,0,True,16])
    crown('rising',still+"big(500);const e=addEnemy('heavy',CX+rimAt(0)*.9,CY);e.speed=0;e.push=0;e.hp=99;const o=addEnemy('heavy',CX+rimAt(0)*.5,CY);o.speed=0;o.push=0;o.hp=99;go(60)","game.enemies.map(e=>e.hp<99).join()",lambda a,b:a=='false,false' and b=='true,false')
    crown('splinter',"for(const d of [120,190,260,330])for(const a of [-.5,-.25,0,.25,.5]){const e=addEnemy('heavy',CX+d*Math.cos(a),CY+d*Math.sin(a));e.speed=0;e.push=0;e.hp=e.hpMax=99}window.m=0;for(let i=0;i<30;i++){update(1/90);m=Math.max(m,...game.shots.map(s=>s.piece||0))}","m",lambda a,b:a==1 and b==2)
    lose="ground.goal=60;ground.size=60;shapeGround(0);game.player.safe=0;game.player.reload=1e9;addEnemy('normal',game.player.x+20,CY).hp=99;for(let i=0;i<30&&game.state=='play';i++)update(1/90)"
    ev("quiet(...pair('secondLife',3));"+lose+";go(40)"); t=ev(say); pg.wait_for_timeout(60); pg.screenshot(path=S+'crown_secondLife.png')
    chk('crowned secondLife: survives losing everything, once',ev("[game.state,game.reborn,ground.goal>=200]")==['play',True,True] and 'YOU LIVE AGAIN' in t,t); ev("game.enemies=[];"+lose); chk('the second time is the end',ev("game.state")=='over')
    ev("quiet(['last',3],['harvest',2]);"+lose); chk('not crowned: no second life',ev("game.state")=='over')
    ev("quiet(...pair('secondLife',3));game.reborn=true;pauseGame()"); chk('pause says when it is used up','Your second life is used up.' in ev(say)); ev("newGame('play')"); chk('a new run has it again',ev("game.reborn")==False)
    # the big moment
    ev("quiet(['quake',3],['roots',2]);cards(['roots',3]);pickUpgrade(0);game.queue.forEach(q=>q.at+=99)"); time.sleep(.6); pg.screenshot(path=S+'13_crowned.png'); t=ev(say)
    chk('crowning has its own, longer moment','TREMOR CROWNED' in t and 'A second, wider shake follows.' in t and not ev(clash) and ev("CFG.crowned.time>CFG.momentTime"),t); time.sleep(2.7); chk('and then it is gone',ev("game.moments.length")==0)
    ev("quiet(['quake',3],'twin');cards(['roots',3]);pickUpgrade(0)"); chk('one card can complete and crown: the crown comes first, each combo once',ev("game.moments.map(m=>[m.id,!!m.crowned])")==[['tremor',True],['fourWinds',False]])
    chk('every moment fits the screen',ev("""Object.keys(COMBOS).flatMap(id=>[{id,time:1},{id,time:1,crowned:true}]).every(m=>{quiet();game.moments=[m];return CLASH.length==0})""".replace('CLASH',clash)))
    chk('a chain of explosions keeps only what can be seen',ev("(()=>{quiet(...pair('minefield',3));for(let i=0;i<400;i++)addEnemy('normal',CX+i%20*12-120,CY+Math.floor(i/20)*12-120).hp=1;hurt(game.enemies[0],9);const n=game.blasts.length;go(1);return [n>200,game.blasts.length<=72,game.bits.length<=502]})()")==[True,True,True])
    # ---- the moment a combo starts ----
    ev("quiet('quake','twin');cards(['roots',1]);pickUpgrade(0);game.queue.forEach(q=>q.at+=99)"); time.sleep(.5); pg.screenshot(path=S+'13_moment.png'); t0=ev("game.time"); a=ev(say); time.sleep(.2)
    chk('a new combo shows its name, the game goes on','TREMOR' in a and ev("game.time")>t0 and ev("game.state")=='play' and not ev(clash),a); time.sleep(1.9); b1=ev(say)
    chk('two at once: one after the other',ev("game.moments.length")==1 and 'FOUR WINDS' in b1 and 'TREMOR' not in b1,b1); time.sleep(2.2); chk('then it is gone',ev("game.moments.length")==0 and 'FOUR WINDS' not in ev(say))
    ev("quiet('quake','roots');cards(['roots',2]);pickUpgrade(0)"); chk('a level up of an active combo does not show it again',ev("game.moments.length")==0)
    ev("quiet('quake',['trail',1]);cards(['harvest',1],['ring',2],['roots',3])"); a=ev(say); pg.wait_for_timeout(80); pg.screenshot(path=S+'14_rarities.png')
    chk('cards: rarity, level and combo',all(x in a for x in('COMMON','RARE','CROWN','NEW   LV 1','NEW   LV 3','COMBO WITH YOUR FIRE TRAIL','SLOW BURN','COMBO WITH YOUR QUAKE','TREMOR','COMBO WITH','LAST STAND','OVERFLOW','3 PLACES LEFT')) and not ev(clash),a)
    ev("quiet(['twin',1]);cards(['twin',2])"); chk('cards: level change',"LV 1 > 2" in ev(say))
    # ---- balance: simulated players through the real update() ----
    # lag = how late they react. idle never moves. stops = plays wave 1 well, then never moves again.
    ev(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'players.js')).read()+";window.simGame=simGame;window.FIVES=[['trail','burst','ring','sand','last'],['twin','pierce','walker','overflow','harvest'],['twin','roots','quake','last','harvest'],['walker','pierce','twin','roots','quake']];0")   # the strongest whole builds: 4 crowned combos each
    r=ev("""()=>{const run=o=>{const g=simGame(o);return [g.won?'won':g.state,g.wave,g.time]};
    const many=(n,o)=>Array.from({length:n},()=>run(o)),out={idle:many(20,{lag:99}),stops:[]};
    for(const id in UPGRADES)out.stops.push(...many(6,{first:id,stop:true}));
    out.owns=[];for(const id in COMBOS)out.owns.push(...many(4,{lag:99,start:Object.fromEntries(pair(id,3))}));for(const five of FIVES)out.owns.push(...many(5,{lag:99,start:Object.fromEntries(five.map(u=>[u,3]))}));out.owns.push(...many(6,{lag:99,all:3}),...many(6,{lag:99,all:1}));out.good=many(16,{});out.slow=many(16,{lag:.45});return out}""")
    for k,v in r.items(): print(k,'wins',sum(x[0]=='won' for x in v),'of',len(v),'| lost in wave',sorted(x[1] for x in v if x[0]!='won'))
    chk('never moving always loses, in wave 1 or 2',all(x[0]=='over' and x[1]<3 for x in r['idle']),max(x[2] for x in r['idle']))
    chk('never moving loses before clearing wave 5, whatever he owns',all(x[0]=='over' for x in r['owns']))
    chk('playing wave 1 then never moving loses',sum(x[0]=='won' for x in r['stops'])<=2)   # 4 of 600 won in a big sample
    wins=[x[2] for k in('good','slow') for x in r[k] if x[0]=='won']
    chk('a win takes about 3 minutes',wins and 150<sorted(wins)[len(wins)//2]<200 and max(wins)<480,wins)   # HARVEST lets a weak gun live long, so a few take more
    chk('a good player can win',sum(x[0]=='won' for x in r['good'])>=5)   # about 65 of 100: these players pick at random
    e=ev("FIVES.flatMap(f=>Array.from({length:3},()=>simGame({on:true,start:Object.fromEntries(f.map(u=>[u,3]))}))).map(g=>[g.state,g.wave,g.most,g.crowns])"); w=sorted(x[1] for x in e)
    chk('a finished build with 4 crowned combos still dies',all(x[0]=='over' and x[3]==4 for x in e) and 11<=w[6]<=19 and w[-1]<=23,(w,'most enemies',max(x[2] for x in e)))
    e=ev("Array.from({length:14},(_,i)=>simGame({on:true,pick:'builder',calm:i%2?180:0})).map(g=>[g.state,g.wave,Object.keys(g.has).length])"); w=sorted(x[1] for x in e)
    chk('a player who builds combos: always ends, middle around wave 12 to 15, never more than 5 upgrades',all(x[0]=='over' and x[2]<=5 for x in e) and 9<=w[7]<=17 and w[-1]<=22,w)
    # a player who keeps dodging rarely sees cracks
    seen=ev('''()=>[.15,.45].map(lag=>{let all=0,crack=0;for(let n=0;n<12;n++){newGame('play');held.clear();let think=0,i=0;
      while((game.state==='play'||game.state==='choose')&&i++<60000){if(game.state==='choose'){pickUpgrade(Math.floor(Math.random()*game.offer.length));continue}
        think-=1/60;if(think<=0){think=lag;held.clear();const p=game.player;let fx=0,fy=0;
          for(const e of game.enemies){const dx=p.x-e.x,dy=p.y-e.y,d=Math.hypot(dx,dy),q=300+e.radius;if(d<q){fx+=dx/d*(q-d);fy+=dy/d*(q-d)}}
          fx+=(CX-p.x)*.35;fy+=(CY-p.y)*.35;if(fx>12)held.add('KeyD');if(fx<-12)held.add('KeyA');if(fy>12)held.add('KeyS');if(fy<-12)held.add('KeyW')}
        update(1/120);update(1/120);all++;if(game.cracks.length)crack++}}held.clear();return Math.round(crack/all*1000)/10})''')
    chk('a dodging player rarely sees cracks (% of the time)',all(x<14 for x in seen),seen)
    # mid-game view + frame cost
    ev("quiet('twin','trail','ring','burst');startWave(4);ground.goal=380;game.player.safe=999;for(let i=0;i<1300;i++){held.clear();held.add(['KeyW','KeyD','KeyS','KeyA'][Math.floor(i/55)%4]);update(1/90)}held.clear()")
    pg.screenshot(path=S+'6_mid.png')
    # a late endless wave with everything on: real frames, and the cost of our own code
    slow=[]
    for f in range(4):   # the real worst case: 5 upgrades at level 3, 4 crowned combos, wave 15
      ev(f"quiet(...FIVES[{f}].map(u=>[u,3]))"); ev("startWave(14);ground.goal=380;game.player.safe=9999;const k=['KeyW','KeyD','KeyS','KeyA'];for(let i=0;i<1700;i++){held.clear();held.add(k[Math.floor(i/55)%4]);ground.goal=390;update(1/90)}held.clear()")
      pg.screenshot(path=S+f'6_late{f}.png')
      fps=ev("new Promise(ok=>{const t=[],k=['KeyW','KeyD','KeyS','KeyA'];let l=performance.now(),i=0;(function f(){const n=performance.now();t.push(n-l);l=n;held.clear();held.add(k[Math.floor(i++/30)%4]);game.player.safe=99;ground.goal=Math.max(390,ground.goal);t.length<200?requestAnimationFrame(f):(held.clear(),ok([game.enemies.length,200/t.reduce((a,b)=>a+b)*1000,t.sort((a,b)=>a-b)[190]]))})()})"); slow.append(fps); print('late wave, build',f,': enemies, frames per second, slow frame ms',[round(x) for x in fps])
    chk('late wave: smooth in real frames with every finished build, even without a graphics card',all(x[1]>50 and x[2]<34 for x in slow))
    ms=ev("(()=>{ground.goal=390;game.player.safe=99;const t=performance.now();for(let i=0;i<200;i++)update(1/180);return (performance.now()-t)/100})()"); chk('late wave: the rules take under 2 ms a frame',ms<2,round(ms,2))
    ms=ev("(()=>{const t=performance.now();for(let i=0;i<100&&game.state=='play';i++){update(1/90);draw()}return (performance.now()-t)/100})()"); print('js ms per frame',round(ms,2))
    for w,h in((1366,768),(1280,1024),(2560,1080)):
        pg.set_viewport_size({'width':w,'height':h}); time.sleep(.2)
        v=ev("[view.scale*W<=canvas.width+1,view.scale*H<=canvas.height+1,document.documentElement.scrollWidth<=innerWidth]"); chk(f'fits {w}x{h}',all(v))
    ev("newGame('ready')"); pg.set_viewport_size({'width':1280,'height':1024}); time.sleep(.2); pg.screenshot(path=S+'7_small.png')
    chk('no errors',not errs,errs)
    b.close()
print('ALL OK' if ok else 'FAILED')
