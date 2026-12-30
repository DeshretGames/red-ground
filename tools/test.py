"""Real-browser test. Run: python3 -m http.server 8123, then
python3 tools/test.py http://localhost:8123/ [screenshot folder]          the checks, about a minute
python3 tools/test.py http://localhost:8123/ folder play careful 1366x768  one whole run in real time, through real key presses"""
import sys, time, tempfile, os
from playwright.sync_api import sync_playwright
URL = sys.argv[1]
S = (sys.argv[2] if len(sys.argv) > 2 else tempfile.mkdtemp()) + '/'
os.makedirs(S, exist_ok=True)
PLAYERS = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'players.js')).read()
fails = 0

def chk(name, good, info=''):
    global fails
    fails += not good
    print('PASS' if good else 'FAIL', name, info)

def open_page(b, w=1920, h=1080):
    pg = b.new_page(viewport={'width': w, 'height': h})
    pg.errs = []
    pg.on('console', lambda m: pg.errs.append(m.text) if m.type in ('error', 'warning') else None)
    pg.on('pageerror', lambda e: pg.errs.append(str(e)))
    pg.on('response', lambda r: pg.errs.append(f'{r.status} {r.url}') if r.status >= 400 else None)
    pg.goto(URL)
    pg.add_script_tag(content=PLAYERS)
    time.sleep(.5)
    return pg

def play(b, kind, size):   # presses real keys, decides four times a second, takes a picture of every moment that matters
    w, h = map(int, size.split('x'))
    pg, down, shots, seen = open_page(b, w, h), set(), 0, set()
    ev, t0 = pg.evaluate, time.time()
    def shot(name):
        if name not in seen: seen.add(name); pg.screenshot(path=f'{S}{kind}_{w}_{len(seen):02d}_{name}.png')
    ev(f"window.bot=makePlayer('{kind}');0")
    pg.keyboard.press('w', delay=60)
    state = 'play'
    while state == 'play' and time.time() - t0 < 900:
        keys, state, phase, wave, home, load, d, foes, left, found = ev("""[bot.keys(),game.state,game.phase,game.wave,game.player.home,game.carried.map(c=>c.kind),
          Math.hypot(game.player.x,game.player.y),game.enemies.filter(e=>pastRim(e)<30).length,game.left,game.found.filter(Boolean).length]""")
        if 'Space' in keys: shot('before_drop'); pg.keyboard.press('Space'); keys.remove('Space')
        for k in down - set(keys): pg.keyboard.up(k)
        for k in set(keys) - down: pg.keyboard.down(k)
        down = set(keys)
        if phase == 'calm' and d > 1300 and not load: shot('trip')
        if 'crown' in load and d > 900: shot('dragging')
        if phase == 'calm' and left < 7 and not home: shot('late')
        if phase == 'wave' and not home: shot('away_in_wave')
        if phase == 'wave' and home and foes > 3: shot(f'wave{wave + 1}')
        time.sleep(.2)
    for k in down: pg.keyboard.up(k)
    time.sleep(1.4); shot(state)
    print(kind, size, state, 'pieces', ev('game.found.filter(Boolean).length'), 'wave', ev('game.wave+1'), 'game time', ev('clockText(game.time)'), 'errors', pg.errs)
    pg.keyboard.press('Space'); time.sleep(.1)
    print('SPACE starts again:', ev("[game.state,game.found.some(Boolean),Math.ceil(game.left),game.wave]"))

