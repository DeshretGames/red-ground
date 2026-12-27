"""Real-browser test. Run: python3 -m http.server 8123, then python3 tools/test.py http://localhost:8123/ [screenshot folder]"""
import sys,time,tempfile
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
    ev("window.quiet=(...ups)=>{newGame('play');ground.size=260;game.queue=[{type:'normal',at:1e9}];for(const u of ups)game.has[u]=true};0")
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
    chk('6 upgrades, name and one short line',ev("Object.values(UPGRADES).length==6&&Object.values(UPGRADES).every(u=>u.name&&u.line.length<=52)"))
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
    chk('walker does nothing in the middle',ev("quiet('walker'),addEnemy('normal',CX+250,CY),update(1/90),game.player.quick")==False)
    # staying on one spot dries the ground, moving does not
    ev("quiet();game.player.safe=99;game.player.reload=1e9;addEnemy('heavy',CX+500,CY)"); time.sleep(2.6); pg.screenshot(path=S+'9_dry.png')
    chk('standing still dries the ground',ev("ground.goal")<250,ev("ground.goal"))
    ev("quiet();game.player.safe=99;game.player.reload=1e9;addEnemy('heavy',CX+500,CY)")
    for k in 'adadad': pg.keyboard.down(k); time.sleep(.42); pg.keyboard.up(k)
    chk('moving keeps it',ev("ground.goal")==260,ev("ground.goal"))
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
    # a whole game by keyboard: 4 choices, then the win screen, then a clean restart
    ev("quiet();game.queue=[]"); n=0
    while n<4 and until("game.state=='choose'"):
        chk(f'choice {n+1} offers only new ones',ev("game.offer.length==3&&game.offer.every(id=>!game.has[id])")); time.sleep(.45)
        pg.keyboard.press('2'); n+=1; ev("game.queue=[]")
    chk('4 choices then win',n==4 and until("game.state=='won'") and ev("game.wave")==4)
    time.sleep(1.2); pg.screenshot(path=S+'11_win.png')
    pg.keyboard.press('w'); chk('other keys keep the win screen',ev("game.state")=='won')
    pg.keyboard.press('Space')
    chk('SPACE after a win resets everything',ev("game.state=='play'&&game.wave==0&&Object.keys(game.has).length==0&&ground.goal==260&&game.enemies.length+game.shots.length+game.fires.length+game.blasts.length+game.seeds.length==0&&game.queue.length==CFG.waves[0].normal&&game.player.x==CX"))
    ev("quiet('ring','trail','twin');game.wave=3;ground.goal=50;game.player.reload=1e9;addEnemy('normal',CX+60,CY)"); until("game.state=='over'"); pg.keyboard.press('Space')
    chk('SPACE after a loss resets everything',ev("game.state=='play'&&game.wave==0&&Object.keys(game.has).length==0&&ground.goal==260"))
    # ---- balance: simulated players through the real update() ----
    # lag = how late they react. idle never moves. stops = plays wave 1 well, then never moves again.
    r=ev("""()=>{const run=(lag,first,stop)=>{newGame('play');held.clear();let think=0,i=0;
      while((game.state==='play'||game.state==='choose')&&i++<60000){
        if(game.state==='choose'){const k=game.offer.indexOf(first);pickUpgrade(k<0?Math.floor(Math.random()*3):k);think=0;continue}
        if(stop&&game.wave>0){lag=99;held.clear()}
        think-=1/60;if(lag<9&&think<=0){think=lag;held.clear();const p=game.player;let fx=0,fy=0;
          for(const e of game.enemies){const dx=p.x-e.x,dy=p.y-e.y,d=Math.hypot(dx,dy),q=300+e.radius;if(d<q){fx+=dx/d*(q-d);fy+=dy/d*(q-d)}}
          fx+=(CX-p.x)*.35;fy+=(CY-p.y)*.35;if(fx>12)held.add('KeyD');if(fx<-12)held.add('KeyA');if(fy>12)held.add('KeyS');if(fy<-12)held.add('KeyW')}
        update(1/120);update(1/120)}
      held.clear();return [game.state,game.wave+1,Math.round(game.time)]};
    const many=(n,f)=>Array.from({length:n},f),out={idle:many(20,()=>run(99)),stops:[]};
    for(const id in UPGRADES)out.stops.push(...many(6,()=>run(.15,id,true)));
    out.good=many(16,()=>run(.15));out.slow=many(16,()=>run(.45));return out}""")
    for k,v in r.items(): print(k,'wins',sum(x[0]=='won' for x in v),'of',len(v),'| lost in wave',sorted(x[1] for x in v if x[0]!='won'))
    chk('standing still loses before wave 3',all(x[0]=='over' and x[1]<3 for x in r['idle']+r['stops']),max(x[2] for x in r['idle']+r['stops']))
    wins=[x[2] for k in('good','slow') for x in r[k] if x[0]=='won']
    chk('a win takes about 3 minutes',wins and all(150<x<200 for x in wins),wins)
    chk('a good player can win',sum(x[0]=='won' for x in r['good'])>=8)
    # mid-game view + frame cost
    ev("quiet('twin','trail','ring','burst');startWave(4);ground.goal=380;game.player.safe=999;for(let i=0;i<1300;i++){held.clear();held.add(['KeyW','KeyD','KeyS','KeyA'][Math.floor(i/55)%4]);update(1/90)}held.clear()")
    pg.screenshot(path=S+'6_mid.png')
    ms=ev("(()=>{const t=performance.now();for(let i=0;i<100&&game.state=='play';i++){update(1/90);draw()}return (performance.now()-t)/100})()"); print('js ms per frame',round(ms,2))
    for w,h in((1366,768),(1280,1024),(2560,1080)):
        pg.set_viewport_size({'width':w,'height':h}); time.sleep(.2)
        v=ev("[view.scale*W<=canvas.width+1,view.scale*H<=canvas.height+1,document.documentElement.scrollWidth<=innerWidth]"); chk(f'fits {w}x{h}',all(v))
    ev("newGame('ready')"); pg.set_viewport_size({'width':1280,'height':1024}); time.sleep(.2); pg.screenshot(path=S+'7_small.png')
    chk('no errors',not errs,errs)
    b.close()
print('ALL OK' if ok else 'FAILED')
