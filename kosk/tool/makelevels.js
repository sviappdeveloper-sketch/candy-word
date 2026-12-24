/* Level maker: templates + element mix + auto-tuning + validation, seeded and repeatable.
 *
 *   node kosk/tool/makelevels.js --from=101 --to=200 [--games=100] [--jobs=2] [--seed=1] [--dry]
 *   node kosk/tool/makelevels.js --retune=33,57        keep maps, re-tune moves / colour goals
 *   node kosk/tool/makelevels.js --check               validate every level in js/levels.js
 *
 * Levels outside [from,to] in js/levels.js are kept as they are (1-100 are hand designed). The range is generated,
 * appended/replaced and the file rewritten (its header comment is kept). Nothing depends on a total level count.
 * Recipe: every multiple of 10 is a showcase of ELEMENTS[n/10-1] (table order = debut order); x1, x2 practise it
 * gently; x3-x9 mix older elements. Past the last element the decade cycles through all of them. To add an element,
 * add one row to ELEMENTS (and teach sim.js to value it). Difficulty: target(n) in sim.js; moves come from the bot's
 * quantile, kept in 18..38 by adjusting element density and colour goals. A level that cannot be validated throws.
 */
'use strict';
const fs = require('fs');
const path = require('path');
const { fork } = require('child_process');
const JS = path.join(__dirname, '../app/src/main/assets/js');
const FILE = path.join(JS, 'levels.js');
const Core = require(path.join(JS, 'core.js'));
const { play, target } = require('./sim.js');

/* ---------- board shapes ('#' playable) ---------- */
const SHAPES = {
  salon: ['#########', '#########', '#########', '#########', '#########', '#########', '#########', '#########', '#########'],
  medallion: ['--#####--', '-#######-', '#########', '#########', '#########', '#########', '#########', '-#######-', '--#####--'],
  arch: ['---###---', '-#######-', '#########', '#########', '#########', '#########', '#########', '###---###', '##-----##'],
  hourglass: ['#########', '#########', '-#######-', '--#####--', '--#####--', '--#####--', '-#######-', '#########', '#########'],
  bridge: ['#########', '#########', '#########', '#########', '#########', '#########', '###---###', '##-----##'],
  facade: ['----#----', '---###---', '--#####--', '#########', '#########', '#########', '#########', '#########', '#########'],
  tulip: ['##-###-##', '#########', '#########', '#########', '#########', '-#######-', '--#####--', '---###---', '--#####--'],
  compass: ['---###---', '---###---', '--#####--', '#########', '#########', '#########', '--#####--', '---###---', '---###---'],
  islands: ['####-####', '####-####', '####-####', '####-####', '#########', '####-####', '####-####', '####-####'],
  gate: ['#########', '#########', '#########', '###---###', '###---###', '#########', '#########', '#########'],
  steps: ['###------', '#####----', '#######--', '#########', '#########', '#########', '--#######', '----#####', '------###'],
  frame: ['########', '########', '########', '###--###', '###--###', '########', '########', '########'],
  chevron: ['##-----##', '###---###', '####-####', '#########', '#########', '#########', '####-####', '###---###'],
  hall: ['#######', '#######', '#######', '#######', '#######', '#######', '#######', '#######'],
  drum: ['-######-', '########', '########', '########', '########', '########', '########', '-######-'],
  twin: ['###---###', '####-####', '#########', '#########', '#########', '#########', '####-####', '###---###']
};

/* ---------- elements, in debut order (element i debuts at level (i+1)*10) ----------
 * kind: cluster (w,h,ch,count) | cell (ch, or pick from chs; count) | special placements. goal: false = not a goal. */
