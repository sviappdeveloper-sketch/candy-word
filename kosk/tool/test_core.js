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
const snap = g => ({ cells: clone(g.cells), big: clone(g.big), moves: g.moves, goals: clone(g.goals), coins: g.coins, cats: clone(g.cats), mosaics: clone(g.mosaics), water: g.water });
const locked = x => !!(x.ivy || x.web || x.glass || x.veil || x.cat);
const seenEv = {};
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
    if (falls.length && !step.some(e => e.ev === 'rotate' || e.ev === 'belt' || e.ev === 'warp')) assert.strictEqual(falls.length, step.length, 'gravity step is pure');
    const lifted = new Map();
    for (const e of falls) if (e.ev === 'move') {
      const x = cell(e.path[0]);
      assert(x.piece && x.piece.id === e.id, 'move source mismatch');
      assert(!locked(x), 'locked piece moved');
      lifted.set(e.id, x.piece); x.piece = null;
    }
    const lastT = {};
    for (const e of step) {
      seenEv[e.ev] = (seenEv[e.ev] || 0) + 1;
      if (e.t !== undefined) assert(e.t >= 0);
      const k = e.ev.startsWith('block') ? 'b' + e.at : e.ev === 'goal' ? 'g' + e.index : ['clear', 'morph', 'spawnSpecial'].includes(e.ev) ? 'p' + e.id : null;
      if (k) { assert(!(e.t < lastT[k]), 't order ' + k); lastT[k] = e.t; }
      switch (e.ev) {
        case 'swap': if (!e.back) { const a = cell(e.a), b = cell(e.b), p = a.piece; a.piece = b.piece; b.piece = p; } break;
        case 'clear': { const x = cell(e.at); assert(x.piece && x.piece.id === e.id, 'clear mismatch at ' + e.at); assert.strictEqual(x.piece.kind, e.kind); assert(!locked(x)); assert(e.kind !== 'key', 'key destroyed'); x.piece = null; break; }
        case 'spawnSpecial': {
          const from = new Set(e.from); let n = 0;
          m.cells.forEach(r => r.forEach(x => { if (x && x.piece && from.has(x.piece.id)) { x.piece = null; n++; } }));
          assert.strictEqual(n, from.size, 'spawn sources');
          newPiece(e.at, e.id, e.kind, -1); break;
        }
        case 'morph': { const x = cell(e.at); assert(x.piece && x.piece.id === e.id); x.piece.kind = e.kind; x.piece.color = -1; delete x.piece.timer; break; }
        case 'blockHit': { const x = cell(e.at); assert(x.block && x.block.type === e.type && e.hp > 0 && e.hp === x.block.hp - 1); x.block.hp = e.hp; break; }
        case 'blockGone': { const x = cell(e.at); assert(x.block && x.block.type === e.type && x.block.hp === 1); x.block = null; break; }
        case 'ivyGone': { const x = cell(e.at); assert(x.ivy); x.ivy = 0; break; }
        case 'dustHit': { const x = cell(e.at); assert.strictEqual(e.hp, x.dust - 1); x.dust = e.hp; break; }
        case 'move': { const to = e.path[e.path.length - 1], x = cell(to); assert(!x.piece && !x.block, 'move target ' + to); x.piece = lifted.get(e.id); break; }
        case 'new': assert(e.fromRow < e.at[0]); newPiece(e.at, e.id, e.kind, e.color); if (e.timer !== undefined) cell(e.at).piece.timer = e.timer; break;
        case 'bigHit': case 'bigGone': {
          const b = m.big.find(b => b.id === e.id); assert(b && b.type === e.type, 'big ' + e.id);
          if (e.ev === 'bigHit') assert(e.hp < b.hp && b.hp - e.hp <= (b.type === 'tower' ? 3 : 1), 'big damage');
          else assert(b.hp <= (b.type === 'tower' ? 3 : 1));
          if (e.slot !== undefined) { assert.strictEqual(b.items[e.slot], e.color); b.items[e.slot] = -1; }
          if (e.ev === 'bigHit') b.hp = e.hp;
          else { e.cells.forEach(p => { assert.strictEqual(cell(p).block.big, e.id); cell(p).block = null; }); m.big.splice(m.big.indexOf(b), 1); }
          break;
        }
        case 'candle': { const x = cell(e.at); assert(x.block && x.block.type === 'candle'); x.block.lit = e.lit; break; }
        case 'veilGone': { const x = cell(e.at); assert(x.veil); x.veil = 0; break; }
        case 'flood': m.water = e.rows; break;
        case 'valveHit': { const x = cell(e.at); assert(x.block && x.block.type === 'valve' && e.hp === x.block.hp - 1 && e.hp > 0); x.block.hp = e.hp; break; }
        case 'valveGone': { const x = cell(e.at); assert(x.block && x.block.type === 'valve' && x.block.hp === 1); x.block = null; break; }
        case 'warp': case 'pianoNext': case 'towerColor':
          if (e.ev === 'towerColor') m.big.find(b => b.id === e.id).color = e.color;
          break;
        case 'samovar': { const x = cell(e.at); assert(x.block && x.block.type === 'samovar'); x.block.fill = e.fill; break; }
        case 'carpet': {
          const b = m.big.find(b => b.id === e.id); assert(b && b.type === 'carpet' && e.cells.length === b.hp - 1, 'carpet');
          const keep = new Set(e.cells.map(key));
          m.cells.forEach((row, r) => row.forEach((x, c) => { if (x && x.block && x.block.big === b.id && !keep.has(r + ',' + c)) x.block = null; }));
          b.hp = e.cells.length;
          if (!b.hp) m.big.splice(m.big.indexOf(b), 1); else if (b.h === 1 && !b.upright) b.w = b.hp; else b.h = b.hp;
          break;
        }
        case 'mosaicFound': { const q = m.mosaics.find(q => q.id === e.id); assert(q && !q.found); e.cells.forEach(p => assert(!cell(p).dust)); q.found = true; break; }
        case 'cat': {
          const k = m.cats.find(k => k.id === e.id); assert(k && k.r === e.from[0] && k.c === e.from[1], 'cat position');
          if (key(e.from) === key(e.to)) {
            assert.strictEqual(e.hp, k.hp - 1); k.hp = e.hp;
            if (!e.hp) { cell(e.to).cat = 0; m.cats.splice(m.cats.indexOf(k), 1); }
          } else { const y = cell(e.to); assert(y.piece && !locked(y)); cell(e.from).cat = 0; y.cat = e.id; k.r = e.to[0]; k.c = e.to[1]; }
          break;
        }
        case 'webNew': { const x = cell(e.at); assert(x.piece && !locked(x)); x.web = 1; break; }
        case 'webGone': { const x = cell(e.at); assert(x.web); x.web = 0; break; }
        case 'glassHit': { const x = cell(e.at); assert(e.hp > 0 && e.hp === x.glass - 1); x.glass = e.hp; break; }
        case 'glassGone': { const x = cell(e.at); assert.strictEqual(x.glass, 1); x.glass = 0; break; }
        case 'keyOut': { const x = cell(e.at); assert(x.exit && x.piece && x.piece.id === e.id && x.piece.kind === 'key'); x.piece = null; break; }
        case 'tick': case 'clockRing': {
          let pc = null; m.cells.forEach(r => r.forEach(x => { if (x && x.piece && x.piece.id === e.id) pc = x.piece; }));
          assert(pc && pc.timer !== undefined, 'tick on missing clock');
          if (e.ev === 'tick') pc.timer = e.left;
          break;
        }
        case 'oyster': { const x = cell(e.at); assert(x.block.type === 'oyster' && x.block.open !== e.open); x.block.open = e.open; break; }
        case 'boss': e.at.forEach(p => {
          const x = cell(p);
          if (e.drop === 'web') x.web = 1; else if (e.drop === 'glass') x.glass = 1;
          else if (e.drop === 'veil') x.veil = 1; else if (e.drop === 'clock') x.piece.timer = e.timer;
          else { assert(!x.piece && !x.block); x.block = { type: 'crate', hp: 1, max: 1 }; }
        }); break;
        case 'rotate': assert(e.ids.length === 4); break;
        case 'belt': break;
        case 'shuffle': {
          const by = new Map(), ids = Object.keys(e.map);
          m.cells.forEach(r => r.forEach(x => { if (x && x.piece && e.map[x.piece.id]) { by.set(String(x.piece.id), x.piece); x.piece = null; } }));
          assert.strictEqual(by.size, ids.length);
          ids.forEach(id => { const x = cell(e.map[id]); assert(!x.piece && !x.block); x.piece = by.get(id); });
          break;
        }
        case 'goal': { const t = m.goals[e.index].type;
          assert(e.left === m.goals[e.index].left - 1 || (t === 'web' && e.left > m.goals[e.index].left) || t === 'candle' || (['tower', 'piano'].includes(t) && e.left < m.goals[e.index].left), 'goal step ' + t); } m.goals[e.index].left = e.left; break;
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
    if (x.portal && x.portal.end === 'b') {
      const a = g.portals[x.portal.i].a, src = g.cells[a[0]][a[1]];
      assert(!(src.piece && !locked(src)), 'piece could warp into ' + r + ',' + c);
      continue;
    }
    assert(y >= 0, 'empty entry cell ' + r + ',' + c);
    const up = g.cells[y][c];
    assert(!(up.piece && !locked(up)), 'piece could fall into ' + r + ',' + c);
    for (const dc of [-1, 1]) {
      const d = g.cells[r - 1] && g.cells[r - 1][c + dc];
      assert(!(d && d.piece && !locked(d)), 'piece could slide into ' + r + ',' + c);
    }
  }
}

