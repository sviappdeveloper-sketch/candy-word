/* node kosk/tool/test_core.js [games]  - rules tests, no dependencies */
'use strict';
const assert = require('assert');
const path = require('path');
const JS = path.join(__dirname, '../app/src/main/assets/js');
const Core = require(path.join(JS, 'core.js'));
const LEVELS = require(path.join(JS, 'levels.js'));

let passed = 0;
function test(name, fn) {
  try { fn(); passed++; } catch (e) { console.error('FAIL ' + name + '\n' + e.stack); process.exitCode = 1; }
}
const clone = o => JSON.parse(JSON.stringify(o));
const snap = g => ({ cells: clone(g.cells), moves: g.moves, goals: clone(g.goals), coins: g.coins });
const key = p => p[0] + ',' + p[1];

/* ---------- mirror: rebuild the board from events only ---------- */
function replay(m, steps) {
  const seen = new Set();
  m.cells.forEach(r => r.forEach(x => { if (x && x.piece) seen.add(x.piece.id); }));
  const cell = p => { const x = m.cells[p[0]] && m.cells[p[0]][p[1]]; assert(x, 'event on a hole ' + p); return x; };
  const newPiece = (at, id, kind, color) => {
    const x = cell(at);
    assert(!x.piece && !x.block, 'placing onto occupied cell ' + at);
    assert(!seen.has(id), 'id reused ' + id);
    seen.add(id);
    x.piece = { id, kind, color };
  };
  for (const step of steps) {
    assert(step.length, 'empty step');
    const falls = step.filter(e => e.ev === 'move' || e.ev === 'new');
    if (falls.length) assert.strictEqual(falls.length, step.length, 'gravity step is pure');
    const lifted = new Map();
    for (const e of falls) if (e.ev === 'move') {
      const x = cell(e.path[0]);
      assert(x.piece && x.piece.id === e.id, 'move source mismatch');
      assert(!x.ivy, 'locked piece moved');
      lifted.set(e.id, x.piece); x.piece = null;
    }
    const lastT = {};
    for (const e of step) {
      if (e.t !== undefined) assert(e.t >= 0);
      const k = e.ev.startsWith('block') ? 'b' + e.at : e.ev === 'goal' ? 'g' + e.index : ['clear', 'morph', 'spawnSpecial'].includes(e.ev) ? 'p' + e.id : null;
      if (k) { assert(!(e.t < lastT[k]), 't order ' + k); lastT[k] = e.t; }
      switch (e.ev) {
        case 'swap': if (!e.back) { const a = cell(e.a), b = cell(e.b), p = a.piece; a.piece = b.piece; b.piece = p; } break;
        case 'clear': { const x = cell(e.at); assert(x.piece && x.piece.id === e.id, 'clear mismatch at ' + e.at); assert.strictEqual(x.piece.kind, e.kind); assert(!x.ivy); x.piece = null; break; }
        case 'spawnSpecial': {
          const from = new Set(e.from); let n = 0;
          m.cells.forEach(r => r.forEach(x => { if (x && x.piece && from.has(x.piece.id)) { x.piece = null; n++; } }));
          assert.strictEqual(n, from.size, 'spawn sources');
          newPiece(e.at, e.id, e.kind, -1); break;
        }
        case 'morph': { const x = cell(e.at); assert(x.piece && x.piece.id === e.id); x.piece.kind = e.kind; x.piece.color = -1; break; }
        case 'blockHit': { const x = cell(e.at); assert(x.block && x.block.type === e.type && e.hp > 0 && e.hp === x.block.hp - 1); x.block.hp = e.hp; break; }
        case 'blockGone': { const x = cell(e.at); assert(x.block && x.block.type === e.type && x.block.hp === 1); x.block = null; break; }
        case 'ivyGone': { const x = cell(e.at); assert(x.ivy); x.ivy = 0; break; }
        case 'dustHit': { const x = cell(e.at); assert.strictEqual(e.hp, x.dust - 1); x.dust = e.hp; break; }
        case 'move': { const to = e.path[e.path.length - 1], x = cell(to); assert(!x.piece && !x.block, 'move target ' + to); x.piece = lifted.get(e.id); break; }
        case 'new': assert(e.fromRow < e.at[0]); newPiece(e.at, e.id, e.kind, e.color); break;
        case 'shuffle': {
          const by = new Map(), ids = Object.keys(e.map);
          m.cells.forEach(r => r.forEach(x => { if (x && x.piece && e.map[x.piece.id]) { by.set(String(x.piece.id), x.piece); x.piece = null; } }));
          assert.strictEqual(by.size, ids.length);
          ids.forEach(id => { const x = cell(e.map[id]); assert(!x.piece && !x.block); x.piece = by.get(id); });
          break;
        }
        case 'goal': assert.strictEqual(e.left, m.goals[e.index].left - 1); m.goals[e.index].left = e.left; break;
        case 'moves': m.moves = e.left; break;
        case 'coins': m.coins += e.add; break;
        case 'fire': assert(e.kind && e.at && Array.isArray(e.targets)); break;
        case 'fly': assert(e.at && e.to); break;
        case 'end': assert(e.state === 'won' || e.state === 'lost'); break;
        default: assert.fail('unknown event ' + e.ev);
      }
    }
  }
}