const ELEMENTS = [
  { id: 'safe', cluster: [2, 2, 'K'], count: 2 },
  { id: 'web', chs: 'w', count: 7 },
  { id: 'key', count: 2 },
  { id: 'glass', chs: 'ffgh', count: 10 },
  { id: 'turn', cluster: [2, 2, 'T'], count: 3, goal: false },
  { id: 'cabinet', cluster: [2, 2, 'C'], count: 2 },
  { id: 'clock', chs: 'c', count: 5 },
  { id: 'belt', goal: false },
  { id: 'oyster', chs: 'op', count: 5 },
  { id: 'chandelier', cluster: [3, 3, 'X'], count: 1, boss: true },
  { id: 'candle', chs: 'l', count: 3 },
  { id: 'veil', chs: 'u', count: 12 },
  { id: 'flood', goal: 'valve', chs: 'V', count: 3 },
  { id: 'portal', goal: false },
  { id: 'piano', cluster: [3, 2, 'P'], count: 1 },
  { id: 'samovar', chs: 'm', count: 2, goal: false },
  { id: 'carpet', count: 3 },
  { id: 'mosaic', count: 2 },
  { id: 'cat', chs: 'a', count: 2 },
  { id: 'tower', cluster: [3, 4, 'Y'], count: 1, boss: true }
];
const BASICS = [
  { id: 'crate', chs: '1112', count: 12 }, { id: 'vase', chs: 'v', count: 8 }, { id: 'ivy', chs: 'i', count: 8 },
  { id: 'dust', chs: 'ddD', count: 16 }, { id: 'drawer', chs: 'RSEGA', count: 4 }
];

