// Simulated players. Used by tools/sim.js (fast, node) and tools/test.py (real Chrome).
// lag: how late they react. 99 never moves. start: upgrades owned from wave 1, a list or { upgrade: level }.
// first: the upgrades they take first, one or a list. stop: plays wave 1 well, then never moves.
// on: keeps going after the win. all: starts with every upgrade, at this level.
// pick: how they choose a card. 'random', or 'builder' who goes for combos.
// calm: stands still until something comes this close or the spot is nearly dry, which is how DEEP ROOTS wants to be played.
// edge: stays this far from the middle, as a share of the ground, and circles there. For EDGE WALKER builds.
// off: a combo that does nothing in this game, to see what it is worth. plain: true switches off what crowned combos add (sim.js only).
const CHOOSE = {
  random: offer => Math.floor(Math.random() * offer.length),
  builder: offer => {   // crowns and finishes combos first, then raises the upgrades in them, then starts new ones. Never wastes the last place
    const inCombo = id => activeCombos().filter(c => COMBOS[c].of.includes(id)).length;
    const score = c => crowns(c).length * 6 + completes(c.id).length * 5 + c.rarity * (1 + inCombo(c.id)) + (c.from ? 0.5 : 0) + Math.random()
      - (!c.from && placesLeft() === 1 && !completes(c.id).length ? 4 : 0);
    return offer.reduce((best, c, i) => { const s = score(c); return s > best.s ? { s, i } : best; }, { s: -1, i: 0 }).i;
  },
};

