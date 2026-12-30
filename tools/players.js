// Simulated players. Used by tools/sim.js (fast, node) and tools/test.py (real Chrome).
// They press the same keys as a person, decide only every lag seconds, and see only what the screen shows:
// the direction of a crown piece that glints, and clay they have been close to.
// margin: seconds they keep in hand when they plan a trip. clayFirst: below this ground size they fetch clay before the crown.
const PLAYERS = {
  careful: { margin: 3, clayFirst: 250 },                // drags a far piece closer, drops it in time and gets it later
  greedy:  { margin: 3, clayFirst: 0, greedy: true },    // starts for one more piece as long as the clock is not red, and never drops it
  home:    { stay: true },                               // never leaves
  middle:  { margin: 3, clayFirst: 250, still: true },   // careful, but stands in the middle during waves
};

function makePlayer(kind) {   // keys(): the keys this player wants to hold right now
  const me = PLAYERS[kind];
  let spot = 0, drop = false;

  function keys() {
    drop = false;
    const p = game.player, to = decide(), dx = to[0] - p.x, dy = to[1] - p.y, d = Math.hypot(dx, dy), out = [];
    if (d > 26) {   // eight directions only, like a person
      if (Math.abs(dx) > d * 0.38) out.push(dx > 0 ? 'KeyD' : 'KeyA');
      if (Math.abs(dy) > d * 0.38) out.push(dy > 0 ? 'KeyS' : 'KeyW');
    }
    if (drop) out.push('Space');
    return out;
  }

  function decide() {
    const p = game.player;
    if (game.phase === 'wave' && p.home) return me.still ? [0, 0] : defend();
    if (me.stay) return [0, 0];
    for (const c of game.items) if (Math.hypot(c.x - p.x, c.y - p.y) < CFG.world.sight - 40) c.seen = true;
    if (game.phase === 'wave') return [0, 0];
    return trip();
  }

  function defend() {   // the side with the most bites now or soon, not too far to run
    const p = game.player;
    let best = -1e9;
    for (let k = 0; k < 16; k++) {
      const a = k / 16 * TAU, r = rimAt(a) - 45, x = Math.cos(a) * r, y = Math.sin(a) * r;
      let score = 0;
      for (const e of game.enemies) {
        const past = pastRim(e);
        if (past > CFG.world.homeLight - 40) continue;
        const gap = Math.hypot(e.x - x, e.y - y) - e.radius;
        if (gap > CFG.gun.range + past * 0.8) continue;
        score += e.bite / e.every / (1 + past / e.speed);
      }
      score = score / (0.6 + Math.hypot(x - p.x, y - p.y) / CFG.player.speed) + (k === spot ? 0.8 : 0);
      if (score > best) { best = score; spot = k; }
    }
    const a = spot / 16 * TAU, r = rimAt(a) - 45;
    return best <= 0.81 ? [0, 0] : [Math.cos(a) * r, Math.sin(a) * r];
  }

  function trip() {
    const p = game.player, out = CFG.player.out, slow = slowness();
    const has = game.carried.filter(c => c.kind === 'crown').length, lumps = game.carried.length - has;
    const needs = i => Math.hypot(i.x - p.x, i.y - p.y) * slow / out + (Math.hypot(i.x, i.y) - ground.goal) * (slow + CFG[i.kind].slow) / out;
    const fits = i => needs(i) * 1.06 < game.left - me.margin;
    const back = Math.max(0, Math.hypot(p.x, p.y) - ground.goal) / out;   // seconds to run home with nothing
    if (has && !me.greedy && back * slow > game.left - me.margin && back * 1.1 + 0.8 > game.left - me.margin) { drop = true; return [0, 0]; }
    const closer = i => (Math.hypot(i.x - p.x, i.y - p.y) + Math.hypot(i.x, i.y)) / out + 7 < game.left - me.margin;   // time to drag it at least a part of the way
    const pieces = has ? [] : glints().map(g => g.i).sort((a, b) => Math.hypot(a.x, a.y) - Math.hypot(b.x, b.y));
    const crown = me.greedy ? game.left > (p.home ? CFG.warn : 2) && pieces[0] : pieces.find(fits) || pieces.find(closer);
    const clay = !has && lumps < 4 && game.items.filter(i => i.kind === 'clay' && i.seen).sort((a, b) => needs(a) - needs(b)).find(fits);
    const wantsClay = ground.goal < CFG.ground.max - 8;
    if (clay && wantsClay && (ground.goal < me.clayFirst || lumps)) return [clay.x, clay.y];
    if (crown && !(lumps && ground.goal < me.clayFirst)) return [crown.x, crown.y];
    if (clay && wantsClay) return [clay.x, clay.y];
    if (!has && !lumps && wantsClay && game.left > me.margin + 8) {   // look around for clay, in a ring around home
      const a = Math.atan2(p.y, p.x) + 0.6;
      return [Math.cos(a) * 760, Math.sin(a) * 760];
    }
    return [0, 0];
  }
  return { keys };
}

function simGame(kind, { lag = 0.3, cap = 60 * 1500 } = {}) {
  const player = makePlayer(kind), log = { waves: [], after: [], late: 0, away: 0 };   // away: seconds outside while they attack
  newGame('play');
  held.clear();
  let think = 0, i = 0, phase = 'calm';
  while (game.state !== 'over' && game.state !== 'won' && i++ < cap) {
    if (game.phase !== phase) {
      phase = game.phase;
      if (phase === 'wave') { log.waves.push(Math.round(ground.goal)); if (!game.player.home) log.late++; } else log.after.push(Math.round(ground.goal));
    }
    if (phase === 'wave' && !game.player.home) log.away += 1 / 60;
    if ((think -= 1 / 60) <= 0) {
      think = lag * (0.7 + Math.random() * 0.6);
      const keys = player.keys();
      held.clear();
      for (const k of keys) if (k === 'Space') pressSpace(); else held.add(k);
    }
    update(1 / 60);
  }
  held.clear();
  return { won: game.state === 'won', time: game.time, wave: game.wave + 1, found: game.found.filter(Boolean).length, caught: game.caught, ...log };
}

function simJob(kinds, games, print) {
  for (const kind of kinds) {
    const all = Array.from({ length: games }, () => simGame(kind));
    const mean = f => all.reduce((s, g) => s + f(g), 0) / games, won = all.filter(g => g.won);
    const times = won.map(g => g.time).sort((a, b) => a - b), end = {}, size = [];   // size: ground at the start of each wave, and what was left after it
    for (const g of all) if (!g.won) end[g.wave] = (end[g.wave] || 0) + 1;
    const avg = (list, w) => { const s = all.filter(g => g[list].length > w).map(g => g[list][w]); return s.length > games / 10 ? Math.round(s.reduce((a, b) => a + b) / s.length) : 0; };
    for (let w = 0; avg('waves', w); w++) size.push(avg('waves', w) + '>' + avg('after', w));
    print(`${kind.padEnd(8)} wins ${String(Math.round(won.length / games * 100)).padStart(3)}%  win at ${times.length ? clockText(times[times.length >> 1]) : '-'}  pieces ${mean(g => g.found).toFixed(1)}  caught ${mean(g => g.caught).toFixed(1)}  late ${mean(g => g.late).toFixed(1)} times, ${mean(g => g.away / Math.max(1, g.late)).toFixed(1)}s each  lost in wave ${JSON.stringify(end)}  ground before>after each wave ${size.join(' ')}`);
  }
}