function invariants(g) {
  noFillable(g);
  assert.strictEqual(g._findGroups().length, 0, 'unresolved match at rest');
  for (const goal of g.goals) {
    assert(goal.left >= 0 && (goal.left <= goal.total || goal.type === 'web'));
    const on = f => g.cells.flat().filter(x => x && x.piece && f(x.piece)).length;
    if (goal.type === 'candle') assert(goal.left === 0 || goal.left === g._countOnMap('candle'), 'candle goal');
    else if (goal.type === 'key') assert(on(p => p.kind === 'key') <= goal.left, 'too many keys');
    else if (goal.type === 'clock') assert(on(p => p.timer !== undefined) <= goal.left, 'too many clocks');
    else if (goal.type !== 'color') assert.strictEqual(goal.left, g._countOnMap(goal.type, goal.color), 'goal ' + goal.type);
  }
  const ids = new Set();
  g.cells.forEach(r => r.forEach(x => {
    if (!x) return;
    assert(!(x.block && (x.piece || locked(x))));
    if (locked(x)) assert(x.piece && x.piece.kind === 'gem', 'lock without gem');
    if (x.cat) assert(g.cats.some(k => k.id === x.cat), 'stray cat');
    if (x.turn !== undefined || x.belt) assert(!x.block && !locked(x), 'block or lock on a mover');
    if (x.piece) {
      assert(!ids.has(x.piece.id)); ids.add(x.piece.id);
      assert(x.piece.kind === 'gem' ? x.piece.color >= 0 && x.piece.color < g.colors : x.piece.color === -1);
      if (x.piece.timer !== undefined) assert(x.piece.timer > 0 && x.piece.kind === 'gem');
    }
  }));
  for (const b of g.big) {
    assert(b.hp > 0);
    for (let i = 0; i < b.h; i++) for (let j = 0; j < b.w; j++) assert.strictEqual(g.cells[b.r + i][b.c + j].block.big, b.id);
    if (b.items) assert.strictEqual(b.items.filter(c => c >= 0).length, b.hp);
  }
}