function simGame({ lag = 0.15, start = [], first = [], stop, on, all, calm, edge, off, plain, pick = 'random', cap = 400000 } = {}) {
  const kept = off && COMBOS[off].of;
  if (off) COMBOS[off].of = ['off', 'off'];
  const real = plain && crowned;
  if (plain) crowned = () => false;
  newGame('play');
  held.clear();
  if (Array.isArray(start)) for (const id of start) game.has[id] = 1; else Object.assign(game.has, start);
  if (all) for (const id in UPGRADES) game.has[id] = all;
  const wants = [].concat(first);
  let flee = false, think = 0, i = 0, won = false, most = 0, turn = 1;
  while (game.state !== 'over' && i++ < cap) {
    if (game.state === 'won') { won = true; if (!on) break; pickEnding(0); continue; }
    if (game.state === 'choose') {
      if (wants[0] === 'none') { game.offer = [{ id: 'none', from: 0, to: 0, rarity: 0 }]; pickUpgrade(0); delete game.has.none; wants.shift(); }
      else if (wants.length) { const id = wants.shift(); game.offer[0] = { id, from: 0, to: 1, rarity: 1 }; pickUpgrade(0); }   // taken even when it was not offered
      else pickUpgrade(CHOOSE[pick](game.offer));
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
        if (!flee) { fx = p.still > 5 ? (p.spotX < CX ? 99 : -99) : 0; fy = 0; }
      }
      if (edge) {
        const a = Math.atan2(p.y - CY, p.x - CX), r = rimAt(a) * edge - Math.hypot(p.x - CX, p.y - CY);
        const side = fx * -Math.sin(a) + fy * Math.cos(a);
        if (Math.abs(side) > 60) turn = Math.sign(side);
        fx = fx * 0.5 + Math.cos(a) * r * 2 - Math.sin(a) * turn * 90; fy = fy * 0.5 + Math.sin(a) * r * 2 + Math.cos(a) * turn * 90;
      } else if (!calm || flee) { fx += (CX - p.x) * 0.35; fy += (CY - p.y) * 0.35; }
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
  if (off) COMBOS[off].of = kept;
  if (plain) crowned = real;
  return { state: game.state, won, wave: game.wave + 1, time: Math.round(game.time), most, combos: activeCombos().length, crowns: Object.keys(COMBOS).filter(id => crowned(id)).length, has: game.has };
}

const STYLES = { good: {}, late: { lag: 0.45 }, calm: { calm: 180 }, edge: { edge: 0.75 } };

function simJob(job, n, log) {
  const many = o => Array.from({ length: n }, () => simGame(o));
  // How much two runs that got to wave 8 have in common: the share of their upgrades that both own.
  const shared = r => {
    const sets = r.filter(x => x.wave >= 8).map(x => Object.keys(x.has));
    let sum = 0, pairs = 0;
    sets.forEach((a, i) => sets.slice(i + 1).forEach(b => { sum += 2 * a.filter(id => b.includes(id)).length / (a.length + b.length); pairs++; }));
    return pairs ? Math.round(sum / pairs * 100) + '%' : '-';
  };
  const middle = w => w.slice().sort((a, b) => a - b)[n >> 1];
  const say = (name, r) => {
    const w = r.map(x => x.wave).sort((a, b) => a - b), count = {};
    for (const x of w) count[x] = (count[x] || 0) + 1;
    log(name.padEnd(18), 'cleared 5:', r.filter(x => x.won).length, 'of', n, '| wave reached: middle', w[n >> 1],
      JSON.stringify(count), '| past 20:', w.filter(x => x > 20).length, '| combos', middle(r.map(x => x.combos)), 'crowned', middle(r.map(x => x.crowns)), '| shared', shared(r), '| most enemies', Math.max(...r.map(x => x.most)), r.some(x => x.state === 'play') ? 'NEVER ENDED' : '');
  };
  const [name, args] = job.split(':'), [arg, styles = 'good,calm'] = (args || '').split('/'), ids = all => arg ? arg.split(',') : Object.keys(all);
  if (name === 'idle') {
    say('idle', many({ lag: 99 }));
    for (const all of [1, 2, 3]) say(`idle, all 12 at ${all}`, many({ lag: 99, all }));
    for (const id of ids(COMBOS)) say('idle, ' + id, many({ lag: 99, start: Object.fromEntries(COMBOS[id].of.map(u => [u, 3])) }));
  }
  if (name === 'stop') for (const id of ids(UPGRADES)) say('stop, ' + id, many({ first: id, stop: true }));
  if (name === 'first') for (const id of ids(UPGRADES)) for (const s in STYLES) say(id + ' ' + s, many({ first: id, on: true, ...STYLES[s] }));
  if (name === 'endless' || name === 'builder') for (const s of ids(STYLES)) say((name === 'builder' ? 'builder ' : 'random ') + s, many({ on: true, pick: name === 'builder' ? 'builder' : 'random', ...STYLES[s] }));
  if (name === 'all') for (const all of [1, 3]) for (const s in STYLES) say(`all 12 at ${all}, ${s}`, many({ on: true, all, ...STYLES[s] }));
  // Each combo, waves reached on average: both upgrades first, then random cards. The same with the combo switched off shows what it is worth.
  // owned is the same, but he has both from wave 1 and all four picks are random.
  if (name === 'combos' || name === 'owned') for (const id of ids(COMBOS)) {
    const mean = r => Math.round(r.reduce((a, x) => a + x.wave, 0) / n * 10) / 10, won = r => r.filter(x => x.won).length;
    log(id.padEnd(11), styles.split(',').map(s => {
      const o = { [name === 'owned' ? 'start' : 'first']: COMBOS[id].of, on: true, ...STYLES[s] }, a = many(o), b = many({ ...o, off: id });
      return `${s}: won ${won(a)} wave ${mean(a)} (off: ${won(b)}, ${mean(b)})`;
    }).join(' | '));
  }
  // Each crowned combo: both upgrades at level 3 from wave 1, then random cards. plain: the same without what the crown adds.
  if (name === 'crowned') for (const id of ids(COMBOS)) {
    const mean = r => Math.round(r.reduce((a, x) => a + x.wave, 0) / n * 10) / 10, won = r => r.filter(x => x.won).length;
    log(id.padEnd(11), styles.split(',').map(s => {
      const o = { start: Object.fromEntries(COMBOS[id].of.map(u => [u, 3])), on: true, ...STYLES[s] }, a = many(o), b = many({ ...o, plain: true });
      return `${s}: won ${won(a)} wave ${mean(a)} (plain: ${won(b)}, ${mean(b)})`;
    }).join(' | '));
  }
}