function rng(seed) {
  let s = seed >>> 0;
  const r = () => { s = (s + 0x6D2B79F5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  r.int = n => Math.floor(r() * n);
  r.pick = a => a[r.int(a.length)];
  r.shuffle = a => { a = a.slice(); for (let i = a.length - 1; i > 0; i--) { const j = r.int(i + 1); [a[i], a[j]] = [a[j], a[i]]; } return a; };
  return r;
}

/* ---------- placement ---------- */
const PATTERNS = {
  ring: (r, c, R, C) => -Math.abs(Math.max(Math.abs(r - (R - 1) / 2), Math.abs(c - (C - 1) / 2)) - 2),
  core: (r, c, R, C) => -(Math.abs(r - (R - 1) / 2) + Math.abs(c - (C - 1) / 2)),
  floor: r => r,
  belt: (r, c, R) => -Math.abs(r - Math.floor(R * 0.6)),
  wings: (r, c, R, C) => Math.abs(c - (C - 1) / 2) + r * 0.2,
  diagonals: (r, c, R, C) => -Math.abs(Math.abs(r - (R - 1) / 2) - Math.abs(c - (C - 1) / 2)),
  checker: (r, c) => ((r + c) % 2) + r * 0.05,
  pillars: (r, c) => (c % 3 === 1 ? 1 : 0) + r * 0.05
};

function Board(shape) {
  this.g = shape.map(s => s.split('').map(ch => ch === '#' ? '.' : '-'));
  this.R = this.g.length;
  this.C = this.g[0].length;
  this.no = {}; /* reserved cells: movers, portals */
}
Board.prototype.free = function (r, c) { return r >= 0 && r < this.R && c >= 0 && c < this.C && this.g[r][c] === '.' && !this.no[r + ',' + c]; };
Board.prototype.bottom = function (c) { for (let r = this.R - 1; r >= 0; r--) if (this.g[r][c] !== '-') return r; return -1; };
/* put a w x h block, mirrored when two are wanted */
Board.prototype.cluster = function (w, h, ch, count, rand, centre) {
  const fits = (r, c) => { for (let i = 0; i < h; i++) for (let j = 0; j < w; j++) if (!this.free(r + i, c + j) || (i === 0 && r === 0)) return false; return true; };
  const spots = [];
  for (let r = 1; r + h <= this.R; r++) for (let c = 0; c + w <= this.C; c++) if (fits(r, c)) spots.push([r, c]);
  const put = (r, c) => { for (let i = 0; i < h; i++) for (let j = 0; j < w; j++) this.g[r + i][c + j] = ch; };
  const midR = (this.R - h) / 2, midC = (this.C - w) / 2;
  let order = rand.shuffle(spots);
  if (centre) order.sort((a, b) => Math.abs(a[0] - midR) + Math.abs(a[1] - midC) - Math.abs(b[0] - midR) - Math.abs(b[1] - midC));
  let n = 0;
  for (const [r, c] of order) {
    if (n >= count) break;
    if (!fits(r, c)) continue;
    const m = this.C - w - c;
    put(r, c); n++;
    if (n < count && m !== c && fits(r, m)) { put(r, m); n++; }
  }
  return n;
};
/* k single cells following a pattern, in mirrored pairs */
Board.prototype.cells = function (chs, k, rand, pattern, filter) {
  const score = PATTERNS[pattern], list = [];
  for (let r = 0; r < this.R; r++) for (let c = 0; c < this.C; c++) if (this.free(r, c) && (!filter || filter(r, c))) list.push([r, c, score(r, c, this.R, this.C) + rand() * 0.3]);
  list.sort((a, b) => b[2] - a[2]);
  let n = 0;
  for (const [r, c] of list) {
    if (n >= k) break;
    if (!this.free(r, c)) continue;
    const ch = chs[rand.int(chs.length)], m = this.C - 1 - c;
    this.g[r][c] = ch; n++;
    if (n < k && m !== c && this.free(r, m) && (!filter || filter(r, m))) { this.g[r][m] = ch; n++; }
  }
  return n;
};

/* ---------- element specifics ---------- */
function place(b, lv, el, amount, rand, showcase) {
  const k = Math.max(1, Math.round(el.count * amount));
  const pattern = showcase ? rand.pick(['ring', 'core', 'diagonals']) : rand.pick(Object.keys(PATTERNS));
  const high = (r) => r > 0;
  if (el.id === 'key') {
    for (let c = 0; c < b.C; c++) { const r = b.bottom(c); if (r >= 0) { if (b.g[r][c] !== '.') return false; b.g[r][c] = 'x'; } }
    if (!b.cells('k', Math.min(2, k), rand, 'core', r => r >= 1 && r <= 3)) return false;
    lv.goals.push({ type: 'key', n: Math.max(2, k) });
    return true;
  }
  if (el.id === 'belt') {
    const row = 2 + rand.int(b.R - 4), cols = [];
    for (let c = 0; c < b.C; c++) if (b.free(row, c)) cols.push(c);
    const ring = b.R >= 7 && rand() < 0.5;
    let p = [];
    if (ring) {
      const t = 2, l = 2, bt = b.R - 3, rt = b.C - 3;
      for (let c = l; c <= rt; c++) p.push([t, c]);
      for (let r = t + 1; r <= bt; r++) p.push([r, rt]);
      for (let c = rt - 1; c >= l; c--) p.push([bt, c]);
      for (let r = bt - 1; r > t; r--) p.push([r, l]);
      if (!p.every(q => b.free(q[0], q[1]))) p = [];
    }
    if (!p.length) p = cols.map(c => [row, c]);
    if (p.length < 4) return false;
    if (rand() < 0.5) p.reverse();
    p.forEach(q => { b.no[q[0] + ',' + q[1]] = 1; });
    (lv.belts = lv.belts || []).push(p);
    return true;
  }
  if (el.id === 'carpet') {
    let n = 0, cells = 0;
    for (let tries = 0; tries < 80 && n < k; tries++) {
      const len = 3 + rand.int(3), down = rand() < 0.3;
      const w = down ? 1 : len, h = down ? len : 1;
      const r = 1 + rand.int(b.R - 1), c = rand.int(b.C);
      let ok = r + h <= b.R && c + w <= b.C;
      /* keep a free cell around so runs never merge */
      for (let i = -1; ok && i <= h; i++) for (let j = -1; ok && j <= w; j++) {
        const inside = i >= 0 && i < h && j >= 0 && j < w;
        const y = b.g[r + i] && b.g[r + i][c + j];
        if (inside ? !b.free(r + i, c + j) : (y === 'Q' || y === 'U')) ok = false;
      }
      if (!ok) continue;
      for (let i = 0; i < h; i++) for (let j = 0; j < w; j++) b.g[r + i][c + j] = down ? 'U' : 'Q';
      n++; cells += len;
    }
    if (cells) lv.goals.push({ type: 'carpet' });
    return n > 0;
  }
  if (el.id === 'mosaic') {
    const sizes = [[2, 2], [2, 3], [3, 3]];
    lv.mosaics = [];
    for (let tries = 0; tries < 60 && lv.mosaics.length < Math.max(1, k); tries++) {
      const [h, w] = sizes[rand.int(amount > 0.8 ? 3 : 2)], r = 1 + rand.int(b.R - h), c = rand.int(b.C - w + 1);
      let ok = true;
      for (let i = 0; i < h; i++) for (let j = 0; j < w; j++) if (!b.free(r + i, c + j)) ok = false;
      if (!ok) continue;
      for (let i = 0; i < h; i++) for (let j = 0; j < w; j++) b.g[r + i][c + j] = 'd';
      lv.mosaics.push([r, c, h, w]);
    }
    if (!lv.mosaics.length) return false;
    lv.goals.push({ type: 'mosaic' });
    return true;
  }
  if (el.cluster) {
    const [w, h, ch] = el.cluster;
    const n = b.cluster(w, h, ch, el.boss ? 1 : Math.max(1, Math.round(el.count * Math.max(amount, 0.5))), rand, showcase || el.boss);
    if (!n) return false;
    if (el.goal !== false) lv.goals.push({ type: el.id });
    return true;
  }
  if (el.id === 'portal') return true; /* built into the board shape */
  const count = el.id === 'candle' ? Math.max(2, Math.min(4, k)) : el.id === 'cat' ? Math.min(3, k) : k;
  const chs = el.id === 'drawer' ? 'RSEGA'.slice(0, lv.colors) : el.chs;
  const n = b.cells(chs, count, rand, el.id === 'candle' ? 'core' : pattern, ['cat', 'veil', 'web'].includes(el.id) ? high : null);
  if (!n) return false;
  if (el.id === 'flood') lv.flood = { every: 4 };
  if (el.id === 'clock') { lv.goals.push({ type: 'clock', n: Math.max(n, 4) }); lv.timer = 11; lv.clockMax = Math.max(2, n); }
  else if (el.goal !== false) lv.goals.push({ type: el.goal || el.id });
  return true;
}

/* upper-left wing only drains through hidden passages into the lower-right wing */
function portalBoard(rand) {
  const mirror = rand() < 0.5, gap = 4;
  const shape = [];
  for (let r = 0; r < 9; r++) {
    let s = (r < gap ? '###' : '---') + (r === 0 && rand() < 0.5 ? '-#-' : '###') + (r > gap ? '###' : '---');
    if (mirror) s = s.split('').reverse().join('');
    shape.push(s);
  }
  const b = new Board(shape), pairs = [];
  for (let i = 0; i < 3; i++) {
    const a = [gap - 1, mirror ? 8 - i : i], z = [gap + 1, mirror ? 2 - i : 6 + i];
    pairs.push([a, z]);
    b.no[a] = 1; b.no[z] = 1;
  }
  return { b, pairs };
}

/* ---------- recipe ---------- */
function recipe(n, rand) {
  const d = Math.floor(n / 10), pos = n % 10, last = ELEMENTS.length;
  const debuted = ELEMENTS.slice(0, Math.min(last, d));
  const mixable = debuted.filter(e => !e.boss).concat(BASICS);
  const featured = pos === 0 ? ELEMENTS[(d - 1) % last] : d >= 1 && d <= last && !ELEMENTS[d - 1].boss ? ELEMENTS[d - 1] : rand.pick(mixable);
  const use = [featured];
  let extra = pos === 0 ? (featured.boss ? 0 : 1 + rand.int(2)) : pos <= 2 ? 0 : 1 + rand.int(pos >= 6 ? 3 : 2);
  const pool = rand.shuffle(mixable);
  const clash = (a, c) => a === c || (a.cluster && c.cluster && a.cluster[0] + c.cluster[0] > 5) || (a.id === 'portal' || c.id === 'portal') && [a.id, c.id].some(x => ['key', 'turn', 'belt', 'cabinet', 'piano', 'safe', 'carpet', 'mosaic'].includes(x)) || [a.id, c.id].sort().join() === 'flood,key';
  for (const e of pool) { if (extra <= 0) break; if (use.every(u => !clash(u, e))) { use.push(e); extra--; } }
  return { use, featured };
}

function build(n, seed, amount, goalScale, extraColor) {
  const rand = rng(seed * 1000003 + n * 7919);
  const { use, featured } = recipe(n, rand);
  const showcase = n % 10 === 0;
  const lv = { n, moves: 30, colors: n > 30 && rand() < 0.3 ? 6 : 5, map: null, goals: [] };
  if (n % 10 === 0) lv.hard = n % 50 === 0 ? 2 : 1; else if (n % 10 === 5) lv.hard = 1;
  if (featured.boss || use.some(e => e.id === 'key')) lv.colors = 5;
  let b;
  if (use.some(e => e.id === 'portal')) { const p = portalBoard(rand); b = p.b; lv.portals = p.pairs; }
  else {
    const names = Object.keys(SHAPES);
    let name = names[(n * 7 + rand.int(3)) % names.length];
    if (featured.boss) name = rand.pick(['salon', 'medallion']);
    else if (showcase) name = rand.pick(['salon', 'medallion', 'facade', 'arch', 'drum']);
    b = new Board(SHAPES[name]);
  }
  /* structural pieces first, loose ones after */
  const rank = e => e.id === 'key' ? 0 : e.boss || e.cluster ? 1 : ['mosaic', 'belt', 'carpet'].includes(e.id) ? 2 : 3;
  for (const e of use.slice().sort((x, y) => rank(x) - rank(y))) {
    const ok = place(b, lv, e, amount * (e === featured ? 1 : 0.6), rand, showcase && e === featured);
    if (!ok && e === featured) return null;
  }
  const want = featured.boss ? 0 : lv.goals.length === 0 ? 2 : lv.goals.length === 1 && rand() < 0.6 ? 1 : 0;
  const colors = rand.shuffle([...Array(lv.colors).keys()]);
  for (let i = 0; i < want + extraColor; i++) lv.goals.push({ type: 'color', color: colors[i % lv.colors], n: Math.round((22 + rand.int(14)) * goalScale) });
  lv.map = b.g.map(row => row.join(''));
  return lv;
}

/* ---------- validation ---------- */
function validate(lv) {
  if (lv.map.length > 9 || lv.map.some(s => s.length > 9 || s.length !== lv.map[0].length)) throw new Error('size');
  const g = Core.create(lv, 1);
  if (!lv.goals.length || g.goals.some(x => !x.total)) throw new Error('empty goal');
  if (!g.hint()) throw new Error('no move');
  if (lv.goals.some(x => x.type === 'key')) for (let c = 0; c < g.cols; c++) if (g.cells.some(r => r[c]) && !g._exitBelow(c)) throw new Error('column without exit ' + c);
  const fed = [];
  for (let r = 0; r < g.rows; r++) {
    fed.push([]);
    for (let c = 0; c < g.cols; c++) {
      const x = g.cells[r][c];
      if (!x || (x.block && (x.block.type === 'marble' || x.block.type === 'samovar'))) continue;
      let y = r - 1;
      while (y >= 0 && !g.cells[y][c]) y--;
      if (x.portal && x.portal.end === 'b') { const a = g.portals[x.portal.i].a; fed[r][c] = !!fed[a[0]][a[1]]; }
      else fed[r][c] = y < 0 || !!fed[y][c] || !!(fed[r - 1] && (fed[r - 1][c - 1] || fed[r - 1][c + 1]));
      if (!fed[r][c]) throw new Error('unreachable cell ' + r + ',' + c);
    }
  }
}

/* moves needed for the target win rate */
function measure(lv, games) {
  const u = [];
  for (let i = 0; i < games; i++) u.push(play(lv, 5000 + i, 60));
  u.sort((a, b) => a - b);
  return Math.min(60, u[Math.floor(target(lv.n) * games)]);
}
const MIN = 18, MAX = 38;
const off = m => m < MIN ? MIN - m : m > MAX ? m - MAX : 0;

function make(n, seed, games) {
  let amount = 1, goalScale = 1, extra = 0, best = null, variant = 0;
  for (let it = 0; it < 12; it++) {
    const lv = build(n, seed + variant * 31, amount, goalScale, extra);
    if (!lv) { variant++; continue; }
    try { validate(lv); lv.moves = measure(lv, Math.min(games, 40)); } catch (e) { variant++; continue; }
    if (!best || off(lv.moves) < off(best.moves)) best = lv;
    if (!off(lv.moves)) break;
    if (lv.moves > MAX) { amount *= 0.75; goalScale *= 0.85; if (it % 4 === 3) { variant++; amount = 0.7; } }
    else if (amount < 1.5) amount *= 1.25;
    else { extra++; goalScale *= 1.15; }
  }
  if (!best) throw new Error('L' + n + ': no valid layout');
  retune(best, games);
  return best;
}
/* final move count on more games; colour goals absorb what moves cannot */
/* at most 4 goals and one per colour: surplus colour counts are folded into the others */
function tidy(lv) {
  const goals = [];
  for (const g of lv.goals) {
    const colour = goals.filter(x => x.type === 'color');
    const same = colour.find(x => x.color === g.color);
    if (g.type !== 'color') goals.push(g);
    else if (same) same.n += g.n;
    else if (goals.length < 4) goals.push(g);
    else if (colour.length) colour[colour.length - 1].n += g.n;
  }
  lv.goals = goals;
}
function retune(lv, games) {
  for (let it = 0; it < 3; it++) {
    tidy(lv);
    const m = measure(lv, games);
    const colour = lv.goals.filter(g => g.type === 'color');
    if (it < 2 && off(m) && colour.length) colour.forEach(g => { g.n = Math.max(8, Math.round(g.n * (m < MIN ? 1.35 : 0.75))); });
    else if (it < 2 && m < MIN) lv.goals.push({ type: 'color', color: lv.n % lv.colors, n: (MIN - m) * 3 + 14 });
    else { lv.moves = Math.max(12, m); return lv; }
  }
  tidy(lv);
  return lv;
}

/* ---------- file ---------- */
const load = () => { delete require.cache[FILE]; return require(FILE); };
const lit = v => JSON.stringify(v).replace(/"(\w+)":/g, '$1:').replace(/"/g, "'");
function save(levels) {
  const src = fs.readFileSync(FILE, 'utf8'), head = src.slice(0, src.indexOf('var LEVELS'));
  const out = levels.map(l => {
    const { n, moves, colors, hard, map, goals, ...rest } = l;
    let s = `  { n: ${n}, moves: ${moves}, colors: ${colors}, ${hard ? 'hard: ' + hard + ', ' : ''}\n    map: ${lit(map)},\n    goals: ${lit(goals)}`;
    for (const k in rest) s += `,\n    ${k}: ${lit(rest[k])}`;
    return s + ' }';
  });
  fs.writeFileSync(FILE, head + 'var LEVELS = [\n' + out.join(',\n') + "\n];\nif (typeof module !== 'undefined' && module.exports) module.exports = LEVELS;\n");
}

function main() {
  const arg = k => { const a = process.argv.find(x => x.startsWith('--' + k + '=')); return a && a.split('=')[1]; };
  const games = +(arg('games') || 100), jobs = +(arg('jobs') || 2), seed = +(arg('seed') || 1);
  const levels = load().slice();
  if (process.argv.includes('--check')) {
    levels.forEach((l, i) => { try { if (l.n !== i + 1) throw new Error('order'); validate(l); } catch (e) { console.log('L' + l.n + ' ' + e.message); process.exitCode = 1; } });
    console.log(levels.length + ' levels checked');
    return;
  }
  let list = (arg('retune') || '').split(',').filter(Boolean).map(Number);
  const tuning = list.length > 0;
  if (!tuning) for (let n = +arg('from'); n <= +arg('to'); n++) list.push(n);
  if (!list.length) return console.log('nothing to do: see the header of this file');
  if (!tuning && list[0] > levels.length + 1) throw new Error('gap after level ' + levels.length);
  /* results are cached so an interrupted run resumes */
  const cache = path.join(require('os').tmpdir(), `makelevels-${seed}-${games}.json`);
  let done = {};
  try { if (!tuning) done = JSON.parse(fs.readFileSync(cache)); } catch (e) { /* first run */ }
  const todo = list.filter(n => !done[n]);
  let running = 0;
  const finish = () => {
    list.forEach(n => { if (done[n]) levels[n - 1] = done[n]; });
    if (!process.argv.includes('--dry')) save(levels);
    console.log('written ' + list.length + ' levels, total ' + levels.length);
  };
  const next = w => {
    const n = todo.shift();
    if (n === undefined) { w.kill(); if (!--running) finish(); return; }
    w.send({ n, seed, games, level: tuning ? levels[n - 1] : null });
  };
  if (!todo.length) return finish();
  for (let j = 0; j < Math.min(jobs, todo.length); j++) {
    const w = fork(__filename, ['--worker']);
    running++;
    w.on('message', lv => {
      done[lv.n] = lv;
      if (!tuning) fs.writeFileSync(cache, JSON.stringify(done));
      console.log('L' + lv.n + ' moves ' + lv.moves + ' ' + lv.goals.map(g => g.type).join('+'));
      next(w);
    });
    next(w);
  }
}

if (process.argv.includes('--worker')) process.on('message', m => process.send(m.level ? retune(m.level, m.games) : make(m.n, m.seed, m.games)));
else if (require.main === module) main();
module.exports = { build, validate, ELEMENTS, SHAPES };
