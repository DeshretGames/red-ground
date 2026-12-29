// Simulated players. Used by tools/sim.js (fast, node) and tools/test.py (real Chrome).
// lag: how late they react. 99 never moves. start: upgrades owned from wave 1, a list or { upgrade: level }.
// first: the upgrades they take first, one or a list. stop: plays wave 1 well, then never moves.
// on: keeps going after the win. all: starts with every upgrade, at this level.
// pick: how they choose a card. 'random', or 'builder' who goes for combos and a stronger gun.
// calm: stands still until something comes this close or the spot is nearly dry, which is how DEEP ROOTS wants to be played.
// edge: stays this far from the middle, as a share of the ground, and circles there. For EDGE WALKER builds.
// off: a combo that does nothing in this game, to see what it is worth.
const CHOOSE = {
  random: offer => Math.floor(Math.random() * offer.length),
  builder: offer => {   // finishes combos first, then raises the upgrades in them and the gun. Takes GROUND when hurt. Never wastes the last place
    const stat = { damage: 0.7, rate: 0.5, range: -0.3, ground: ground.goal < groundMax() * 0.6 ? 2.5 : -0.8 };
    const score = c => Math.random() + (c.stat ? c.rarity * 1.6 + stat[c.id]
      : completes(c.id) * 6 + c.rarity * (game.has[PARTNER[c.id]] ? 2 : 1.3) + (c.from ? 0.4 : 0) - (!c.from && placesLeft() === 1 && !completes(c.id) ? 4 : 0));
    return offer.reduce((best, c, i) => { const s = score(c); return s > best.s ? { s, i } : best; }, { s: -99, i: 0 }).i;
  },
};

