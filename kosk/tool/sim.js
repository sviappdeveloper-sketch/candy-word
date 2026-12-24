/* node kosk/tool/sim.js [games=300] [--tune] [--level=N] [--range=A-B]
 * A mildly greedy bot (no boosters). --tune also prints the move count that would hit each level's target. */
'use strict';
const path = require('path');
const JS = path.join(__dirname, '../app/src/main/assets/js');
const Core = require(path.join(JS, 'core.js'));
const LEVELS = require(path.join(JS, 'levels.js'));

const args = process.argv.slice(2);
const GAMES = +(args.find(a => /^\d+$/.test(a)) || 300);
const TUNE = args.includes('--tune');
const ONLY = +((args.find(a => a.startsWith('--level=')) || '=0').split('=')[1]);
/* bot win-rate target per level */
const EARLY = [0, .97, .96, .95, .94, .92, .80, .76, .72, .68];
function target(n) {
  if (n < 10) return EARLY[n];
  if (n % 100 === 0) return n >= 200 ? .15 : .18;
  if (n % 50 === 0) return .25;
  if (n % 10 === 0) return .32;
  if (n % 10 === 5) return .36;
  return [0, .80, .67, .62, .56, 0, .60, .55, .52, .48][n % 10];
}

let seed = 99;
const rnd = () => (seed = (seed * 48271) % 2147483647) / 2147483647;

function need(g, type, color) {
  return g.goals.some(x => x.type === type && x.left > 0 && (x.color === undefined || x.color === color));
}
function value(g, m) {
  if (m.shape === 'combo') return 14;
  if (m.shape === 'special') return 5;
  if (m.shape === 'tap') return 4;
  /* cells under a waiting key are worth digging */
  const under = {};
  for (let r = 0; r < g.rows; r++) for (let c = 0; c < g.cols; c++) {
    const x = g.cells[r][c];
    if (x && x.piece && x.piece.kind === 'key') for (let y = r + 1; y < g.rows; y++) under[y * 100 + c] = 1;
  }
  g._swapCells(m.a, m.b);
  let v = { orb: 12, bomb: 8, arrow: 5, prop: 5, three: 0 }[m.shape];
  for (const G of g._findGroups()) {
    const adj = new Map();
    for (const [r, c] of G.cells) {
      const x = g.cells[r][c];
      v += 0.3 + r * 0.04;
      if (need(g, 'color', G.color)) v += 1.5;
      if (x.dust && (need(g, 'dust') || need(g, 'mosaic'))) v += 2.5;
      if (x.cat) v += 5;
      if (x.ivy || x.glass) v += 2;
      if (x.web) v += 2.5;
      if (x.piece.timer !== undefined) v += x.piece.timer < 5 ? 7 : 4;
      if (under[r * 100 + c]) v += 2.5;
      for (const [dr, dc] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
        const y = g.cells[r + dr] && g.cells[r + dr][c + dc];
        if (y && !y.block && (y.veil || y.cat)) v += 2.5;
        if (!y || !y.block || y.block.type === 'marble') continue;
        const b = y.block;
        if (b.type === 'drawer' && b.color !== G.color) continue;
        if (b.type === 'oyster' && !b.open) continue;
        if (b.type === 'candle' && b.lit) continue;
        if (b.type === 'piano') { const q = g._bigById(b.big); if (q.seq[q.max - q.hp] !== G.color) continue; }
        if (b.type === 'tower' && g._bigById(b.big).color === G.color) v += 6;
        if (b.type === 'cabinet' && g._bigById(b.big).items.indexOf(G.color) < 0) continue;
        adj.set(b.big || y, b);
      }
    }
    adj.forEach(b => v += need(g, b.type, b.color) ? (b.big ? 4 : 3) : 1.5);
  }
  g._swapCells(m.a, m.b);
  return v;
}
function botMove(g) {
  const list = g.moveList();
  let m = null;
  if (rnd() < 0.2) m = list[Math.floor(rnd() * list.length)];
  else {
    let best = -1e9;
    for (const x of list) { const v = value(g, x) + rnd() * 2; if (v > best) { best = v; m = x; } }
  }
  return m.shape === 'tap' ? g.tap(m.a) : g.swap(m.a, m.b);
}
/* moves used to win, or Infinity */
function play(level, s, cap) {
  seed = 1 + s * 977 % 2147483646;
  const g = Core.create(Object.assign({}, level, { moves: cap }), s);
  while (g.state === 'play') if (!botMove(g).length) throw new Error('bot stuck L' + level.n);
  return g.state === 'won' ? cap - g.moves : Infinity;
}

if (require.main !== module) module.exports = { play, target };
const out = [];
if (require.main === module) for (const level of LEVELS) {
  if (ONLY && level.n !== ONLY) continue;
  const range = (args.find(a => a.startsWith('--range=')) || '=1-1e9').split('=')[1].split('-');
  if (level.n < +range[0] || level.n > +range[1]) continue;
  const cap = TUNE ? 90 : level.moves;
  const used = [];
  for (let i = 0; i < GAMES; i++) used.push(play(level, 5000 + i, cap));
  const rate = used.filter(u => u <= level.moves).length / GAMES;
  let line = `L${level.n} moves ${level.moves} win ${(rate * 100).toFixed(0)}% (target ${Math.round(target(level.n) * 100)}%)`;
  if (TUNE) {
    used.sort((a, b) => a - b);
    line += ` -> moves ${used[Math.min(GAMES - 1, Math.floor(target(level.n) * GAMES))]}`;
  }
  console.log(line);
  out.push(`L${level.n}:${(rate * 100).toFixed(0)}`);
}
if (require.main === module) console.log(out.join(' '));