function check(g, action) {
  const m = snap(g);
  const steps = action();
  replay(m, steps);
  assert.deepStrictEqual(m.cells, clone(g.cells), 'mirror cells');
  assert.deepStrictEqual(m.big, clone(g.big), 'mirror clusters');
  assert.deepStrictEqual(m.cats, clone(g.cats), 'mirror cats');
  assert.deepStrictEqual(m.mosaics, clone(g.mosaics), 'mirror mosaics');
  assert.strictEqual(m.water, g.water, 'mirror water');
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
    if (!level) continue;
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
          assert.strictEqual(g.moves, Math.max(0, before - 1 - 3 * evs(steps, 'clockRing').length));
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
  if (LEVELS.length >= 100) for (const k of ['bigHit', 'bigGone', 'webNew', 'webGone', 'glassHit', 'glassGone', 'keyOut', 'tick', 'clockRing', 'oyster', 'boss', 'rotate', 'belt']
    .concat(LEVELS.length >= 200 ? ['candle', 'veilGone', 'flood', 'valveGone', 'warp', 'pianoNext', 'samovar', 'carpet', 'mosaicFound', 'cat', 'towerColor'] : [])) assert(seenEv[k], 'fuzz never saw ' + k);
}

/* ---------- unit tests ---------- */
/* stable background with no matches and (usually) no accidental shapes */
const BG = ['01230123', '23012301', '01230123', '23012301', '01230123', '23012301', '01230123', '23012301'];
function board(edits, extra) {
  const lv = Object.assign({ n: 0, moves: 10, colors: 5, map: BG.map(s => s.replace(/./g, '.')), goals: [{ type: 'color', color: 0, n: 999 }] }, extra);
  const g = Core.create(lv, 3);
  g.cells.forEach((row, r) => row.forEach((x, c) => { if (x && x.piece && x.piece.kind === 'gem') x.piece.color = +BG[r][c]; }));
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
/* ---------- V2 elements ---------- */
const EMPTY = () => BG.map(() => '........');
function v2(rows, goals, extra, edits) {
  const map = EMPTY();
  for (const [r, str] of Object.entries(rows)) map[r] = str;
  const g = board([], Object.assign({ map, goals }, extra));
  for (const [r, c, v] of edits || []) { const p = g.cells[r][c].piece; if (typeof v === 'number') p.color = v; else { p.kind = v; p.color = -1; } }
  return g;
}
test('safe: once per fire event and per match step', () => {
  const g = v2({ 6: '..KK....', 7: '..KK....' }, [{ type: 'safe' }]);
  check(g, () => g.booster('rowblast', [7, 0]));
  assert.strictEqual(g.big[0].hp, 5);
  check(g, () => g.booster('hammer', [6, 2]));
  assert.strictEqual(g.big[0].hp, 4);
  for (let i = 0; i < 4; i++) check(g, () => g.booster('hammer', [6, 3]));
  assert.strictEqual(g.big.length, 0); assert.strictEqual(g.state, 'won');
  const h = v2({ 6: '..KK....', 7: '..KK....' }, [{ type: 'safe' }], {}, [[5, 1, 4], [5, 2, 4], [4, 3, 4], [5, 3, 0]]);
  const s = check(h, () => h.swap([4, 3], [5, 3]));
  assert.strictEqual(evs([s[1]], 'bigHit').length, 1);
});
test('cabinet: colour match takes its object, effects take one', () => {
  const g = v2({ 6: '..CC....', 7: '..CC....' }, [{ type: 'cabinet' }], { cabinets: [[4, 1, 2, 3]] }, [[5, 1, 4], [5, 2, 4], [4, 3, 4], [5, 3, 0]]);
  assert.strictEqual(g.goals[0].total, 4);
  const s = check(g, () => g.swap([4, 3], [5, 3]));
  const h = evs([s[1]], 'bigHit');
  assert.strictEqual(h.length, 1); assert.strictEqual(h[0].color, 4); assert.strictEqual(h[0].slot, 0);
  while (g.big.length) check(g, () => g.booster('rowblast', [7, 0]));
  assert.strictEqual(g.state, 'won');
});
test('chandelier: hp goal', () => {
  const g = v2({ 2: '..XXX...', 3: '..XXX...', 4: '..XXX...' }, [{ type: 'chandelier' }]);
  assert.strictEqual(g.goals[0].total, 30);
  check(g, () => g.booster('rowblast', [3, 0]));
  assert.strictEqual(g.big[0].hp, 29); assert.strictEqual(g.goals[0].left, 29);
  g.big[0].hp = 1; g.goals[0].left = 1;
  check(g, () => g.booster('hammer', [2, 2]));
  assert.strictEqual(g.state, 'won');
});
test('boss drops every third move, by phase', () => {
  for (const [hp, drop] of [[30, 'web'], [20, 'crate'], [10, 'glass']]) {
    const g = v2({ 2: '..XXX...', 3: '..XXX...', 4: '..XXX...' }, [{ type: 'chandelier' }], { moves: 50 }, [[7, 0, 4], [7, 1, 4], [6, 2, 4]]);
    g.big[0].hp = hp; g.goals[0].left = hp;
    let seen = null;
    for (let i = 0; i < 3; i++) { const h = g.hint(); const s = check(g, () => h.shape === 'tap' ? g.tap(h.a) : g.swap(h.a, h.b)); if (i < 2) assert.strictEqual(evs(s, 'boss').length, 0); seen = evs(s, 'boss')[0] || seen; }
    if (g.big.length && g.big[0].hp === hp) assert.strictEqual(seen.drop, drop);
    assert(seen);
  }
});
test('web: unlocks by effect, spreads only after a move that clears none', () => {
  const g = v2({ 0: 'w.......' }, [{ type: 'web' }], {}, [[7, 0, 4], [7, 1, 4], [6, 2, 4]]);
  let s = check(g, () => g.swap([6, 2], [7, 2]));
  if (g.cells[0][0].web) { assert.strictEqual(evs(s, 'webNew').length, 1); assert.strictEqual(g.goals[0].left, 2); }
  s = check(g, () => g.booster('rowblast', [0, 0]));
  assert(evs(s, 'webGone').length >= 1); assert.strictEqual(evs(s, 'webNew').length, 0);
  const h = v2({ 7: 'w.......' }, [{ type: 'web' }]);
  assert(check(h, () => h.swap([7, 0], [6, 0]))[0][0].back);
  assert.deepStrictEqual(h.tap([7, 0]), []);
});
test('web never fills the board; a locked board is cleansed', () => {
  const g = v2({}, [{ type: 'color', color: 0, n: 999 }, { type: 'web' }]);
  g.cells.flat().forEach(x => { x.web = 1; }); g.goals[1].left = 64;
  const m = snap(g), steps = [];
  g._shuffle(steps, false);
  replay(m, steps);
  assert.deepStrictEqual(m.cells, clone(g.cells));
  assert(g.hint());
  const h = v2({ 0: 'wwwwwwww', 1: 'wwwwwwww', 2: 'wwwwwwww', 3: 'ww......' }, [{ type: 'web' }]);
  h._webCleared = false;
  const st = []; h._spreadWeb(st); assert.strictEqual(st.length, 0);
});
test('glass: cracks per hit and can be matched in place', () => {
  const g = v2({ 7: 'h.......' }, [{ type: 'glass' }], {}, [[7, 0, 4], [7, 1, 4], [6, 2, 4]]);
  const id = g.cells[7][0].piece.id;
  assert(check(g, () => g.swap([7, 0], [6, 0]))[0][0].back);
  const s = check(g, () => g.swap([6, 2], [7, 2]));
  assert.strictEqual(evs([s[1]], 'glassHit')[0].hp, 2);
  assert(!s[1].some(e => e.ev === 'clear' && e.id === id));
  check(g, () => g.booster('hammer', [7, 0])); check(g, () => g.booster('hammer', [7, 0]));
  assert.strictEqual(g.cells[7][0].glass, 0); assert.strictEqual(g.state, 'won');
});
const EXITS = 'xxxxxxxx';
test('key: not destroyed, collected at an exit, more keys come from the top', () => {
  const g = v2({ 6: 'k.......', 7: EXITS }, [{ type: 'key', n: 3 }], { keyMax: 1 });
  assert.deepStrictEqual(g.booster('hammer', [6, 0]), []);
  check(g, () => g.booster('rowblast', [6, 0]));
  assert.strictEqual(g.cells[6][0].piece.kind, 'key');
  const s = check(g, () => g.booster('hammer', [7, 0]));
  assert.strictEqual(evs(s, 'keyOut').length, 1); assert.strictEqual(g.goals[0].left, 2);
  for (let i = 0; i < 300 && g.state === 'play'; i++) check(g, () => g.booster('rowblast', [7, 0]));
  assert.strictEqual(g.state, 'won');
});
test('key: swappable, and an orb swapped with it still works', () => {
  const g = v2({ 4: '...k....', 7: EXITS }, [{ type: 'key', n: 1 }], {}, [[4, 4, 'orb']]);
  const s = check(g, () => g.swap([4, 4], [4, 3]));
  assert(s[1].filter(e => e.ev === 'clear').length > 10);
  assert(g.cells.flat().some(x => x.piece && x.piece.kind === 'key') || g.goals[0].left === 0);
});
test('clock: ticks each move, rings for 3 moves, counts when cleared', () => {
  const g = v2({ 0: 'c.......' }, [{ type: 'clock', n: 1 }], { timer: 2, moves: 20 }, [[7, 0, 4], [7, 1, 4], [6, 2, 4]]);
  const s = check(g, () => g.swap([6, 2], [7, 2]));
  assert.strictEqual(evs(s, 'tick')[0].left, 1);
  const h = g.hint(), s2 = check(g, () => h.shape === 'tap' ? g.tap(h.a) : g.swap(h.a, h.b));
  if (g.goals[0].left) { assert.strictEqual(evs(s2, 'clockRing').length, 1); assert.strictEqual(g.moves, 15); }
  const k = v2({ 7: 'c.......' }, [{ type: 'clock', n: 2 }]);
  for (let i = 0; i < 200 && k.state === 'play'; i++) check(k, () => k.booster('rowblast', [7, 0]));
  assert.strictEqual(k.state, 'won');
});
test('turntable rotates clockwise after a move, not after a booster', () => {
  const g = v2({ 0: 'TT......', 1: 'TT......' }, [{ type: 'color', color: 0, n: 999 }], {}, [[7, 4, 4], [7, 5, 4], [6, 6, 4]]);
  const id = g.cells[0][0].piece.id;
  assert.strictEqual(evs(check(g, () => g.booster('hammer', [5, 5])), 'rotate').length, 0);
  const s = check(g, () => g.swap([6, 6], [7, 6]));
  assert.strictEqual(evs(s, 'rotate').length, 1);
  assert(evs(s, 'move').some(e => e.id === id && key(e.path[1]) === '0,1'));
});
test('belt advances and wraps', () => {
  const path = [[0, 0], [0, 1], [0, 2], [0, 3]];
  const g = v2({}, [{ type: 'color', color: 0, n: 999 }], { belts: [path] }, [[7, 0, 4], [7, 1, 4], [6, 2, 4]]);
  assert.deepStrictEqual(g.cells[0][3].belt, { i: 0, dir: 'r' });
  const id = g.cells[0][3].piece.id;
  const s = check(g, () => g.swap([6, 2], [7, 2]));
  assert(evs(s, 'move').some(e => e.id === id && e.wrap && key(e.path[1]) === '0,0'));
});
test('oyster: only hit while open, alternates', () => {
  const g = v2({ 7: 'p.......' }, [{ type: 'oyster' }], {}, [[5, 4, 4], [5, 5, 4], [4, 6, 4]]);
  assert.deepStrictEqual(g.booster('hammer', [7, 0]), []);
  check(g, () => g.booster('rowblast', [7, 3]));
  assert.strictEqual(g.cells[7][0].block.hp, 2);
  const h = g.hint(), s = check(g, () => h.shape === 'tap' ? g.tap(h.a) : g.swap(h.a, h.b));
  assert.strictEqual(evs(s, 'oyster')[0].open, true);
  check(g, () => g.booster('hammer', [7, 0])); check(g, () => g.booster('hammer', [7, 0]));
  assert.strictEqual(g.state, 'won');
});
test('specials, combos and finale over every element', () => {
  const rows = { 0: 'wfghc.TT', 1: '......TT', 2: 'KKCCXXX.', 3: 'KKCCXXXo', 4: '....XXXp', 6: 'k.......', 7: EXITS };
  const goals = [{ type: 'web' }, { type: 'glass' }, { type: 'safe' }, { type: 'cabinet' }, { type: 'chandelier' }, { type: 'key', n: 2 }, { type: 'clock', n: 2 }, { type: 'oyster' }];
  const kinds = ['arrowH', 'arrowV', 'prop', 'bomb', 'orb'];
  for (const a of kinds) for (const b of kinds) {
    const g = v2(rows, goals, { belts: [[[5, 2], [5, 3], [5, 4], [5, 5]]] }, [[5, 0, a], [5, 1, b]]);
    check(g, () => g.swap([5, 0], [5, 1]));
    if (g.state === 'play') invariants(g);
  }
  const g = v2(rows, [{ type: 'color', color: 0, n: 1 }], {}, [[7, 0, 4], [7, 1, 4], [6, 2, 4]]);
  g.goals[0].left = 0; g.state = 'won';
  check(g, () => g.finale());
});
/* ---------- V4 elements ---------- */
const MOVE = [[7, 0, 4], [7, 1, 4], [6, 2, 4]];
const doMove = g => { const h = g.hint(); return check(g, () => h.shape === 'tap' ? g.tap(h.a) : g.swap(h.a, h.b)); };
test('candle: lights, burns down, goal latches when all are lit', () => {
  const g = v2({ 4: 'l......l' }, [{ type: 'candle' }, { type: 'color', color: 0, n: 999 }], { moves: 40 }, MOVE);
  check(g, () => g.booster('hammer', [4, 0]));
  assert.strictEqual(g.cells[4][0].block.lit, 4); assert.strictEqual(g.goals[0].left, 1);
  for (let i = 0; i < 4; i++) doMove(g);
  if (g.cells[4][7].block.lit === 0 && !g.cells[4][0].block.lit) assert.strictEqual(g.goals[0].left, 2);
  check(g, () => g.booster('rowblast', [4, 3]));
  assert.strictEqual(g.goals[0].left, 0);
  const lit = g.cells[4][0].block.lit;
  doMove(g);
  assert.strictEqual(g.cells[4][0].block.lit, lit);
});
test('veil: not matchable, lifted by adjacent match or effect', () => {
  const g = v2({ 7: 'u.......' }, [{ type: 'veil' }], {}, MOVE);
  g.cells[7][0].piece.color = 4;
  assert(check(g, () => g.swap([6, 2], [7, 2]))[0][0].back, 'veiled gem matched');
  const h = v2({ 7: '...u....' }, [{ type: 'veil' }], {}, MOVE);
  check(h, () => h.swap([6, 2], [7, 2]));
  assert.strictEqual(h.state, 'won');
});
test('flood: rises every 4 moves, blocks swaps; closing every valve drains', () => {
  const g = v2({ 3: 'V.......' }, [{ type: 'valve' }, { type: 'color', color: 0, n: 999 }], { flood: { every: 2 }, moves: 40 }, MOVE);
  doMove(g); const s = doMove(g);
  assert.strictEqual(evs(s, 'flood')[0].rows, 1);
  assert.deepStrictEqual(g.tap([7, 0]), []);
  assert(g.swap([7, 0], [7, 1])[0][0].back);
  for (let i = 0; i < 12; i++) doMove(g);
  if (g.goals[0].left) assert.strictEqual(g.water, 4);
  for (let i = 0; i < 3; i++) check(g, () => g.booster('hammer', [3, 0]));
  assert.strictEqual(g.water, 0); assert.strictEqual(g.goals[0].left, 0);
});
test('portal: pieces warp from entry to exit', () => {
  const map = ['......', '......', '--....', '......', '......'];
  const g = Core.create({ n: 0, moves: 9, colors: 5, map, portals: [[[1, 0], [3, 0]], [[1, 1], [3, 1]]], goals: [{ type: 'color', color: 0, n: 99 }] }, 5);
  const s = check(g, () => g.booster('rowblast', [4, 0]));
  assert(evs(s, 'warp').length >= 2);
  noFillable(g);
});
test('piano: only the shown colour advances a match; effects advance one step', () => {
  const g = v2({ 5: '....PPP.', 6: '....PPP.' }, [{ type: 'piano' }], {}, [[4, 4, 4], [4, 5, 4], [3, 6, 4]]);
  g.big[0].seq = [4, 1, 2, 3, 0, 1];
  const s = check(g, () => g.swap([3, 6], [4, 6]));
  assert.strictEqual(evs([s[1]], 'pianoNext')[0].color, 1);
  while (g.big.length) check(g, () => g.booster('hammer', [5, 4]));
  assert.strictEqual(g.state, 'won');
});
test('samovar: four hits pour two specials, then restarts', () => {
  const g = v2({ 4: '...m....' }, [{ type: 'color', color: 0, n: 999 }]);
  for (let i = 0; i < 3; i++) check(g, () => g.booster('hammer', [4, 3]));
  assert.strictEqual(g.cells[4][3].block.fill, 3);
  const s = check(g, () => g.booster('hammer', [4, 3]));
  assert.strictEqual(evs(s, 'samovar')[0].spawn.length, 2);
  assert.strictEqual(g.cells[4][3].block.fill, 0);
});
test('carpet: retracts one cell per hit, both ways', () => {
  for (const [rows, at] of [[{ 7: '..QQQ...' }, [7, 2]], [{ 5: 'U.......', 6: 'U.......', 7: 'U.......' }, [5, 0]]]) {
    const g = v2(rows, [{ type: 'carpet' }]);
    assert.strictEqual(g.goals[0].total, 3);
    let s = check(g, () => g.booster('hammer', at));
    assert.strictEqual(evs(s, 'carpet')[0].cells.length, 2);
    while (g.big.length) check(g, () => g.booster('hammer', at));
    assert.strictEqual(g.state, 'won');
  }
});
test('mosaic: found when its cells are clean', () => {
  const g = v2({ 6: '..dd....', 7: '..dd....' }, [{ type: 'mosaic' }], { mosaics: [[6, 2, 2, 2]] });
  check(g, () => g.booster('rowblast', [7, 0]));
  assert.strictEqual(g.goals[0].left, 1);
  for (const p of [[6, 2], [6, 3]]) if (g.cells[p[0]][p[1]].dust) check(g, () => g.booster('hammer', p));
  assert.strictEqual(g.state, 'won');
});
test('cat: locks its gem, hops after a move, three hits send it off', () => {
  const g = v2({ 3: 'a.......' }, [{ type: 'cat' }], { moves: 30 }, MOVE);
  assert.deepStrictEqual(g.tap([3, 0]), []);
  const s = doMove(g);
  assert(evs(s, 'cat').length >= 1);
  while (g.cats.length) check(g, () => g.booster('hammer', [g.cats[0].r, g.cats[0].c]));
  assert.strictEqual(g.state, 'won');
});
test('tower: colour scoring, changing colour, drops', () => {
  const rows = { 1: '..YYY...', 2: '..YYY...', 3: '..YYY...', 4: '..YYY...' };
  const g = v2(rows, [{ type: 'tower' }], { moves: 60 }, MOVE);
  check(g, () => g.booster('hammer', [1, 2]));
  assert.strictEqual(g.big[0].hp, 38); assert.strictEqual(g.goals[0].left, 38);
  let colors = 0, drops = 0;
  for (let i = 0; i < 12 && g.state === 'play'; i++) { const s = doMove(g); colors += evs(s, 'towerColor').length; drops += evs(s, 'boss').length; }
  assert.strictEqual(colors, 4); assert(drops >= 2);
  g.big[0].hp = 2; g.goals[0].left = 2;
  check(g, () => g.booster('hammer', [1, 2]));
  assert.strictEqual(g.state, 'won');
});
test('specials and combos over every V4 element', () => {
  const rows = { 0: 'uua.PPP.', 1: 'V.m.PPP.', 2: 'QQQ.YYYU', 3: 'l.l.YYYU', 4: '.dd.YYYU', 5: '....YYY.' };
  const goals = ['veil', 'cat', 'piano', 'valve', 'carpet', 'tower', 'candle', 'mosaic'].map(type => ({ type }));
  const kinds = ['arrowH', 'arrowV', 'prop', 'bomb', 'orb'];
  for (const a of kinds) for (const b of kinds) {
    const g = v2(rows, goals, { mosaics: [[4, 1, 1, 2]], flood: { every: 1 } }, [[6, 0, a], [6, 1, b]]);
    check(g, () => g.swap([6, 0], [6, 1]));
    if (g.state === 'play') invariants(g);
  }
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