function simGame({ lag = 0.15, start = [], first = [], stop, on, all, calm, edge, off, pick = 'random', cap = 400000 } = {}) {
  const kept = off && COMBOS[off].of;
  if (off) COMBOS[off].of = ['off', 'off'];
  newGame('play');
  held.clear();
  if (Array.isArray(start)) for (const id of start) game.has[id] = 1; else Object.assign(game.has, start);
  if (all) for (const id in UPGRADES) game.has[id] = all;
  const wants = [].concat(first), waves = [];
  let flee = false, think = 0, i = 0, won = false, turn = 1, row = null, hits = 0;
  while (game.state !== 'over' && i++ < cap) {
    if (game.state === 'won') { won = true; if (!on) break; pickEnding(0); continue; }
    if (game.state === 'choose') {
      if (wants.length) { const id = wants.shift(); game.offer[0] = { id, from: 0, to: 1, rarity: 1 }; pickCard(0); }   // taken even when it was not offered
      else pickCard(CHOOSE[pick](game.offer));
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
    row = waves[game.wave] || (waves[game.wave] = { hits: 0, near: 0, looks: 0, most: 0, time: 0, ground: ground.goal, shots: game.tough.hp * CFG.enemy.normal.hp / gunStats(game.has).damage });
    row.hits += game.hits - hits; hits = game.hits;
    row.time += 1 / 60;
    row.looks++;
    for (const e of game.enemies) if (Math.hypot(e.x - game.player.x, e.y - game.player.y) < 300) row.near++;
    row.most = Math.max(row.most, game.enemies.length);
  }
  held.clear();
  if (off) COMBOS[off].of = kept;
  return { state: game.state, won, wave: game.wave + 1, time: Math.round(game.time), most: Math.max(...waves.map(w => w.most)), combos: activeCombos().length, has: game.has, stats: game.stats, waves, fired: Object.fromEntries(Object.entries(game.fired).map(([id, f]) => [id, f.n])) };
}

const STYLES = { good: {}, late: { lag: 0.45 }, calm: { calm: 180 }, edge: { edge: 0.75 } };

// jobs: random, builder (three styles, or random:good), report (what each wave is like), endless (after the win),
// single (each upgrade at level 3 from the start, random cards after it), single1 (the same at level 1), combos, idle, stop.
function simJob(job, n, log) {
  const [name, args] = job.split(':'), [arg, styles = 'good,calm'] = (args || '').split('/'), ids = all => arg ? arg.split(',') : all;
  const many = o => Array.from({ length: n }, () => simGame(o)), TOPS = CFG.waves.length;
  const mean = l => Math.round(l.reduce((a, x) => a + x, 0) / (l.length || 1) * 10) / 10;
  const wins = r => Math.round(r.filter(x => x.won).length / n * 100) + '%';
  const say = (title, r) => {
    const count = {}, all = r.map(x => x.wave).sort((a, b) => a - b);
    for (const w of all) count[w] = (count[w] || 0) + 1;
    log(title.padEnd(18), `cleared ${TOPS}:`, wins(r).padStart(4), '| ended in wave: middle', all[n >> 1], JSON.stringify(count), '| combos', mean(r.map(x => x.combos)), '| most alive', Math.max(...r.map(x => x.most)), r.some(x => x.state === 'play') ? 'NEVER ENDED' : '');
  };
  const report = (title, r) => {   // the average of everyone who played that wave
    log(title);
    let before = 0;
    for (let w = 0; w < Math.max(...r.map(x => x.waves.length)); w++) {
      const l = r.map(x => x.waves[w]).filter(Boolean), hits = l.reduce((a, x) => a + x.hits, 0) / l.length;
      log(`  wave ${String(w + 1).padStart(2)}: hits ${hits.toFixed(2)} (${before ? 'x' + (hits / before).toFixed(2) : '-'}) | near ${mean(l.map(x => x.near / x.looks))} | most alive ${mean(l.map(x => x.most))} | ${Math.round(mean(l.map(x => x.time)))} s | shots for a normal ${mean(l.map(x => x.shots))} | ground at start ${Math.round(mean(l.map(x => x.ground)))} | played by ${l.length}, lost here ${r.filter(x => x.wave === w + 1 && x.state === 'over').length}`);
      before = hits;
    }
  };
  const each = ids(['good', 'late', 'calm']);
  if (name === 'random' || name === 'builder') for (const s of each) say(`${name} ${s}`, many({ pick: name, ...STYLES[s] }));
  if (name === 'endless') for (const pick of ['random', 'builder']) for (const s of each) say(`${pick} ${s}`, many({ on: true, pick, ...STYLES[s] }));
  // all three styles together, so one odd group of runs does not hide the shape of the curve
  if (name === 'report') for (const pick of ['random', 'builder']) { const r = each.flatMap(s => { const l = many({ pick, ...STYLES[s] }); say(`${pick} ${s}`, l); return l; }); report('', r); }
  if (name === 'single' || name === 'single1') for (const id of ids(Object.keys(UPGRADES))) {
    log(id.padEnd(11), styles.split(',').map(s => { const r = many({ start: { [id]: name === 'single' ? 3 : 1 }, ...STYLES[s] }); return `${s}: ${wins(r)}, wave ${mean(r.map(x => x.wave))}`; }).join(' | '));
  }
  // Each combo, both upgrades at level 1 from the start, then random cards. off: the same without the combo. fired: how often it works in a wave.
  if (name === 'combos') for (const id of ids(Object.keys(COMBOS))) {
    log(id.padEnd(11), styles.split(',').map(s => {
      const o = { start: COMBOS[id].of, ...STYLES[s] }, a = many(o), b = many({ ...o, off: id });
      return `${s}: ${wins(a)}, wave ${mean(a.map(x => x.wave))} (off: ${wins(b)}, ${mean(b.map(x => x.wave))}), works ${mean(a.map(x => (x.fired[id] || 0) / x.wave))} a wave`;
    }).join(' | '));
  }
  if (name === 'idle') {
    say('idle', many({ lag: 99 }));
    for (const all of [1, 3]) say(`idle, all 12 at ${all}`, many({ lag: 99, all }));
    for (const id of ids(Object.keys(COMBOS))) say('idle, ' + id, many({ lag: 99, start: Object.fromEntries(COMBOS[id].of.map(u => [u, 3])) }));
  }
  if (name === 'stop') for (const id of ids(Object.keys(UPGRADES))) say('stop, ' + id, many({ first: id, stop: true }));
}