/* gravity fixed point: no empty cell that could still receive a piece */
function noFillable(g) {
  for (let r = 0; r < g.rows; r++) for (let c = 0; c < g.cols; c++) {
    const x = g.cells[r][c];
    if (!x || x.block || x.piece) continue;
    let y = r - 1;
    while (y >= 0 && !g.cells[y][c]) y--;
    assert(y >= 0, 'empty entry cell ' + r + ',' + c);
    const up = g.cells[y][c];
    assert(!(up.piece && !up.ivy), 'piece could fall into ' + r + ',' + c);
    for (const dc of [-1, 1]) {
      const d = g.cells[r - 1] && g.cells[r - 1][c + dc];
      assert(!(d && d.piece && !d.ivy), 'piece could slide into ' + r + ',' + c);
    }
  }
}

function invariants(g) {
  noFillable(g);
  assert.strictEqual(g._findGroups().length, 0, 'unresolved match at rest');
  for (const goal of g.goals) {
    assert(goal.left >= 0 && goal.left <= goal.total);
    if (goal.type !== 'color') assert.strictEqual(goal.left, g._countOnMap(goal.type, goal.color), 'goal ' + goal.type);
  }
  const ids = new Set();
  g.cells.forEach(r => r.forEach(x => {
    if (!x) return;
    assert(!(x.block && (x.piece || x.ivy)));
    if (x.ivy) assert(x.piece, 'ivy without piece');
    if (x.piece) {
      assert(!ids.has(x.piece.id)); ids.add(x.piece.id);
      assert(x.piece.kind === 'gem' ? x.piece.color >= 0 && x.piece.color < g.colors : x.piece.color === -1);
    }
  }));
}

function check(g, action) {
  const m = snap(g);
  const steps = action();
  replay(m, steps);
  assert.deepStrictEqual(m.cells, clone(g.cells), 'mirror cells');
  assert.strictEqual(m.moves, g.moves);
  assert.deepStrictEqual(m.goals, clone(g.goals), 'mirror goals');
  assert.strictEqual(m.coins, g.coins);
  return steps;
}

