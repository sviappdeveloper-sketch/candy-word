/* node kosk/tool/sim.js [games=300] [--tune] [--level=N]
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
const TARGET = [0, .97, .96, .95, .94, .92, .80, .76, .72, .68, .35, .60, .58, .55, .52, .35, .58, .54, .50, .48, .25];

let seed = 99;
const rnd = () => (seed = (seed * 48271) % 2147483647) / 2147483647;

function need(g, type, color) {
  return g.goals.some(x => x.type === type && x.left > 0 && (x.color === undefined || x.color === color));
}
function value(g, m) {
  if (m.shape === 'combo') return 14;
  if (m.shape === 'special') return 5;
  if (m.shape === 'tap') return 4;
  g._swapCells(m.a, m.b);
  let v = { orb: 12, bomb: 8, arrow: 5, prop: 5, three: 0 }[m.shape];
  for (const G of g._findGroups()) {
    const adj = new Set();
    for (const [r, c] of G.cells) {
      const x = g.cells[r][c];
      v += 0.3 + r * 0.04;
      if (need(g, 'color', G.color)) v += 1.5;
      if (x.dust && need(g, 'dust')) v += 2.5;
      if (x.ivy) v += 2;
      for (const [dr, dc] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
        const y = g.cells[r + dr] && g.cells[r + dr][c + dc];
        if (y && y.block && y.block.type !== 'marble' && (y.block.type !== 'drawer' || y.block.color === G.color)) adj.add(y);
      }
    }
    adj.forEach(y => v += need(g, y.block.type, y.block.color) ? 3 : 1.5);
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

const out = [];
for (const level of LEVELS) {
  if (ONLY && level.n !== ONLY) continue;
  const cap = TUNE ? 90 : level.moves;
  const used = [];
  for (let i = 0; i < GAMES; i++) used.push(play(level, 5000 + i, cap));
  const rate = used.filter(u => u <= level.moves).length / GAMES;
  let line = `L${level.n} moves ${level.moves} win ${(rate * 100).toFixed(0)}% (target ${TARGET[level.n] * 100 | 0}%)`;
  if (TUNE) {
    used.sort((a, b) => a - b);
    line += ` -> moves ${used[Math.min(GAMES - 1, Math.floor(TARGET[level.n] * GAMES))]}`;
  }
  console.log(line);
  out.push(`L${level.n}:${(rate * 100).toFixed(0)}`);
}
console.log(out.join(' '));
