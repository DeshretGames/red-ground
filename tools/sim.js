// Balance check without a browser: simulated players through the game's real update().
// Run: node tools/sim.js [games] [player ...]   players: careful, greedy, home, middle. All four when none is named.
// Try other numbers without editing: SET='CFG.calm=30' node tools/sim.js 100 careful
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
vm.runInThisContext(html.split('<script>')[1].split('</script>')[0]);
if (process.env.SET) vm.runInThisContext(process.env.SET);
vm.runInThisContext(fs.readFileSync(path.join(__dirname, 'players.js'), 'utf8'));
const [n = '100', ...kinds] = process.argv.slice(2);
vm.runInThisContext('simJob')(kinds.length ? kinds : ['careful', 'greedy', 'home', 'middle'], +n, console.log);