/* ---------- random games ---------- */
function randomGames(total) {
  let actions = 0, wins = 0, seed0 = 7;
  const rnd = () => (seed0 = (seed0 * 48271) % 2147483647) / 2147483647;
  const pick = a => a[Math.floor(rnd() * a.length)];
  for (let i = 0; i < total; i++) {
    const level = LEVELS[i % LEVELS.length];
    const g = Core.create(level, 1000 + i, { streak: i % 4, pre: i % 7 === 0 ? ['bomb', 'orb', 'arrow'] : [] });
    let where = 'start';
    try {
      invariants(g);
      assert(g.hint(), 'no move at start');
      let n = 0;
      while (g.state === 'play' && n++ < 80) {
        const roll = rnd();
        const all = g._positions(() => true);
        if (roll < 0.03) { where = 'hammer'; check(g, () => g.booster('hammer', pick(all))); }
        else if (roll < 0.05) { where = 'rowblast'; check(g, () => g.booster('rowblast', pick(all))); }
        else if (roll < 0.07) { where = 'shuffle'; check(g, () => g.booster('shuffle')); }
        else if (roll < 0.10) { where = 'glove'; const a = pick(all); check(g, () => g.booster('glove', a, [a[0], a[1] + 1])); }
        else {
          const list = g.moveList();
          assert(list.length, 'stuck');
          const specials = list.filter(x => x.shape !== 'three');
          const m = specials.length && rnd() < 0.6 ? pick(specials) : pick(list);
          where = m.shape + ' ' + key(m.a) + ' ' + key(m.b);
          const before = g.moves;
          const steps = check(g, () => m.shape === 'tap' ? g.tap(m.a) : g.swap(m.a, m.b));
          assert(steps.length > 1, 'move did nothing');
          assert.strictEqual(g.moves, before - 1);
        }
        actions++;
        if (g.state !== 'won') invariants(g);
        if (g.state === 'lost' && rnd() < 0.3) { where = 'addMoves'; check(g, () => g.addMoves(5)); }
      }
      if (g.state === 'won') {
        wins++;
        invariants(g);
        where = 'finale';
        check(g, () => g.finale());
        assert.strictEqual(g.moves, 0);
        invariants(g);
      }
    } catch (e) {
      e.message = `level ${level.n} seed ${1000 + i} ${where}: ${e.message}`;
      throw e;
    }
  }
  console.log(`random: ${total} games, ${actions} actions, ${wins} wins`);
}

/* ---------- unit tests ---------- */
/* stable background with no matches and (usually) no accidental shapes */
const BG = ['01230123', '23012301', '01230123', '23012301', '01230123', '23012301', '01230123', '23012301'];
function board(edits, extra) {
  const lv = Object.assign({ n: 0, moves: 10, colors: 5, map: BG.map(s => s.replace(/./g, '.')), goals: [{ type: 'color', color: 0, n: 999 }] }, extra);
  const g = Core.create(lv, 3);
  g.cells.forEach((row, r) => row.forEach((x, c) => { if (x && x.piece) x.piece.color = +BG[r][c]; }));
  for (const [r, c, v] of edits) {
    const p = g.cells[r][c].piece;
    if (typeof v === 'number') p.color = v; else { p.kind = v; p.color = -1; }
  }
  return g;
}
const evs = (steps, name) => steps.flat().filter(e => e.ev === name);
const step1 = steps => steps[1];

