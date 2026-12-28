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
    ev("window.quiet=(...ups)=>{newGame('play');ground.size=260;shapeGround(0);game.queue=[{type:'normal',at:1e9}];for(const u of ups)game.has[u]=true};0")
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
    chk('10 upgrades, name and one short line',ev("Object.values(UPGRADES).length==10&&Object.values(UPGRADES).every(u=>u.name&&u.line.length<=52)"))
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
    chk('last stand: normal on big ground, rises evenly, never past its top',v[0]==1 and v[0]<v[1]<v[2]<v[3]<v[4]==v[5]==ev("CFG.lastStand.rate"),v)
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
    chk('all 10 at once: numbers multiply',ev("(()=>{quiet(...Object.keys(UPGRADES));const g=gunStats(game.has,true,45,true);return [g.damage,Math.round(g.rate*CFG.gun.delay*100)/100,g.targets]})()")==[6,4,2])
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
    chk('the loss starts gently and grows, cracks at the edge',k>=1 and abs(g-want)<1 and c and 10<260-g<16,(st,g,want))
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
        ev(f"newGame('ready');game.state='{st}';game.offer=['twin','ring','burst']"); pg.keyboard.press('p'); chk('P does nothing in '+st,ev("game.state")==st)
    # ---- wave bar: enemies left, not time ----
    ev("newGame('play');game.player.safe=1e9;game.player.reload=1e9;game.queue.forEach(q=>q.at+=1e9)")
    a=ev("waveLeft()"); time.sleep(.4); b1=ev("waveLeft()"); ev("addEnemy(game.queue.shift().type,CX+700,CY)"); c=ev("waveLeft()"); ev("hurt(game.enemies[0],99)"); time.sleep(.5); d=ev("waveLeft()")
    chk('bar: full, time and spawning do not move it, a kill does',a==b1==c==1 and abs(d-24/25)<1e-9 and abs(ev("game.bar")-d)<.01,(a,b1,c,d))
    # ---- numbers come from the game: change the setting, the screens follow ----
    ev("window.said=[];if(!window.fill0){window.fill0=ctx.fillText.bind(ctx);ctx.fillText=(t,x,y)=>{const m=ctx.measureText(t),w=m.width,l=ctx.textAlign=='left'?x:ctx.textAlign=='right'?x-w:x-w/2;said.push({t,l,r:l+w,a:y-m.actualBoundingBoxAscent,b:y+m.actualBoundingBoxDescent});fill0(t,x,y)}};0")
    # every text drawn in one frame, and the pairs that overlap or leave the screen
    clash="(()=>{said.length=0;draw();const o=[];said.forEach((p,i)=>{if(p.l<0||p.r>W||p.a<0||p.b>H)o.push(p.t);said.slice(i+1).forEach(q=>{if(p.l<q.r&&q.l<p.r&&p.a<q.b&&q.a<p.b)o.push(p.t+' x '+q.t)})});return o})()"
    say="(said.length=0,draw(),said.map(s=>s.t))"
    ev("quiet('twin','pierce','walker','ring');pauseGame()"); t=ev(say)
    chk('pause shows upgrades and numbers',all(x in t for x in('PAUSED','DAMAGE','2','2.4','4.8 near the edge','TARGETS','TWIN SHOT','PIERCE','EDGE WALKER','RING OF FIRE')) and ev("Object.keys(game.has).every(id=>said.some(s=>s.t==UPGRADES[id].line))"),t)
    chk('pause: no overlapping text',not ev(clash),ev(clash))
    ev("CFG.gun.damage=3;CFG.gun.delay=.2"); t=ev(say); ev("CFG.gun.damage=1;CFG.gun.delay=.42"); chk('pause numbers follow the settings','6' in t and '10 near the edge' in t)
    ev("resumeGame()"); t=ev(say); chk('play: no numbers, no upgrade names',set(t)=={'WAVE 1 OF 5','P  PAUSE'},t)
    chk('a mark for every upgrade',ev("Object.keys(UPGRADES).every(id=>MARKS[id])"))
    ev("quiet()"); chk('before and after only where a number changes',ev("Object.keys(UPGRADES).map(changeLine)")==['TARGETS 1 > 2','DAMAGE 1 > 2','','','SHOTS PER SECOND 2.4 > 4.8','','','UP TO 4.8 SHOTS PER SECOND','','DAMAGE 1 > 3'])
    for n in range(5,11):
        ev(f"quiet(...Object.keys(UPGRADES).slice(-{n}));ground.goal=120;pauseGame()"); chk(f'pause with {n}: no overlapping text, all listed',not ev(clash) and ev("Object.keys(game.has).every(id=>said.some(s=>s.t==UPGRADES[id].line))"),ev(clash))
    t=ev(say); chk('pause shows the values of this moment',all(x in t for x in('6 standing still','up to 4.8 on a tiny ground')) and ev("num(gunNow().rate)") in t,t[:12])
    pg.screenshot(path=S+'12_pause10.png')
    ev("quiet('roots','walker');game.player.x=CX+230;for(let i=0;i<60;i++)update(1/90);pauseGame()"); t=ev(say); chk('pause while rooted at the edge',all(x in t for x in('3','standing still now','4.8','near the edge now')) and not ev(clash),t[:9])
    for o in ("['twin','pierce','walker']","['trail','ring','burst']","['overflow','last','quake']","['last','roots']","['roots']"):
        ev(f"quiet();game.offer={o};game.state='choose';game.chooseTime=1"); chk('choice: no overlapping text, inside its card',not ev(clash) and ev("said.filter(s=>s.a>CARD.top&&s.b<CARD.top+CARD.h).every(s=>s.r-s.l<CARD.w-30)"),ev(clash))
    # the shown rate is the real one: count shots in simulated time
    ev("quiet('walker');game.player.safe=1e9;const e=addEnemy('heavy',CX+240,CY);e.speed=0;e.push=0;e.hp=1e9;window.n=0;const u=game.shots;for(let i=0,l=0;i<900;i++){const before=game.shots.length;game.player.reload<=1/90*gunStats(game.has,false).rate&&n++;update(1/90)}")
    chk('real shots per second match',abs(ev("n")/10-2.38)<.12,ev("n")/10)
    # ---- the choice ----
    ev("quiet();game.queue=[]"); chk('wave end stops for a choice',until("game.state=='choose'"))
    ev("held.clear()"); chk('3 different upgrades',ev("new Set(game.offer).size")==3)
    c=ev("[game.cursor,game.wave]"); pg.keyboard.press('1'); chk('ignores keys for the first moment',ev("game.state")=='choose')
    time.sleep(.6); t0=ev("game.time"); x0=ev("game.player.x"); pg.keyboard.press('d'); pg.screenshot(path=S+'10_choose.png'); time.sleep(.3)
    chk('game is stopped, arrows move the cursor',ev("game.time")==t0 and ev("game.player.x")==x0 and ev("game.cursor")==2)
    pg.keyboard.press('a'); want=ev("game.offer[game.cursor]"); pg.keyboard.press('Space')
    chk('SPACE picks the marked one, wave 2 starts',ev("game.has[%r]===true&&Object.keys(game.has).length==1&&game.state=='play'&&game.wave==1"%want))
    for i,key in ((0,'1'),(1,'2'),(2,'3')):
        ev("quiet();game.queue=[]"); until("game.state=='choose'"); time.sleep(.45); want=ev(f"game.offer[{i}]"); pg.keyboard.press(key)
        chk('key '+key+' picks',ev("game.state=='play'&&game.has[%r]===true"%want))
    # fewer left: fewer offered, and dead keys stay dead
    for own,left in ((8,2),(9,1)):
        ev(f"quiet(...Object.keys(UPGRADES).slice(0,{own}));game.wave=8;game.queue=[]"); until("game.state=='choose'"); time.sleep(.45); pg.screenshot(path=S+f'10_choose{left}.png')
        pg.keyboard.press(str(left+1)); chk(f'{left} left: offers {left}, key {left+1} does nothing',ev(f"game.offer.length=={left}&&game.state=='choose'") and not ev(clash))
        want=ev("game.offer[game.offer.length-1]"); pg.keyboard.press('d'); pg.keyboard.press('Space'); chk('picks the last one, next wave',ev(f"game.state=='play'&&game.wave==9&&Object.keys(game.has).length=={own+1}&&game.has['{want}']===true"))
    ev("quiet(...Object.keys(UPGRADES));game.wave=8;game.queue=[]"); chk('all 10 owned: no choice, straight on',until("game.wave==9") and ev("game.state=='play'&&game.queue.length>0"))
    # a whole game by keyboard: 4 choices, then the win screen, then a clean restart
    ev("quiet();game.queue=[]"); n=0
    while n<4 and until("game.state=='choose'"):
        chk(f'choice {n+1} offers only new ones',ev("game.offer.length==3&&game.offer.every(id=>!game.has[id])")); time.sleep(.45)
        pg.keyboard.press('2'); n+=1; ev("game.queue=[]")
    chk('4 choices then win',n==4 and until("game.state=='won'") and ev("game.wave")==4)
    chk('KEEP GOING is marked first',ev("game.cursor==0&&ENDINGS[0].name=='KEEP GOING'")); pg.keyboard.press('2'); pg.keyboard.press('Space'); chk('win: ignores keys for the first moment',ev("game.state")=='won')
    time.sleep(1.2); pg.screenshot(path=S+'11_win.png'); chk('win: no overlapping text',not ev(clash),ev(clash))
    pg.keyboard.press('w'); chk('win: up does nothing',ev("game.state")=='won')
    pg.keyboard.press('d'); chk('win: arrows move the mark',ev("game.cursor")==1); pg.screenshot(path=S+'11_win2.png'); pg.keyboard.press('Space')
    clean="game.state=='play'&&game.wave==0&&Object.keys(game.has).length==0&&ground.goal==260&&game.enemies.length+game.shots.length+game.fires.length+game.blasts.length+game.seeds.length+game.pulses.length==0&&game.queue.length==CFG.waves[0].normal&&game.player.x==CX&&game.tough.hp==1"
    chk('NEW RUN resets everything',ev(clean))
    for key in ('1','Space'):
        ev("quiet('twin','pierce','ring','burst');game.wave=4;game.queue=[]"); until("game.state=='won'"); time.sleep(1); pg.keyboard.press(key)
        chk(key+': KEEP GOING, normal ground, an upgrade',ev("game.state=='choose'&&ground.goal==260&&game.offer.length==3")); time.sleep(1); pg.screenshot(path=S+'11_after.png')
        pg.keyboard.press('1'); chk('then wave 6 with 5 upgrades',ev("game.state=='play'&&game.wave==5&&Object.keys(game.has).length==5&&Math.abs(ground.size-260)<5") and 'WAVE 6' in ev(say),ev("ground.size"))
    ev("quiet('twin');game.wave=4;game.queue=[]"); until("game.state=='won'"); time.sleep(1); pg.keyboard.press('2'); chk('key 2 is NEW RUN',ev(clean))
    # ---- endless waves ----
    chk('waves 1 to 5 as they were',ev("JSON.stringify(CFG.waves)")=='[{"seconds":26,"normal":25},{"seconds":28,"normal":34,"fast":12},{"seconds":29,"normal":42,"fast":22,"heavy":8},{"seconds":30,"normal":80,"fast":60,"heavy":20},{"seconds":32,"normal":130,"fast":115,"heavy":44}]' and ev("[0,1,2,3,4].every(n=>waveSpec(n).hp==1&&waveSpec(n).speed==1)"))
    chk('every later wave is harder, none is ever easier',ev("(()=>{for(let n=5;n<60;n++){const a=waveSpec(n-1),b=waveSpec(n);if(!(b.hp>a.hp*1.2&&b.speed>=a.speed&&b.normal>=a.normal&&b.fast>=a.fast&&b.heavy>=a.heavy))return false}return true})()"),ev("[5,6,9].map(n=>JSON.stringify(waveSpec(n)))"))
    chk('tougher enemies: health and speed really used, core starts full',ev("(()=>{quiet();startWave(7);const h=addEnemy('heavy',0,0),w=waveSpec(7);return h.hp>=Math.floor(9*w.hp)&&h.hp<=9*w.hp+1&&h.hpMax==h.hp&&Math.abs(h.speed-95*w.speed)<1e-9})()"))
    chk('ring still takes half of a tougher enemy',ev("(()=>{quiet('ring');game.player.reload=1e9;game.tough={hp:4,speed:1};const e=addEnemy('heavy',CX+200,CY);update(1/90);return e.hp==e.hpMax/2})()"))
    ev("quiet();game.wave=2"); a=ev(say); ev("game.wave=6"); chk('top text',"WAVE 3 OF 5" in a and "WAVE 7" in ev(say))
    ev("quiet();game.wave=11;ground.goal=50;game.player.reload=1e9;addEnemy('normal',CX+60,CY)"); until("game.state=='over'"); time.sleep(1); pg.screenshot(path=S+'5_over12.png')
    chk('game over shows the wave, no overlap','WAVE 12' in ev(say) and not ev(clash),ev(clash))
    ev("quiet('ring','trail','twin');game.wave=3;ground.goal=50;game.player.reload=1e9;addEnemy('normal',CX+60,CY)"); until("game.state=='over'"); pg.keyboard.press('Space')
    chk('SPACE after a loss resets everything',ev("game.state=='play'&&game.wave==0&&Object.keys(game.has).length==0&&ground.goal==260"))
    # ---- balance: simulated players through the real update() ----
    # lag = how late they react. idle never moves. stops = plays wave 1 well, then never moves again.
    ev(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'players.js')).read()+";window.simGame=simGame;0")
    r=ev("""()=>{const run=o=>{const g=simGame(o);return [g.won?'won':g.state,g.wave,g.time]};
    const many=(n,o)=>Array.from({length:n},()=>run(o)),out={idle:many(20,{lag:99}),stops:[]};
    for(const id in UPGRADES)out.stops.push(...many(6,{first:id,stop:true}));
    out.good=many(16,{});out.slow=many(16,{lag:.45});return out}""")
    for k,v in r.items(): print(k,'wins',sum(x[0]=='won' for x in v),'of',len(v),'| lost in wave',sorted(x[1] for x in v if x[0]!='won'))
    chk('never moving always loses, in wave 1 or 2',all(x[0]=='over' and x[1]<3 for x in r['idle']),max(x[2] for x in r['idle']))
    chk('playing wave 1 then never moving loses',sum(x[0]=='won' for x in r['stops'])<=2)   # 4 of 600 won in a big sample
    wins=[x[2] for k in('good','slow') for x in r[k] if x[0]=='won']
    chk('a win takes about 3 minutes',wins and all(150<x<200 for x in wins),wins)
    chk('a good player can win',sum(x[0]=='won' for x in r['good'])>=5)   # about 65 of 100: these players pick at random
    e=ev("Array.from({length:10},()=>simGame({on:true,all:true})).map(g=>[g.state,g.wave,g.most])"); w=sorted(x[1] for x in e)
    chk('endless always ends, even with all 10 from the start',all(x[0]=='over' for x in e) and 9<=w[5]<=13,(w,'most enemies',max(x[2] for x in e)))
    # a player who keeps dodging rarely sees cracks
    seen=ev('''()=>[.15,.45].map(lag=>{let all=0,crack=0;for(let n=0;n<12;n++){newGame('play');held.clear();let think=0,i=0;
      while((game.state==='play'||game.state==='choose')&&i++<60000){if(game.state==='choose'){pickUpgrade(Math.floor(Math.random()*3));continue}
        think-=1/60;if(think<=0){think=lag;held.clear();const p=game.player;let fx=0,fy=0;
          for(const e of game.enemies){const dx=p.x-e.x,dy=p.y-e.y,d=Math.hypot(dx,dy),q=300+e.radius;if(d<q){fx+=dx/d*(q-d);fy+=dy/d*(q-d)}}
          fx+=(CX-p.x)*.35;fy+=(CY-p.y)*.35;if(fx>12)held.add('KeyD');if(fx<-12)held.add('KeyA');if(fy>12)held.add('KeyS');if(fy<-12)held.add('KeyW')}
        update(1/120);update(1/120);all++;if(game.cracks.length)crack++}}held.clear();return Math.round(crack/all*1000)/10})''')
    chk('a dodging player rarely sees cracks (% of the time)',all(x<8 for x in seen),seen)
    # mid-game view + frame cost
    ev("quiet('twin','trail','ring','burst');startWave(4);ground.goal=380;game.player.safe=999;for(let i=0;i<1300;i++){held.clear();held.add(['KeyW','KeyD','KeyS','KeyA'][Math.floor(i/55)%4]);update(1/90)}held.clear()")
    pg.screenshot(path=S+'6_mid.png')
    # a late endless wave with everything on: real frames, and the cost of our own code
    ev("quiet(...Object.keys(UPGRADES));startWave(9);ground.goal=380;game.player.safe=9999;const k=['KeyW','KeyD','KeyS','KeyA'];for(let i=0;i<2000;i++){held.clear();held.add(k[Math.floor(i/55)%4]);ground.goal=390;update(1/90)}held.clear()")
    pg.screenshot(path=S+'6_late.png')
    fps=ev("new Promise(ok=>{const t=[];let l=performance.now();(function f(){const n=performance.now();t.push(n-l);l=n;game.player.safe=99;ground.goal=390;t.length<150?requestAnimationFrame(f):ok([game.enemies.length,150/t.reduce((a,b)=>a+b)*1000,t.sort((a,b)=>a-b)[142]])})()})"); print('late wave: enemies, frames per second, slow frame ms',[round(x) for x in fps])
    chk('late wave: smooth in real frames, even without a graphics card',fps[1]>50 and fps[2]<34)
    ms=ev("(()=>{ground.goal=390;game.player.safe=99;const t=performance.now();for(let i=0;i<200;i++)update(1/180);return (performance.now()-t)/100})()"); chk('late wave: the rules take under 2 ms a frame',ms<2,round(ms,2))
    ms=ev("(()=>{const t=performance.now();for(let i=0;i<100&&game.state=='play';i++){update(1/90);draw()}return (performance.now()-t)/100})()"); print('js ms per frame',round(ms,2))
    for w,h in((1366,768),(1280,1024),(2560,1080)):
        pg.set_viewport_size({'width':w,'height':h}); time.sleep(.2)
        v=ev("[view.scale*W<=canvas.width+1,view.scale*H<=canvas.height+1,document.documentElement.scrollWidth<=innerWidth]"); chk(f'fits {w}x{h}',all(v))
    ev("newGame('ready')"); pg.set_viewport_size({'width':1280,'height':1024}); time.sleep(.2); pg.screenshot(path=S+'7_small.png')
    chk('no errors',not errs,errs)
    b.close()
print('ALL OK' if ok else 'FAILED')
