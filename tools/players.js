// Simulated players. Used by tools/sim.js (fast, node) and tools/test.py (real Chrome).
// lag: how late they react. 99 never moves. start: upgrades owned from wave 1. first: the upgrade they take first.
// stop: plays wave 1 well, then never moves. on: keeps going after the win. all: starts with every upgrade.
// calm: stands still until something comes close or the spot is nearly dry, which is how DEEP ROOTS wants to be played.
function simGame({ lag = 0.15, start = [], first, stop, on, all, calm, cap = 200000 } = {}) {
  newGame('play');
  held.clear();
  for (const id of start) game.has[id] = true;
  if (all) for (const id in UPGRADES) game.has[id] = id !== all;   // all can name one to leave out
  let flee = false, think = 0, i = 0, won = false, most = 0;
  while (game.state !== 'over' && i++ < cap) {
    if (game.state === 'won') { won = true; if (!on) break; pickEnding(0); continue; }
    if (game.state === 'choose') {
      const k = game.offer.indexOf(first);
      pickUpgrade(k < 0 ? Math.floor(Math.random() * game.offer.length) : k);
      // The first pick must be the one asked for, even when it was not offered.
      if (first && game.wave === 1 && k < 0) game.has = first === 'none' ? {} : { [first]: true };
      think = 0;
      continue;
    }
    if (stop && game.wave > 0) { lag = 99; held.clear(); }
    think -= 1 / 60;
    if (lag < 9 && think <= 0) {
      think = lag;
      held.clear();
      const p = game.player;
      let fx = 0, fy = 0, near = 1e9;
      for (const e of game.enemies) {
        const dx = p.x - e.x, dy = p.y - e.y, d = Math.hypot(dx, dy) || 1, q = 300 + e.radius;
        near = Math.min(near, d - e.radius);
        if (d < q) { fx += dx / d * (q - d); fy += dy / d * (q - d); }
      }
      if (calm) {   // hold the spot, run once something is close, stop again when it is clear
        flee = near < (flee ? calm + 70 : calm);
        if (!flee) { fx = p.still > 5 ? (p.x < CX ? 99 : -99) : 0; fy = 0; }
      }
      if (!calm || flee) { fx += (CX - p.x) * 0.35; fy += (CY - p.y) * 0.35; }
      if (fx > 12) held.add('KeyD');
      if (fx < -12) held.add('KeyA');
      if (fy > 12) held.add('KeyS');
      if (fy < -12) held.add('KeyW');
    }
    update(1 / 120);
    update(1 / 120);
    most = Math.max(most, game.enemies.length);
  }
  held.clear();
  return { state: game.state, won, wave: game.wave + 1, time: Math.round(game.time), most };
}

function simJob(job, n, log, on = false) {
  const many = o => Array.from({ length: n }, () => simGame(o));
  const say = (name, r) => {
    const w = r.map(x => x.wave).sort((a, b) => a - b), count = {};
    for (const x of w) count[x] = (count[x] || 0) + 1;
    log(name.padEnd(16), 'cleared 5:', r.filter(x => x.won).length, 'of', n, '| wave reached: middle', w[n >> 1],
      JSON.stringify(count), '| most enemies', Math.max(...r.map(x => x.most)), r.some(x => x.state === 'play') ? 'NEVER ENDED' : '');
  };
  if (job === 'idle') { say('idle', many({ lag: 99 })); say('idle, has roots', many({ lag: 99, start: ['roots'] })); say('idle, all 10', many({ lag: 99, all: true })); }
  if (job === 'stop') for (const id in UPGRADES) say(id, many({ first: id, stop: true }));
  if (job.startsWith('first')) for (const id of job.split(':')[1]?.split(',') || Object.keys(UPGRADES)) { say(id, many({ first: id, on })); say(id + ' late', many({ first: id, on, lag: 0.45 })); say(id + ' calm', many({ first: id, on, calm: 180 })); }
  if (job.startsWith('calm')) for (const reach of [180]) { const id = job.split(':')[1]; say(id + ' calm ' + reach, many({ first: id, on, calm: reach })); }
  if (job.startsWith('stop:')) { const id = job.split(':')[1]; say('stop ' + id, many({ first: id, stop: true })); }
  if (job.startsWith('without')) for (const id of job.split(':')[1].split(',')) { say('all but ' + id, many({ on: true, all: id })); say('calm, all but ' + id, many({ on: true, all: id, calm: 180 })); }
  if (job === 'endless') { say('good', many({ on: true })); say('late', many({ on: true, lag: 0.45 })); say('sharp', many({ on: true, lag: 0.03 })); say('calm', many({ on: true, calm: 180 })); }
  if (job === 'all10') { say('good, all 10', many({ on: true, all: true })); say('sharp, all 10', many({ on: true, all: true, lag: 0.03 })); say('calm, all 10', many({ on: true, all: true, calm: 180 })); }
}