test('invalid swap returns and costs nothing', () => {
  const g = board([]);
  const s = check(g, () => g.swap([0, 0], [0, 1]));
  assert(s[0][0].back); assert.strictEqual(g.moves, 10);
  assert.deepStrictEqual(g.swap([0, 0], [1, 1]), []);
});
test('match 3', () => {
  const g = board([[7, 0, 4], [7, 1, 4], [6, 2, 4]]);
  const s = check(g, () => g.swap([6, 2], [7, 2]));
  assert.strictEqual(step1(s).filter(e => e.ev === 'clear').length, 3);
  assert.strictEqual(g.moves, 9);
});
const spawnCases = {
  arrowV: [[[7, 0, 4], [7, 1, 4], [6, 2, 4], [7, 3, 4]], [6, 2], [7, 2]],
  arrowH: [[[3, 0, 4], [4, 0, 4], [5, 1, 4], [6, 0, 4]], [5, 1], [5, 0]],
  orb: [[[7, 0, 4], [7, 1, 4], [6, 2, 4], [7, 3, 4], [7, 4, 4]], [6, 2], [7, 2]],
  bomb: [[[7, 0, 4], [7, 1, 4], [6, 2, 4], [5, 2, 4], [4, 2, 4]], [7, 3], [7, 2], [[7, 3, 4], [6, 2, 4]]],
  prop: [[[7, 0, 4], [7, 1, 4], [6, 0, 4], [5, 1, 4]], [5, 1], [6, 1]]
};
for (const [kind, [edits, a, b, more]] of Object.entries(spawnCases)) {
  test('spawn ' + kind, () => {
    let g;
    if (kind === 'bomb') { g = board([[7, 0, 4], [7, 1, 4], [5, 2, 4], [6, 2, 4], [7, 3, 4]]); }
    else g = board(edits);
    const [from, to] = kind === 'bomb' ? [[7, 3], [7, 2]] : [a, b];
    const s = check(g, () => g.swap(from, to));
    const sp = evs(s.slice(0, 2), 'spawnSpecial');
    assert.strictEqual(sp.length, 1, JSON.stringify(sp));
    assert.strictEqual(sp[0].kind, kind);
    assert.deepStrictEqual(sp[0].at, to);
  });
}
const cellsOf = list => new Set(list.map(key));
function tapTargets(kind, at) {
  const g = board([[at[0], at[1], kind]]);
  const s = check(g, () => g.tap(at));
  assert.strictEqual(g.moves, 9);
  return { g, s, fire: evs(s, 'fire')[0] };
}
test('arrows', () => {
  let t = tapTargets('arrowH', [4, 3]);
  assert.strictEqual(t.fire.targets.length, 8); assert(t.fire.targets.every(p => p[0] === 4));
  t = tapTargets('arrowV', [4, 3]);
  assert.strictEqual(t.fire.targets.length, 8); assert(t.fire.targets.every(p => p[1] === 3));
});
test('bomb 5x5', () => assert.strictEqual(tapTargets('bomb', [4, 3]).fire.targets.length, 25));
test('prop hits neighbours and flies to goal colour', () => {
  const g = board([[4, 3, 'prop']]);
  const s = check(g, () => g.tap([4, 3]));
  const fly = evs(s, 'fly');
  assert.strictEqual(fly.length, 1);
  const cleared = s[1].filter(e => e.ev === 'clear');
  assert.strictEqual(cleared.length, 6);
  assert.strictEqual(cleared.find(e => key(e.at) === key(fly[0].to)).color, 0);
});
test('orb tap clears most common colour; orb swap clears that colour', () => {
  let g = board([[4, 3, 'orb']]);
  let s = check(g, () => g.tap([4, 3]));
  let c = s[1].filter(e => e.ev === 'clear' && e.kind === 'gem');
  assert(c.length >= 15 && new Set(c.map(e => e.color)).size === 1);
  g = board([[4, 3, 'orb']]);
  s = check(g, () => g.swap([4, 3], [4, 4]));
  c = s[1].filter(e => e.ev === 'clear' && e.kind === 'gem');
  assert(c.length === 16 && c.every(e => e.color === 0), '' + c.length);
});
function combo(k1, k2) {
  const g = board([[4, 3, k1], [4, 4, k2]]);
  const s = check(g, () => g.swap([4, 3], [4, 4]));
  assert.strictEqual(g.moves, 9);
  return { g, s, fires: evs([s[1]], 'fire') };
}
test('arrow+arrow', () => { const f = combo('arrowH', 'arrowV').fires[0]; assert.strictEqual(f.kind, 'cross'); assert.strictEqual(f.targets.length, 15); });
test('arrow+bomb', () => { const f = combo('arrowH', 'bomb').fires[0]; assert.strictEqual(f.kind, 'cross3'); assert.strictEqual(f.targets.length, 39); });
test('bomb+bomb', () => { const f = combo('bomb', 'bomb').fires[0]; assert.strictEqual(f.kind, 'bomb9'); assert.strictEqual(f.targets.length, 64); });
test('prop+prop flies 3', () => assert.strictEqual(evs([combo('prop', 'prop').s[1]], 'fly').length, 3));
for (const other of ['arrowH', 'bomb']) test('prop+' + other, () => {
  const t = combo('prop', other), fly = evs([t.s[1]], 'fly')[0];
  assert.strictEqual(fly.carry, other);
  assert(t.fires.some(f => f.kind === other && key(f.at) === key(fly.to)));
});
for (const other of ['arrowH', 'bomb', 'prop']) test('orb+' + other, () => {
  const t = combo('orb', other), m = evs([t.s[1]], 'morph');
  assert(m.length >= 15);
  assert(m.every(e => other === 'arrowH' ? e.kind.startsWith('arrow') : e.kind === other));
  assert(t.g.cells.length);
});
test('orb+orb clears everything', () => {
  const t = combo('orb', 'orb');
  assert.strictEqual(t.s[1].filter(e => e.ev === 'clear').length, 64);
});
test('chain: arrow sets off bomb; t grows outward', () => {
  const g = board([[4, 0, 'arrowH'], [4, 5, 'bomb']]);
  const s = check(g, () => g.tap([4, 0]));
  const f = evs(s, 'fire');
  assert.deepStrictEqual(f.map(e => e.kind), ['arrowH', 'bomb']);
  assert(f[1].t > 100);
});
test('crate, vase, drawer colour, marble', () => {
  const map = ['........', '........', '........', '........', '........', '........', '...M....', '1vRE....'];
  const goals = [{ type: 'crate' }, { type: 'vase' }, { type: 'drawer' }];
  const g = board([], { map, goals });
  check(g, () => g.booster('rowblast', [7, 0]));
  assert.strictEqual(g.cells[7][0].block, null);
  assert.strictEqual(g.cells[7][1].block.hp, 1);
  assert.strictEqual(g.cells[7][2].block.hp, 2);
  assert.strictEqual(g.cells[6][3].block.type, 'marble');
  const h = board([], { map: ['........', '........', '........', '........', '........', '........', '........', '.R.E....'], goals: [{ type: 'drawer' }] });
  h.cells[6][0].piece.color = 0; h.cells[6][1].piece.color = 0; h.cells[5][2].piece.color = 0; h.cells[6][2].piece.color = 2;
  h.cells[6][3].piece.color = 3; h.cells[5][3].piece.color = 1;
  const s = check(h, () => h.swap([5, 2], [6, 2]));
  const hits = s[1].filter(e => e.ev === 'blockHit');
  assert.strictEqual(hits.length, 1); assert.strictEqual(hits[0].color, 0);
});
test('ivy: locked, freed by match, piece stays', () => {
  const map = ['........', '........', '........', '........', '........', '........', '........', 'i.......'];
  const g = board([], { map, goals: [{ type: 'ivy' }] });
  g.cells[7][0].piece.color = 4; g.cells[7][1].piece.color = 4; g.cells[6][2].piece.color = 4;
  assert(check(g, () => g.swap([7, 0], [6, 0]))[0][0].back);
  const id = g.cells[7][0].piece.id;
  const s = check(g, () => g.swap([6, 2], [7, 2]));
  assert.strictEqual(evs(s, 'ivyGone').length, 1);
  assert(!s[1].some(e => e.ev === 'clear' && e.id === id));
  assert.strictEqual(g.state, 'won');
});
test('dust layers', () => {
  const map = ['........', '........', '........', '........', '........', '........', '........', 'Dd......'];
  const g = board([], { map, goals: [{ type: 'dust' }] });
  check(g, () => g.booster('rowblast', [7, 0]));
  assert.strictEqual(g.cells[7][0].dust, 1); assert.strictEqual(g.cells[7][1].dust, 0);
  assert.strictEqual(g.goals[0].left, 1);
  check(g, () => g.booster('hammer', [7, 0]));
  assert.strictEqual(g.state, 'won');
});
test('diagonal feed under blockers', () => {
  const map = ['......', '.MMM..', '......', '......'];
  const g = Core.create({ n: 0, moves: 5, colors: 5, map, goals: [{ type: 'color', color: 0, n: 99 }] }, 4);
  const s = check(g, () => g.booster('rowblast', [2, 0]));
  assert(s.flat().some(e => (e.ev === 'move' || e.ev === 'new') && e.path && e.path.some(p => p[1] !== e.path[0][1])));
  noFillable(g);
});
test('boosters cost no moves; glove keeps a matchless swap', () => {
  const g = board([[7, 0, 4], [7, 1, 4], [6, 2, 4]]);
  check(g, () => g.booster('glove', [0, 0], [0, 1]));
  assert.strictEqual(g.cells[0][0].piece.color, 1);
  check(g, () => g.booster('hammer', [3, 3]));
  check(g, () => g.booster('shuffle'));
  assert.strictEqual(g.moves, 10);
  assert.deepStrictEqual(g.booster('nope'), []);
});
test('no-move board is reshuffled for free', () => {
  const g = board([]);
  assert(!g.hint());
  const steps = [];
  const m = snap(g);
  g._shuffle(steps, false);
  replay(m, steps);
  assert.deepStrictEqual(m.cells, clone(g.cells));
  assert(g.hint()); assert.strictEqual(g.moves, 10);
});
test('lose, buy moves', () => {
  const g = board([[7, 0, 4], [7, 1, 4], [6, 2, 4]], { moves: 1 });
  check(g, () => g.swap([6, 2], [7, 2]));
  assert.strictEqual(g.state, 'lost');
  check(g, () => g.addMoves(5));
  assert.strictEqual(g.state, 'play'); assert.strictEqual(g.moves, 5);
});
test('pre-boosters and streak', () => {
  const g = Core.create(LEVELS[0], 9, { pre: ['bomb'], streak: 3 });
  const k = g.cells.flat().filter(x => x && x.piece && x.piece.kind !== 'gem').map(x => x.piece.kind);
  assert.strictEqual(k.length, 4);
  assert.strictEqual(k.filter(x => x === 'bomb').length, 2);
});
test('determinism by seed', () => {
  for (const lv of LEVELS) {
    const run = seed => {
      const g = Core.create(lv, seed), log = [clone(g.cells)];
      for (let i = 0; i < 8 && g.state === 'play'; i++) { const h = g.hint(); log.push(h.shape === 'tap' ? g.tap(h.a) : g.swap(h.a, h.b)); }
      return JSON.stringify(log);
    };
    assert.strictEqual(run(11), run(11));
    assert.notStrictEqual(run(11), run(12));
  }
});
test('levels are well formed', () => {
  LEVELS.forEach((lv, i) => {
    assert.strictEqual(lv.n, i + 1);
    assert(lv.map.length <= 9 && lv.map.every(s => s.length === lv.map[0].length && s.length <= 9), 'size L' + lv.n);
    const g = Core.create(lv, 1);
    g.goals.forEach(goal => assert(goal.total > 0, 'empty goal L' + lv.n));
    g.cells.flat().forEach(x => { if (x && x.block && x.block.color !== undefined) assert(x.block.color < g.colors, 'drawer colour L' + lv.n); });
    g.goals.forEach(goal => { if (goal.color !== undefined) assert(goal.color < g.colors); });
  });
});
test('random games', () => randomGames(+process.argv[2] || 3000));

console.log(passed + ' tests passed' + (process.exitCode ? ', SOME FAILED' : ''));