def checks(b):
    pg = open_page(b)
    ev = pg.evaluate
    def until(js, sec=5):   # real time, waits for something to become true
        t = time.time()
        while time.time() - t < sec:
            if ev(js): return True
            time.sleep(.03)
        return False
    # go: n steps of simulated time. put: you, at this place. still: an enemy that does not move
    ev("""window.go=s=>{for(let i=0;i<s*90;i++)update(1/90)};window.put=(x,y,home=false)=>{Object.assign(game.player,{x,y,vx:0,vy:0,home,gone:0});cam.x=home?0:x;cam.y=home?0:y};
      window.fresh=()=>{newGame('play');held.clear();go(1);game.items=game.items.filter(i=>i.kind==='crown')};
      window.wave=(n,...list)=>{game.wave=n;game.left=0.001;update(1/90);game.queue=[{type:'normal',at:1e9,angle:0}];return list.map(([t,x,y])=>addEnemy(t,x,y))};
      window.lump=(kind,x,y,part=0)=>{const i={kind,part,x,y,r:CFG[kind].radius,lock:false};game.items.push(i);return i};0""")
    key = pg.keyboard

    # ---- start and keys ----
    chk('waits for the first move', ev("game.state") == 'ready' and ev("Math.ceil(game.left)") == 40)
    pg.screenshot(path=S + '1_start.png')
    key.press('w', delay=90); chk('the first move starts it', until("game.state==='play'"))
    for k, (ax, sign) in {'w': ('y', -1), 's': ('y', 1), 'a': ('x', -1), 'd': ('x', 1), 'ArrowUp': ('y', -1), 'ArrowDown': ('y', 1), 'ArrowLeft': ('x', -1), 'ArrowRight': ('x', 1)}.items():
        ev("put(0,0,true)"); key.down(k); time.sleep(.2); key.up(k)
        chk('key ' + k, ev("game.player." + ax) * sign > 15)
    ev("put(0,0,true);dispatchEvent(new KeyboardEvent('keydown',{code:'KeyD',key:'ي'}))"); time.sleep(.2); ev("dispatchEvent(new KeyboardEvent('keyup',{code:'KeyD',key:'ي'}))")
    chk('an Arabic layout works', ev("game.player.x") > 15)
    key.press('p'); t = ev("game.left"); time.sleep(.3)
    chk('pause stops the clock', ev("game.state") == 'pause' and ev("game.left") == t); pg.screenshot(path=S + '2_pause.png')
    key.press('Escape'); chk('and goes on', ev("game.state") == 'play')
    ev("dispatchEvent(new Event('blur'))"); chk('losing focus pauses', ev("game.state") == 'pause'); key.press('p')

    # ---- the world ----
    n = ev("""Array.from({length:200},()=>{newGame('play');const c=game.items.filter(i=>i.kind==='crown').sort((a,b)=>a.part-b.part).map(i=>Math.hypot(i.x,i.y));
      return [c.length,c[0],c.every((d,i)=>!i||d>c[i-1]),c[4],game.items.length-5,Math.atan2(game.items[4].y,game.items[4].x)]})""")
    chk('5 pieces, the first close, each next one further, all inside the world', all(x[0] == 5 and x[1] < 700 and x[2] and x[3] < 3800 and x[4] == 9 for x in n))
    chk('new places each run', len({round(x[5], 2) for x in n}) > 100)
    ev("fresh();put(300,0,true)"); key.down('d'); ok = until("!game.player.home&&game.player.x>500"); key.up('d')
    chk('he can leave the ground, and the camera follows', ok and until("Math.abs(cam.x-game.player.x)<60", 2))
    chk('he sees only a circle around himself', ev("put(2000,0),[lightAt(2100,0),lightAt(2000,500),lightAt(0,0)]") == [1, 0, 1])
    chk('one piece always shows its direction', ev("""Array.from({length:60},()=>{newGame('play');game.items=game.items.filter(i=>i.kind!=='crown'||i.part>1);const a=Math.random()*TAU;put(Math.cos(a)*3000*Math.random(),Math.sin(a)*3000);return glints().length>0}).every(Boolean)"""))
    ev("fresh();put(0,3700)"); key.down('s'); time.sleep(.9); key.up('s'); chk('the world ends', ev("Math.hypot(game.player.x,game.player.y)") < 3801)

    # ---- carrying, dropping, bringing home ----
    speed = lambda items: ev(f"fresh();game.items=[];put(1500,0);{items};held.add('KeyD');go(.6);held.clear();Math.round(game.player.vx)")
    free, clay, crown = speed(''), speed("game.carried=[lump('clay',1500,0)];game.items=[]"), speed("game.carried=[lump('crown',1500,0)];game.items=[]")
    chk('clay slows a little, a crown piece much more', free > clay > free * .75 and crown < free * .4, [free, clay, crown])
    ev("fresh();game.items=[];put(1500,0);lump('crown',1600,0,2);lump('clay',1700,0)"); key.down('d')
    chk('walking onto things picks them up', until("game.carried.length===2", 4)); key.up('d')
    chk('it stays behind you', ev("game.carried.every(i=>Math.hypot(i.x-game.player.x,i.y-game.player.y)<130)"))
    key.press('Space'); a = ev("[game.carried.map(i=>i.kind),game.items.map(i=>[i.kind,Math.round(i.x)])]"); time.sleep(.5)
    chk('SPACE drops the heavy one first, and it stays where it fell', a[0] == ['clay'] and a[1][0][0] == 'crown' and ev("game.items.map(i=>[i.kind,Math.round(i.x)])") == a[1], a)
    g = ev("ground.goal"); ev("put(480,0);game.carried[0].x=520"); key.down('a'); until("game.player.home"); key.up('a')
    chk('bringing clay home grows the ground', until(f"ground.goal>{g}+10") and ev("game.carried.length") == 0, [g, ev("ground.goal")])
    ev("fresh();game.items=[];put(480,0);game.carried=[{kind:'crown',part:3,x:520,y:0,r:34}]"); key.down('a'); until("game.player.home"); key.up('a')
    chk('bringing a piece home lights its place in the crown', until("game.lit[3]>=1", 2) and ev("game.lit.filter(Boolean).length") == 1); pg.screenshot(path=S + '3_piece.png')
    chk('the ground stops growing at its limit', ev("fresh();for(let i=0;i<60;i++)feedGround(i,13);go(1);ground.goal===CFG.ground.max&&Math.max(...ground.rim)<450"))

    # ---- the warning ----
    n = ev("fresh();game.left=10.5;put(2500,0);const calls=[];for(let i=0;i<90*10;i++){const c=game.rings.length;update(1/90);if(game.rings.length>c)calls.push(game.left)};calls.length")
    chk('home calls every second of the last ten', n >= 9, n)
    ev("fresh();game.left=9.4;put(2500,900)"); time.sleep(.55); pg.screenshot(path=S + '4_warning_far.png')
    red = ev("(()=>{const c=document.createElement('canvas');c.width=1920;c.height=1080;window.eye=c.getContext('2d',{willReadFrequently:true});eye.drawImage(canvas,0,0);const at=(x,y)=>[...window.eye.getImageData(x,y,1,1).data];return [at(8,540),at(8,20)]})()"); chk('and it is seen at the edge of the screen, home side', red[0][0] > 60 and red[1][0] > 120, red)

    # ---- the wave ----
    n = ev("""Array.from({length:8},(_,w)=>{fresh();game.wave=w;game.left=.001;update(1/90);const q=game.queue,first=q.filter(e=>e.at<1).map(e=>e.angle);
      return [q.length,Math.max(...first.map(a=>angleGap(a,first[0])))]})""")
    chk('every wave starts from two far sides at once', all(x[1] > 1.2 for x in n), [round(x[1], 1) for x in n])
    chk('each wave is bigger, in small steps', all(0 < b[0] - a[0] <= 5 for a, b in zip(n, n[1:])), [x[0] for x in n])
    n = ev("fresh();const [e]=wave(0,['normal',400,0]);put(-150,0,true);go(3);[ground.goal,Math.min(...ground.dent),rimAt(0)<rimAt(Math.PI/2)-10,pastRim(e)>-2]")
    chk('they bite the ground, it dents at that place, they never walk in', n[0] < 260 and n[1] < -8 and n[3], n)
    n = ev("[['normal'],['fast'],['heavy']].map(([t])=>{fresh();const [e]=wave(0,[t,300,0]);put(120,0,true);let f=0,s=0;for(let i=0;i<300&&e.hp>0;i++){update(1/90);f=Math.max(f,e.flash);s=i}return [e.hp<=0,f>0,+(s/90).toFixed(1),game.pops.length+game.bits.length>5]})")
    chk('the gun shoots by itself: flash, burst, dead', all(x[0] and x[1] and x[3] for x in n), n)
    chk('not from far away, and not from the middle of a full ground', ev("fresh();ground.goal=ground.size=300;let [e]=wave(0,['normal',340,0]);put(0,0,true);let shot=0;for(let i=0;i<90;i++){update(1/90);shot+=game.shots.length}shot") == 0)
    chk('not while he is outside', ev("fresh();[e]=wave(0,['heavy',900,0]);put(1050,0);e.speed=0;shot=0;for(let i=0;i<30;i++){update(1/90);shot+=game.shots.length}shot") == 0)
    ev("fresh();wave(0);put(200,0,true)"); key.down('d'); time.sleep(1); key.up('d'); chk('the edge holds him in while they attack', ev("game.player.home&&pastRim(game.player)<0"))
    n = ev("fresh();game.items=[];[e]=wave(0,['fast',1300,0]);put(1500,0);game.carried=[lump('crown',1500,40),lump('clay',1500,80)];game.items=[];go(1.2);[game.caught,game.player.home,game.carried.length,game.items.length,game.items.every(i=>i.x>1300)]")
    chk('caught outside: he is home, and his load lies where he was', n == [1, True, 0, 2, True], n)
    chk('all dead: calm again, with new clay', ev("fresh();wave(0);game.queue=[];go(1.2);[game.phase,game.wave,Math.ceil(game.left),game.items.filter(i=>i.kind==='clay').length]") == ['calm', 1, 40, 9])

    # ---- the end ----
    ev("fresh();wave(0,['heavy',330,0],['heavy',-330,0]);ground.goal=118;put(0,0,true)"); chk('the ground gone is game over', until("game.state==='over'", 9)); time.sleep(1); pg.screenshot(path=S + '5_over.png')
    key.press('w'); same = ev("game.state") == 'over'; key.press('Space')
    chk('SPACE starts again at once', same and ev("game.state==='play'&&ground.goal===260&&game.wave===0&&!game.found.some(Boolean)"))
    ev("fresh();game.items=[];for(const k of [0,1,2,3]){game.found[k]=true;game.lit[k]=2}put(480,0);game.carried=[{kind:'crown',part:4,x:520,y:0,r:34}]"); key.down('a'); chk('the fifth piece is YOU WIN', until("game.state==='won'", 4)); key.up('a'); time.sleep(1.2); pg.screenshot(path=S + '6_won.png')
    key.press('Space'); chk('SPACE after a win too', ev("game.state==='play'"))
    chk('at most 3 lines teach the game', ev("told.size") <= 3, ev("[...told]"))

    # ---- whole runs ----
    n = ev("['careful','greedy','home','middle'].map(k=>Array.from({length:40},()=>simGame(k).won).filter(Boolean).length)"); chk('whole runs: careful wins more than greedy, never leaving and standing in the middle lose', n[0] > n[1] and n[0] >= 8 and n[2] == 0 and n[3] == 0, n)

    # ---- screens ----
    for w, h in ((1366, 768), (1280, 1024), (2560, 1080)):
        pg.set_viewport_size({'width': w, 'height': h}); time.sleep(.2)
        ev("fresh();game.left=20;put(1500,700)"); time.sleep(.3); pg.screenshot(path=S + f'7_{w}x{h}.png')
        chk(f'{w}x{h}: the whole picture fits', ev("[view.halfW>=959.9,view.halfH>=539.9]") == [True, True])
    pg.set_viewport_size({'width': 1920, 'height': 1080}); time.sleep(.2)
    ev("fresh();ground.goal=340;game.wave=7;game.left=.001;put(0,0,true)"); time.sleep(5); ev("ground.goal=340;0")
    f = ev("new Promise(r=>{let n=0;const t=performance.now();(function f(){n++;performance.now()-t<2000?requestAnimationFrame(f):r(n/2)})()})"); chk('above 50 frames a second in wave 8, no graphics card', f > 50, f)
    chk('no errors', not pg.errs, pg.errs)

with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--disable-gpu'])
    if len(sys.argv) > 3: play(b, sys.argv[4], sys.argv[5] if len(sys.argv) > 5 else '1920x1080')
    else: checks(b); print('ALL GOOD' if not fails else f'{fails} FAILED')
    b.close()
sys.exit(fails > 0)
