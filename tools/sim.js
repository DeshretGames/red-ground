// Balance check without a browser: simulated players through the game's real update().
// Run: node tools/sim.js <job> [games]   jobs: endless (random cards), builder, combos, crowned, first, idle, stop, all.
// Only some: combos:tremor,fury  first:roots  builder:calm  combos:fury/good,late
'use strict';
const fs = require('fs'), vm = require('vm'), path = require('path');
const html = fs.readFileSync(path.join(__dirname, '../index.html'), 'utf8');
const nothing = () => {};
Object.assign(globalThis, {
  document: { getElementById: () => ({ getContext: () => ({}), focus: nothing }), addEventListener: nothing },
  matchMedia: () => ({ matches: false }), addEventListener: nothing, requestAnimationFrame: nothing,
  innerWidth: 1920, innerHeight: 1080, window: { devicePixelRatio: 1 },
});
Math.hypot = (x, y) => Math.sqrt(x * x + y * y);   // same numbers, much faster here
vm.runInThisContext(html.split('<script>')[1].split('</script>')[0].replace('const crowned =', 'let crowned ='));
if (process.env.SET) vm.runInThisContext(process.env.SET);   // try other numbers: SET='CFG.endless.hp=1.3'
vm.runInThisContext(fs.readFileSync(path.join(__dirname, 'players.js'), 'utf8'));
const [job = 'endless', n = '100'] = process.argv.slice(2);
vm.runInThisContext(`simJob(${JSON.stringify(job)}, ${+n}, console.log)`);
