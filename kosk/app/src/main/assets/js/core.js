/* Boğaz Köşkü - rules engine. Pure (no DOM), deterministic for a given seed.
 * Positions are [r,c]. Every action returns a list of STEPS (arrays of events); events carry `t` (ms delay inside the step).
 *
 * Renderer notes (piece identity is always `id`):
 *  - swap{a,b,back}: back:true = animate there and back, nothing changes.
 *  - clear{id,at,color,kind}: piece removed (also the special that fires).
 *  - spawnSpecial{id,at,kind,from:[ids]}: the `from` pieces get NO clear event; they merge into `at` and vanish, new piece `id` appears.
 *  - fire{kind,at,t,targets,dir?,area?}: visual only. kind: arrowH arrowV prop bomb orb cross(row+col) cross3(3 rows+3 cols)
 *      bomb9 orbAll orbCombo hammer rowblast. dir 'h'|'v' for arrows; area = blast radius.
 *  - fly{at,to,carry?,t}: propeller flight, ~360ms. carry = special kind it takes along.
 *  - blockHit{hp = remaining, >0}; a destroyed block gets only blockGone.
 *  - dustHit{hp = remaining, may be 0}; ivyGone frees the piece (it stays).
 *  - move{id,path} path includes the start cell. new{id,kind,color,at,fromRow,path?}: `at` is the final cell; it drops in from
 *      row fromRow (may be negative). If path is present (diagonal feed) it starts at the entry cell and ends at `at`.
 *      All move/new events of one step are simultaneous.
 *  - morph{id,kind,at}: piece becomes that special (colour -1).   shuffle{map:{id:[r,c]}}.
 *  V2 (details in CONTRACT.md "V2 Core notes"):
 *  - bigHit{id,type,at,hp,color?,slot?} / bigGone{id,type,cells,color?,slot?}; webNew{at}, webGone{at}, glassHit{at,hp}, glassGone{at}
 *  - keyOut{id,at}; tick{id,left}; clockRing{id,at}; oyster{at,open}; boss{phase,drop,at:[..]}
 *  - rotate{at,ids} / belt{index} share their step with plain move events (a belt wrap move has wrap:true).
 *  - new may carry kind 'key' (color -1) or timer. goal.left may go UP (web).
 *  - goal{index,left,at}, moves{left}, coins{add,at}, end{state}.
 */
(function (root) {
  'use strict';
  var BLOCK_HP = { crate: 1, vase: 2, drawer: 3, marble: 0 };
  var DRAWER_CH = 'RSEGA';
  var MAX_CASCADE = 20;
  var D4 = [[-1, 0], [1, 0], [0, -1], [0, 1]];
  var FLY_MS = 360;
  var BIG = { K: { type: 'safe', h: 2, w: 2, hp: 6 }, C: { type: 'cabinet', h: 2, w: 2, hp: 4 },
    X: { type: 'chandelier', h: 3, w: 3, hp: 30 },
    P: { type: 'piano', h: 2, w: 3, hp: 6 }, Y: { type: 'tower', h: 4, w: 3, hp: 40 }, Q: { type: 'carpet', h: 1 }, U: { type: 'carpet', w: 1 }, T: { type: 'turn', h: 2, w: 2, hp: 0 } };
  var WEB_CAP = 0.4;

  function rng(state) {
    return function () {
      state.s = (state.s + 0x6D2B79F5) | 0;
      var t = state.s;
      t = Math.imul(t ^ (t >>> 15), t | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  function isSpecial(p) { return !!p && p.kind !== 'gem' && p.kind !== 'key'; }
  function isArrow(k) { return k === 'arrowH' || k === 'arrowV'; }
  function isLocked(x) { return !!(x.ivy || x.web || x.glass || x.veil || x.cat); }

  function parseCell(ch) {
    if (ch === '-' || ch === ' ' || ch === undefined) return null;
    var cell = { piece: null, block: null, ivy: 0, dust: 0, web: 0, glass: 0, veil: 0, cat: 0, exit: false };
    if (ch === '1' || ch === '2' || ch === '3') cell.block = { type: 'crate', hp: +ch, max: +ch };
    else if (ch === 'v') cell.block = { type: 'vase', hp: 2, max: 2 };
    else if (ch === 'M') cell.block = { type: 'marble', hp: 0, max: 0 };
    else if (ch === 'o' || ch === 'p') cell.block = { type: 'oyster', hp: 2, max: 2, open: ch === 'o' };
    else if (DRAWER_CH.indexOf(ch) >= 0) cell.block = { type: 'drawer', hp: 3, max: 3, color: DRAWER_CH.indexOf(ch) };
    else if (ch === 'i') cell.ivy = 1;
    else if (ch === 'u') cell.veil = 1;
    else if (ch === 'a') cell.cat = -1;
    else if (ch === 'l') cell.block = { type: 'candle', hp: 1, max: 1, lit: 0 };
    else if (ch === 'm') cell.block = { type: 'samovar', hp: 0, max: 4, fill: 0 };
    else if (ch === 'V') cell.block = { type: 'valve', hp: 3, max: 3 };
    else if (ch === 'w') cell.web = 1;
    else if (ch === 'f' || ch === 'g' || ch === 'h') cell.glass = 'fgh'.indexOf(ch) + 1;
    else if (ch === 'x') cell.exit = true;
    else if (ch === 'd') cell.dust = 1;
    else if (ch === 'D') cell.dust = 2;
    else if (ch === 'j') { cell.ivy = 1; cell.dust = 1; }
    else if (ch !== '.' && ch !== 'k' && ch !== 'c' && !BIG[ch]) throw new Error('bad map char ' + ch);
    return cell;
  }

  function Game(level, seed, opts) {
    var self = this;
    opts = opts || {};
    this.level = level;
    this.seed = seed >>> 0;
    this._rs = { s: this.seed | 0 };
    this._rand = rng(this._rs);
    this._nid = 1;
    this.colors = level.colors || 5;
    this.rows = level.map.length;
    this.cols = Math.max.apply(null, level.map.map(function (s) { return s.length; }));
    this.moves = level.moves;
    this.state = 'play';
    this.coins = 0;
    this.cells = [];
    for (var r = 0; r < this.rows; r++) {
      var row = [];
      for (var c = 0; c < this.cols; c++) row.push(parseCell(level.map[r][c]));
      this.cells.push(row);
    }
    this.big = [];
    this.turns = [];
    this.timerStart = level.timer || 10;
    this.turnNo = 0;
    this._freshLit = {};
    this._parseBig();
    this.cats = [];
    this._positions(function (x, r, c) { if (x.cat) { x.cat = self.cats.length + 1; self.cats.push({ id: x.cat, r: r, c: c, hp: 3 }); } return false; });
    this.water = 0;
    this.flood = level.flood ? { every: level.flood.every || 4, max: level.flood.max || Math.floor(this.rows / 2) } : null;
    this.portals = (level.portals || []).map(function (pr, i) {
      var a = self._at(pr[0][0], pr[0][1]), b = self._at(pr[1][0], pr[1][1]);
      if (!a || !b || a.block || b.block) throw new Error('bad portal ' + i);
      a.portal = { i: i, end: 'a' }; b.portal = { i: i, end: 'b' };
      return { a: pr[0].slice(), b: pr[1].slice() };
    });
    this.mosaics = (level.mosaics || []).map(function (m, i) { return { id: i + 1, r: m[0], c: m[1], h: m[2], w: m[3], found: false }; });
    this.belts = (level.belts || []).map(function (path, i) {
      path.forEach(function (p, k) {
        var x = self._at(p[0], p[1]);
        if (!x || x.block || x.turn !== undefined || isLocked(x)) throw new Error('bad belt cell ' + p);
        var a = k + 1 < path.length ? p : path[k - 1], b = k + 1 < path.length ? path[k + 1] : p;
        x.belt = { i: i, dir: b[0] > a[0] ? 'd' : b[0] < a[0] ? 'u' : b[1] > a[1] ? 'r' : 'l' };
      });
      return path.map(function (p) { return p.slice(); });
    });
    this.goals = level.goals.map(function (g) {
      var n = g.n !== undefined ? g.n : self._countOnMap(g.type, g.color);
      var o = { type: g.type, left: n, total: n };
      if (g.color !== undefined) o.color = g.color;
      return o;
    });
    this._fill();
    var pre = (opts.pre || []).slice();
    var streak = Math.max(0, Math.min(3, opts.streak || 0));
    pre = pre.concat(['arrow', 'bomb', 'orb'].slice(0, streak));
    pre.forEach(function (name) {
      var spots = self._positions(function (x) { return x.piece && !isLocked(x) && x.piece.kind === 'gem' && !x.piece.timer; });
      if (!spots.length) return;
      var p = self._pick(spots);
      var pc = self.cells[p[0]][p[1]].piece;
      pc.kind = name === 'arrow' ? (self._rand() < 0.5 ? 'arrowH' : 'arrowV') : name;
      pc.color = -1;
    });
    if (!this.hint()) this._shuffle([], false);
  }

  var P = Game.prototype;

  P._int = function (n) { return Math.floor(this._rand() * n); };
  P._pick = function (a) { return a[this._int(a.length)]; };
  P._at = function (r, c) { return (r >= 0 && r < this.rows && c >= 0 && c < this.cols) ? this.cells[r][c] : null; };
  P._positions = function (fn) {
    var out = [];
    for (var r = 0; r < this.rows; r++) for (var c = 0; c < this.cols; c++) {
      var x = this.cells[r][c];
      if (x && fn(x, r, c)) out.push([r, c]);
    }
    return out;
  };
  P._countOnMap = function (type, color) {
    var self = this, level = this.level;
    if (type === 'cat') return this.cats.length;
    if (type === 'mosaic') return this.mosaics.filter(function (m) { return !m.found; }).length;
    if (type === 'candle') return this._positions(function (x) { return !!x.block && x.block.type === 'candle' && !x.block.lit; }).length;
    if (type === 'safe' || type === 'cabinet' || type === 'chandelier' || type === 'piano' || type === 'tower' || type === 'carpet')
      return this.big.reduce(function (n, b) { return n + (b.type !== type ? 0 : type === 'safe' ? 1 : b.hp); }, 0);
    if (type === 'key' || type === 'clock') {
      var ch = type === 'key' ? 'k' : 'c';
      return level.map.join('').split(ch).length - 1;
    }
    return this._positions(function (x) {
      if (type === 'ivy') return x.ivy > 0;
      if (type === 'web') return x.web > 0;
      if (type === 'glass') return x.glass > 0;
      if (type === 'veil') return x.veil > 0;
      if (type === 'dust') return x.dust > 0;
      return !!x.block && x.block.type === type && (color === undefined || x.block.color === color);
    }).length;
  };
  P._parseBig = function () {
    var map = this.level.map, done = {}, id = 0, cab = 0;
    for (var r = 0; r < this.rows; r++) for (var c = 0; c < this.cols; c++) {
      var d = BIG[map[r][c]];
      if (!d || done[r * 100 + c]) continue;
      var cells = [], h = d.h, w = d.w, ch0 = map[r][c];
      if (!w) { w = 1; while (map[r][c + w] === ch0) w++; }
      if (!h) { h = 1; while (map[r + h] && map[r + h][c] === ch0) h++; }
      for (var i = 0; i < h; i++) for (var j = 0; j < w; j++) {
        if (!map[r + i] || map[r + i][c + j] !== map[r][c] || done[(r + i) * 100 + c + j]) throw new Error('bad cluster at ' + r + ',' + c);
        done[(r + i) * 100 + c + j] = 1;
        cells.push(this.cells[r + i][c + j]);
      }
      if (d.type === 'turn') {
        var tid = this.turns.length;
        this.turns.push({ r: r, c: c });
        cells.forEach(function (x) { x.turn = tid; });
        continue;
      }
      var hp = d.type === 'carpet' ? h * w : d.hp;
      var b = { id: ++id, type: d.type, r: r, c: c, h: h, w: w, hp: hp, max: hp };
      if (d.type === 'piano') { b.seq = []; while (b.seq.length < hp) b.seq.push(b.seq.length ? (b.seq[b.seq.length - 1] + 1 + this._int(this.colors - 1)) % this.colors : this._int(this.colors)); }
      if (d.type === 'tower') b.color = this._int(this.colors);
      if (d.type === 'carpet' && w === 1 && d.w === 1) b.upright = true;
      if (d.type === 'cabinet') {
        var items = this.level.cabinets && this.level.cabinets[cab++];
        if (!items) {
          var pool = [];
          for (var k = 0; k < this.colors; k++) pool.push(k);
          items = [];
          while (items.length < 4) items.push(pool.splice(this._int(pool.length), 1)[0]);
        }
        b.items = items.slice();
      }
      this.big.push(b);
      cells.forEach(function (x) { x.block = { type: b.type, big: b.id }; });
    }
  };
  P._bigById = function (id) { for (var i = 0; i < this.big.length; i++) if (this.big[i].id === id) return this.big[i]; return null; };
  P._newPiece = function (color) { return { id: this._nid++, kind: 'gem', color: color }; };

  /* would colour `col` at r,c complete a line of 3 or a 2x2 square with what is already there? */
  P._makesMatch = function (r, c, col) {
    var self = this;
    function same(rr, cc) {
      var x = self._at(rr, cc);
      return !!(x && !x.veil && x.piece && x.piece.kind === 'gem' && x.piece.color === col);
    }
    var h = 1, v = 1, i;
    for (i = 1; same(r, c - i); i++) h++;
    for (i = 1; same(r, c + i); i++) h++;
    for (i = 1; same(r - i, c); i++) v++;
    for (i = 1; same(r + i, c); i++) v++;
    if (h >= 3 || v >= 3) return true;
    for (var dr = -1; dr <= 1; dr += 2) for (var dc = -1; dc <= 1; dc += 2)
      if (same(r + dr, c) && same(r, c + dc) && same(r + dr, c + dc)) return true;
    return false;
  };
  P._safeColor = function (r, c) {
    var ok = [];
    for (var k = 0; k < this.colors; k++) if (!this._makesMatch(r, c, k)) ok.push(k);
    return ok.length ? this._pick(ok) : this._int(this.colors);
  };

  P._fill = function () {
    var map = this.level.map;
    for (var attempt = 0; attempt < 200; attempt++) {
      var spots = this._positions(function (x) { return !x.block; }), i, p;
      for (i = 0; i < spots.length; i++) this.cells[spots[i][0]][spots[i][1]].piece = null;
      for (i = 0; i < spots.length; i++) {
        p = spots[i];
        var ch = map[p[0]][p[1]];
        var pc = ch === 'k' ? this._newPiece(-1) : this._newPiece(this._safeColor(p[0], p[1]));
        if (ch === 'k') pc.kind = 'key';
        if (ch === 'c') pc.timer = this.timerStart;
        this.cells[p[0]][p[1]].piece = pc;
      }
      if (!this._findGroups().length && this.hint()) return;
    }
  };

  /* ---------- matching ---------- */
  P._gemColor = function (r, c) {
    var x = this._at(r, c);
    return (x && !x.veil && x.piece && x.piece.kind === 'gem') ? x.piece.color : -1;
  };

  P._findGroups = function () {
    var R = this.rows, C = this.cols, shapes = [], r, c, col, n, i;
    for (r = 0; r < R; r++) for (c = 0; c < C;) {
      col = this._gemColor(r, c); n = 1;
      if (col >= 0) { while (this._gemColor(r, c + n) === col) n++; }
      if (n >= 3) { var a = []; for (i = 0; i < n; i++) a.push([r, c + i]); shapes.push({ type: 'h', cells: a, color: col }); }
      c += n;
    }
    for (c = 0; c < C; c++) for (r = 0; r < R;) {
      col = this._gemColor(r, c); n = 1;
      if (col >= 0) { while (this._gemColor(r + n, c) === col) n++; }
      if (n >= 3) { var b = []; for (i = 0; i < n; i++) b.push([r + i, c]); shapes.push({ type: 'v', cells: b, color: col }); }
      r += n;
    }
    for (r = 0; r < R - 1; r++) for (c = 0; c < C - 1; c++) {
      col = this._gemColor(r, c);
      if (col >= 0 && this._gemColor(r + 1, c) === col && this._gemColor(r, c + 1) === col && this._gemColor(r + 1, c + 1) === col)
        shapes.push({ type: 'sq', cells: [[r, c], [r, c + 1], [r + 1, c], [r + 1, c + 1]], color: col });
    }
    if (!shapes.length) return [];
    var par = shapes.map(function (_, k) { return k; });
    function find(k) { while (par[k] !== k) k = par[k] = par[par[k]]; return k; }
    var owner = {};
    shapes.forEach(function (s, k) {
      s.cells.forEach(function (p) {
        var key = p[0] * 100 + p[1];
        if (owner[key] === undefined) owner[key] = k; else par[find(k)] = find(owner[key]);
      });
    });
    var groups = {}, order = [];
    shapes.forEach(function (s, k) {
      var g = find(k);
      if (!groups[g]) { groups[g] = { color: s.color, shapes: [], cells: [], seen: {} }; order.push(g); }
      var G = groups[g];
      G.shapes.push(s);
      s.cells.forEach(function (p) { var key = p[0] * 100 + p[1]; if (!G.seen[key]) { G.seen[key] = 1; G.cells.push(p); } });
    });
    return order.map(function (g) { return groups[g]; });
  };

  /* what a group makes: {kind|null, at} */
  P._classify = function (G, moved) {
    var self = this, kind = null, pref = null;
    var hs = G.shapes.filter(function (s) { return s.type === 'h'; });
    var vs = G.shapes.filter(function (s) { return s.type === 'v'; });
    var lines = hs.concat(vs);
    var five = lines.filter(function (s) { return s.cells.length >= 5; })[0];
    var cross = null;
    hs.forEach(function (h) {
      vs.forEach(function (v) {
        h.cells.forEach(function (p) {
          v.cells.forEach(function (q) { if (!cross && p[0] === q[0] && p[1] === q[1]) cross = p; });
        });
      });
    });
    var four = lines.filter(function (s) { return s.cells.length === 4; })[0];
    var sq = G.shapes.filter(function (s) { return s.type === 'sq'; })[0];
    if (five) { kind = 'orb'; pref = five.cells[2]; }
    else if (cross) { kind = 'bomb'; pref = cross; }
    else if (four) { kind = four.type === 'h' ? 'arrowV' : 'arrowH'; pref = four.cells[1]; }
    else if (sq) { kind = 'prop'; pref = sq.cells[0]; }
    if (!kind) return { kind: null, at: null };
    var free = G.cells.filter(function (p) { return !isLocked(self.cells[p[0]][p[1]]); });
    function inFree(q) { return free.some(function (p) { return p[0] === q[0] && p[1] === q[1]; }); }
    var at = (moved || []).filter(inFree)[0] || (inFree(pref) ? pref : free[0]);
    return at ? { kind: kind, at: at } : { kind: null, at: null };
  };

  /* ---------- damage ---------- */
  P._goal = function (ctx, type, color, at, t, n) {
    for (var i = 0; i < this.goals.length; i++) {
      var g = this.goals[i];
      if (g.type !== type || g.left <= 0) continue;
      if (g.color !== undefined && g.color !== color) continue;
      g.left = Math.max(0, g.left - (n || 1));
      ctx.ev.push({ ev: 'goal', index: i, left: g.left, at: at.slice(), t: t });
      return;
    }
  };
  P._dust = function (ctx, r, c, t) {
    var x = this.cells[r][c];
    if (!x.dust) return;
    x.dust--;
    ctx.ev.push({ ev: 'dustHit', at: [r, c], hp: x.dust, t: t });
    if (!x.dust) {
      this._goal(ctx, 'dust', undefined, [r, c], t);
      this._checkMosaics(ctx, r, c, t);
    }
  };
  P._checkMosaics = function (ctx, r, c, t) {
    for (var i = 0; i < this.mosaics.length; i++) {
      var m = this.mosaics[i];
      if (m.found || r < m.r || r >= m.r + m.h || c < m.c || c >= m.c + m.w) continue;
      var cells = [], clean = true;
      for (var y = m.r; y < m.r + m.h; y++) for (var x = m.c; x < m.c + m.w; x++) {
        cells.push([y, x]);
        if (this.cells[y][x].dust) clean = false;
      }
      if (!clean) continue;
      m.found = true;
      ctx.ev.push({ ev: 'mosaicFound', id: m.id, cells: cells, t: t });
      this._goal(ctx, 'mosaic', undefined, [r, c], t);
    }
  };
  P._setGoal = function (ctx, type, left, at, t) {
    for (var i = 0; i < this.goals.length; i++) {
      var g = this.goals[i];
      if (g.type !== type || g.left === left) continue;
      g.left = left;
      ctx.ev.push({ ev: 'goal', index: i, left: left, at: at.slice(), t: t });
      return;
    }
  };
  P._hitCat = function (ctx, r, c, t, seen) {
    var x = this.cells[r][c], id = x.cat;
    if (seen) { if (seen['cat' + id]) return; seen['cat' + id] = 1; }
    for (var i = 0; i < this.cats.length; i++) if (this.cats[i].id === id) {
      var k = this.cats[i];
      k.hp--;
      ctx.ev.push({ ev: 'cat', id: id, from: [r, c], to: [r, c], hp: k.hp, t: t });
      if (!k.hp) {
        x.cat = 0;
        this.cats.splice(i, 1);
        this._goal(ctx, 'cat', undefined, [r, c], t);
      }
      return;
    }
  };
  P._unveil = function (ctx, r, c, t) {
    this.cells[r][c].veil = 0;
    ctx.ev.push({ ev: 'veilGone', at: [r, c], t: t });
    this._goal(ctx, 'veil', undefined, [r, c], t);
  };
  P._freeIvy = function (ctx, r, c, t) {
    this.cells[r][c].ivy = 0;
    ctx.ev.push({ ev: 'ivyGone', at: [r, c], t: t });
    this._goal(ctx, 'ivy', undefined, [r, c], t);
  };
  P._removePiece = function (ctx, r, c, t) {
    var x = this.cells[r][c], p = x.piece;
    x.piece = null;
    ctx.ev.push({ ev: 'clear', id: p.id, at: [r, c], color: p.color, kind: p.kind, t: t });
    if (p.kind === 'gem') this._goal(ctx, 'color', p.color, [r, c], t);
    if (p.timer !== undefined) this._goal(ctx, 'clock', undefined, [r, c], t);
    this._dust(ctx, r, c, t);
  };
  /* one hit on whatever locks the piece */
  P._unlock = function (ctx, r, c, t, seen) {
    var x = this.cells[r][c];
    if (x.cat) this._hitCat(ctx, r, c, t, seen);
    else if (x.veil) this._unveil(ctx, r, c, t);
    else if (x.ivy) this._freeIvy(ctx, r, c, t);
    else if (x.web) {
      x.web = 0;
      this._webCleared = true;
      ctx.ev.push({ ev: 'webGone', at: [r, c], t: t });
      this._goal(ctx, 'web', undefined, [r, c], t);
    } else if (x.glass) {
      x.glass--;
      if (x.glass) ctx.ev.push({ ev: 'glassHit', at: [r, c], hp: x.glass, t: t });
      else {
        ctx.ev.push({ ev: 'glassGone', at: [r, c], t: t });
        this._goal(ctx, 'glass', undefined, [r, c], t);
      }
    }
  };
  /* cluster hit. seen = hits already dealt by this match step / fire event. color = matching colour, undefined for effects */
  P._hitBig = function (ctx, at, color, t, seen) {
    var x = this.cells[at[0]][at[1]], b = x.block && this._bigById(x.block.big);
    if (!b) return;
    var key = b.id + (b.type === 'cabinet' && color !== undefined ? ':' + color : '');
    if (seen[key]) return;
    var slot = -1, dmg = 1, i, j;
    if (b.type === 'piano' && color !== undefined && color !== b.seq[b.max - b.hp]) return;
    if (b.type === 'tower') dmg = color === undefined ? 2 : color === b.color ? 3 : 1;
    if (b.type === 'carpet') {
      /* rolls up from the right / bottom end, one cell per hit */
      seen[key] = 1;
      var across = b.h === 1 && (b.w > 1 || !b.upright);
      b.hp--;
      var end = across ? [b.r, b.c + b.hp] : [b.r + b.hp, b.c];
      this.cells[end[0]][end[1]].block = null;
      var left = [];
      for (i = 0; i < b.hp; i++) left.push(across ? [b.r, b.c + i] : [b.r + i, b.c]);
      if (b.hp) { if (across) b.w = b.hp; else b.h = b.hp; }
      else this.big.splice(this.big.indexOf(b), 1);
      ctx.ev.push({ ev: 'carpet', id: b.id, cells: left, t: t });
      this._goal(ctx, 'carpet', undefined, end, t);
      return;
    }
    if (b.type === 'cabinet') {
      var here = (at[0] - b.r) * 2 + (at[1] - b.c);
      if (color !== undefined) slot = b.items.indexOf(color);
      else if (b.items[here] >= 0) slot = here;
      else for (var k = 0; k < 4 && slot < 0; k++) if (b.items[k] >= 0) slot = k;
      if (slot < 0) return;
    }
    seen[key] = 1;
    dmg = Math.min(dmg, b.hp);
    b.hp -= dmg;
    var e = { ev: b.hp > 0 ? 'bigHit' : 'bigGone', id: b.id, type: b.type, at: at.slice(), t: t };
    if (slot >= 0) { e.slot = slot; e.color = b.items[slot]; b.items[slot] = -1; }
    if (b.hp > 0) e.hp = b.hp;
    else {
      e.cells = [];
      for (i = 0; i < b.h; i++) for (j = 0; j < b.w; j++) {
        this.cells[b.r + i][b.c + j].block = null;
        e.cells.push([b.r + i, b.c + j]);
      }
      this.big.splice(this.big.indexOf(b), 1);
    }
    ctx.ev.push(e);
    if (b.type === 'piano' && b.hp > 0) ctx.ev.push({ ev: 'pianoNext', id: b.id, color: b.seq[b.max - b.hp], t: t });
    if (b.type !== 'safe' || b.hp <= 0) this._goal(ctx, b.type, undefined, at, t, dmg);
  };
  P._hitBlock = function (ctx, r, c, t) {
    var x = this.cells[r][c], b = x.block;
    if (!b || b.type === 'marble') return;
    if (b.big) { this._hitBig(ctx, [r, c], undefined, t, ctx.fx || (ctx.fx = {})); return; }
    if (b.type === 'oyster' && !b.open) return;
    if (b.type === 'candle') { this._light(ctx, r, c, t); return; }
    if (b.type === 'samovar') {
      if (b.fill >= b.max) return;
      b.fill++;
      if (b.fill < b.max) ctx.ev.push({ ev: 'samovar', at: [r, c], fill: b.fill, t: t });
      else (ctx.pours || (ctx.pours = [])).push({ at: [r, c], t: t });
      return;
    }
    b.hp--;
    var e = { ev: b.hp > 0 ? 'blockHit' : 'blockGone', type: b.type, at: [r, c], t: t };
    if (b.type === 'valve') e = { ev: b.hp > 0 ? 'valveHit' : 'valveGone', at: [r, c], t: t };
    if (b.hp > 0) e.hp = b.hp;
    if (b.color !== undefined) e.color = b.color;
    ctx.ev.push(e);
    if (b.hp <= 0) {
      x.block = null;
      this._goal(ctx, b.type, b.color, [r, c], t);
      if (b.type === 'valve' && this.water && !this._positions(function (y) { return !!y.block && y.block.type === 'valve'; }).length) {
        this.water = 0;
        ctx.ev.push({ ev: 'flood', rows: 0, t: t + 100 });
      }
    }
  };
  P._candlesOut = function () { return this._positions(function (x) { return !!x.block && x.block.type === 'candle' && !x.block.lit; }).length; };
  P._candlesDone = function () { return this.goals.some(function (g) { return g.type === 'candle' && g.left <= 0; }); };
  P._light = function (ctx, r, c, t) {
    this.cells[r][c].block.lit = 4;
    this._freshLit[r * 100 + c] = 1;
    var left = this._candlesOut();
    ctx.ev.push({ ev: 'candle', at: [r, c], lit: 4, left: left, t: t });
    if (!this._candlesDone()) this._setGoal(ctx, 'candle', left, [r, c], t);
  };
  /* full samovars pour two specials onto plain gems */
  P._pour = function (ctx) {
    var self = this;
    while (ctx.pours && ctx.pours.length) {
      var q = ctx.pours.shift(), spots = this._positions(function (x) { return self._plain(x); }), spawn = [];
      this.cells[q.at[0]][q.at[1]].block.fill = 0;
      for (var i = 0; i < 2 && spots.length; i++) {
        var p = spots.splice(this._int(spots.length), 1)[0], pc = this.cells[p[0]][p[1]].piece;
        pc.kind = ['arrowH', 'arrowV', 'prop', 'bomb'][this._int(4)];
        pc.color = -1;
        spawn.push({ id: pc.id, at: p.slice(), kind: pc.kind });
      }
      ctx.ev.push({ ev: 'samovar', at: q.at, fill: 0, spawn: spawn, t: q.t + 120 });
      spawn.forEach(function (m) { ctx.ev.push({ ev: 'morph', id: m.id, kind: m.kind, at: m.at.slice(), t: q.t + 420 }); });
    }
  };
  /* blocks next to matched cells: one hit per group (clusters: one per step, `seen`) */
  P._hitAdjacent = function (ctx, cells, color, t, seen) {
    var done = {}, self = this;
    cells.forEach(function (p) {
      D4.forEach(function (d) {
        var r = p[0] + d[0], c = p[1] + d[1], x = self._at(r, c), k = r * 100 + c;
        if (!x || done[k]) return;
        if (!x.block) {
          if (x.veil) { done[k] = 1; self._unveil(ctx, r, c, t); }
          else if (x.cat) self._hitCat(ctx, r, c, t, seen);
          return;
        }
        done[k] = 1;
        if (x.block.big) { self._hitBig(ctx, [r, c], color, t, seen); return; }
        if (x.block.type === 'drawer' && x.block.color !== color) return;
        self._hitBlock(ctx, r, c, t);
      });
    });
  };
  /* effect (special / booster) hitting one cell; specials chain */
  P._hitCell = function (ctx, r, c, t) {
    var x = this._at(r, c);
    if (!x) return;
    if (x.block) this._hitBlock(ctx, r, c, t);
    else if (x.piece) {
      if (isLocked(x)) this._unlock(ctx, r, c, t);
      else if (isSpecial(x.piece)) {
        var kind = x.piece.kind;
        this._removePiece(ctx, r, c, t);
        ctx.queue.push({ kind: kind, at: [r, c], t: t + 60 });
      } else if (x.piece.kind !== 'key') this._removePiece(ctx, r, c, t);
    }
  };

  P._commonColor = function () {
    var n = [0, 0, 0, 0, 0, 0], best = [], max = 0, k;
    this._positions(function (x) { if (!x.veil && x.piece && x.piece.kind === 'gem') n[x.piece.color]++; return false; });
    for (k = 0; k < 6; k++) {
      if (n[k] > max) { max = n[k]; best = [k]; } else if (n[k] === max && max) best.push(k);
    }
    return best.length ? this._pick(best) : -1;
  };

  P._propTarget = function (ctx, from) {
    var self = this, best = [], top = 0;
    function need(type, color) {
      return self.goals.some(function (g) { return g.type === type && g.left > 0 && (g.color === undefined || g.color === color); });
    }
    this._positions(function (x, r, c) {
      if (r === from[0] && c === from[1]) return false;
      if (ctx.claimed[r * 100 + c]) return false;
      var s = 0;
      if (x.block) {
        if (x.block.type === 'marble' || (x.block.type === 'oyster' && !x.block.open) || (x.block.type === 'candle' && x.block.lit)) return false;
        s = need(x.block.type, x.block.color) ? 6 : 2;
      } else if (x.piece) {
        if (x.cat) s = need('cat') ? 6 : 3;
        else if (x.veil) s = need('veil') ? 6 : 3;
        else if (x.ivy) s = need('ivy') ? 6 : 3;
        else if (x.web) s = need('web') ? 6 : 3;
        else if (x.glass) s = need('glass') ? 6 : 3;
        else if (x.piece.timer !== undefined) s = 5;
        else if (x.dust && need('dust')) s = 5;
        else if (x.piece.kind === 'gem') s = need('color', x.piece.color) ? 4 : 1;
      }
      if (!s) return false;
      if (s > top) { top = s; best = [[r, c]]; } else if (s === top) best.push([r, c]);
      return false;
    });
    if (!best.length) return null;
    var p = this._pick(best);
    ctx.claimed[p[0] * 100 + p[1]] = 1;
    return p;
  };

  P._lineCells = function (rows, cols, at) {
    var out = [], seen = {}, self = this;
    function add(r, c, d) {
      if (!self._at(r, c) || seen[r * 100 + c]) return;
      seen[r * 100 + c] = 1;
      out.push({ p: [r, c], d: d });
    }
    rows.forEach(function (r) { for (var c = 0; c < self.cols; c++) add(r, c, Math.abs(c - at[1])); });
    cols.forEach(function (c) { for (var r = 0; r < self.rows; r++) add(r, c, Math.abs(r - at[0])); });
    out.sort(function (a, b) { return a.d - b.d; });
    return out;
  };
  P._areaCells = function (at, rad) {
    var out = [];
    for (var r = at[0] - rad; r <= at[0] + rad; r++) for (var c = at[1] - rad; c <= at[1] + rad; c++)
      if (this._at(r, c)) out.push({ p: [r, c], d: Math.max(Math.abs(r - at[0]), Math.abs(c - at[1])) });
    out.sort(function (a, b) { return a.d - b.d; });
    return out;
  };

  /* apply one special's effect. The special piece itself must already be removed. */
  P._fire = function (ctx, f) {
    var self = this, at = f.at, t = f.t, kind = f.kind, list, step = 0, extra = {};
    ctx.fx = {};
    if (kind === 'arrowH' || kind === 'rowblast') { list = this._lineCells([at[0]], [], at); step = 35; extra.dir = 'h'; }
    else if (kind === 'arrowV') { list = this._lineCells([], [at[1]], at); step = 35; extra.dir = 'v'; }
    else if (kind === 'cross') { list = this._lineCells([at[0]], [at[1]], at); step = 35; }
    else if (kind === 'cross3') { list = this._lineCells([at[0] - 1, at[0], at[0] + 1], [at[1] - 1, at[1], at[1] + 1], at); step = 35; }
    else if (kind === 'bomb') { list = this._areaCells(at, 2); step = 60; extra.area = 2; }
    else if (kind === 'bomb9') { list = this._areaCells(at, 4); step = 60; extra.area = 4; }
    else if (kind === 'hammer') { list = [{ p: at, d: 0 }]; }
    else if (kind === 'orbAll') {
      list = this._areaCells(at, 9); step = 45;
    } else if (kind === 'orb') {
      var color = f.color !== undefined && f.color >= 0 ? f.color : this._commonColor();
      var cells = this._positions(function (x) { return !x.veil && x.piece && x.piece.kind === 'gem' && x.piece.color === color; });
      ctx.ev.push({ ev: 'fire', kind: 'orb', at: at.slice(), t: t, targets: cells });
      cells.forEach(function (p, i) {
        var x = self.cells[p[0]][p[1]], tt = t + 120 + i * 40;
        if (!x.piece) return;
        if (isLocked(x)) self._unlock(ctx, p[0], p[1], tt); else self._removePiece(ctx, p[0], p[1], tt);
      });
      this._hitAdjacent(ctx, cells, color, t + 160 + cells.length * 40, ctx.fx);
      return;
    } else if (kind === 'prop') {
      var near = [];
      D4.forEach(function (d) { if (self._at(at[0] + d[0], at[1] + d[1])) near.push([at[0] + d[0], at[1] + d[1]]); });
      ctx.ev.push({ ev: 'fire', kind: 'prop', at: at.slice(), t: t, targets: near });
      near.forEach(function (p) { self._hitCell(ctx, p[0], p[1], t + 40); });
      this._fly(ctx, at, t + 80, f.carry);
      return;
    }
    ctx.ev.push(Object.assign({ ev: 'fire', kind: kind, at: at.slice(), t: t, targets: list.map(function (o) { return o.p; }) }, extra));
    list.forEach(function (o) { self._hitCell(ctx, o.p[0], o.p[1], t + o.d * step); });
  };

  P._fly = function (ctx, at, t, carry) {
    var to = this._propTarget(ctx, at);
    if (!to) return;
    var e = { ev: 'fly', at: at.slice(), to: to.slice(), t: t };
    if (carry) e.carry = carry;
    ctx.ev.push(e);
    if (carry) {
      /* the carried special goes off where the propeller lands */
      ctx.queue.push({ kind: carry, at: to, t: t + FLY_MS, land: true });
    } else { ctx.fx = {}; this._hitCell(ctx, to[0], to[1], t + FLY_MS); }
  };

  P._runQueue = function (ctx) {
    while (ctx.queue.length) {
      var best = 0;
      for (var i = 1; i < ctx.queue.length; i++) if (ctx.queue[i].t < ctx.queue[best].t) best = i;
      var f = ctx.queue.splice(best, 1)[0];
      if (f.land) ctx.fx = {};
      if (f.land) this._hitCell(ctx, f.at[0], f.at[1], f.t);
      this._fire(ctx, f);
    }
    this._pour(ctx);
  };
  /* events are listed in logical order; make `t` agree with it per cell / piece / goal */
  P._order = function (ev) {
    var last = {}, goals = {};
    ev.forEach(function (e) {
      var keys = [];
      if (e.ev === 'blockHit' || e.ev === 'blockGone') keys.push('b' + e.at);
      else if (e.ev === 'bigHit' || e.ev === 'bigGone') keys.push('B' + e.id);
      else if (e.ev === 'glassHit' || e.ev === 'glassGone') keys.push('G' + e.at);
      else if (e.ev === 'dustHit') keys.push('d' + e.at);
      else if (e.ev === 'clear' || e.ev === 'morph' || e.ev === 'spawnSpecial') keys.push('p' + e.id);
      else if (e.ev === 'goal') (goals[e.index] = goals[e.index] || []).push(e);
      keys.forEach(function (k) {
        if (last[k] !== undefined && e.t < last[k]) e.t = last[k] + 20;
        last[k] = e.t;
      });
    });
    Object.keys(goals).forEach(function (i) {
      var ts = goals[i].map(function (e) { return e.t; }).sort(function (a, b) { return a - b; });
      goals[i].forEach(function (e, k) { e.t = ts[k]; });
    });
    return ev;
  };
  P._ctx = function () { return { ev: [], queue: [], claimed: {} }; };

  P._resolveGroups = function (ctx, groups, moved, t) {
    var self = this, seen = {};
    /* the colour the tower is showing scores first */
    var want = this.big.filter(function (b) { return b.type === 'tower'; }).map(function (b) { return b.color; })[0];
    if (want !== undefined) groups = groups.filter(function (G) { return G.color === want; }).concat(groups.filter(function (G) { return G.color !== want; }));
    groups.forEach(function (G) {
      var info = self._classify(G, moved), from = [];
      G.cells.forEach(function (p) {
        var x = self.cells[p[0]][p[1]];
        if (!x.piece || x.piece.color !== G.color || x.piece.kind !== 'gem') return;
        if (isLocked(x)) self._unlock(ctx, p[0], p[1], t, seen);
        else if (info.kind) {
          from.push(x.piece.id);
          if (x.piece.timer !== undefined) self._goal(ctx, 'clock', undefined, p, t);
          x.piece = null;
          self._goal(ctx, 'color', G.color, p, t);
          self._dust(ctx, p[0], p[1], t);
        } else self._removePiece(ctx, p[0], p[1], t);
      });
      self._hitAdjacent(ctx, G.cells, G.color, t + 40, seen);
      if (info.kind) {
        var piece = { id: self._nid++, kind: info.kind, color: -1 };
        self.cells[info.at[0]][info.at[1]].piece = piece;
        ctx.ev.push({ ev: 'spawnSpecial', id: piece.id, at: info.at.slice(), kind: info.kind, from: from, t: t + 90 });
      }
    });
  };

  /* ---------- gravity ---------- */
  P._gravity = function (noMatch) {
    var self = this, R = this.rows, C = this.cols, tick = 0, tracks = {}, order = [];
    function movable(x) { return x && x.piece && !isLocked(x); }
    /* keys and wound clocks still owed by the goals come in from the top */
    var keys = 0, clocks = 0, needKey = 0, needClock = 0;
    this._positions(function (x) { if (x.piece) { if (x.piece.kind === 'key') keys++; if (x.piece.timer !== undefined) clocks++; } return false; });
    this.goals.forEach(function (g) { if (g.type === 'key') needKey = g.left; if (g.type === 'clock') needClock = g.left; });
    var keyMax = this.level.keyMax || 2, clockMax = this.level.clockMax || 2;
    function empty(x) { return x && !x.piece && !x.block; }
    function track(piece, from, isNew, fromRow) {
      var k = tracks[piece.id];
      if (!k) { k = tracks[piece.id] = { piece: piece, path: [from], tick: tick, isNew: isNew, fromRow: fromRow }; order.push(k); }
      return k;
    }
    function move(sr, sc, r, c) {
      var pc = self.cells[sr][sc].piece;
      self.cells[sr][sc].piece = null;
      self.cells[r][c].piece = pc;
      track(pc, [sr, sc], false).path.push([r, c]);
    }
    var spawned = [], warps = [];
    for (var i = 0; i < C; i++) spawned.push(0);
    for (var guard = 0; guard < 500; guard++) {
      var moved = false, r, c, x, y;
      for (r = R - 1; r >= 0; r--) for (c = 0; c < C; c++) {
        x = this.cells[r][c];
        if (!empty(x)) continue;
        if (x.portal && x.portal.end === 'b') {
          var src = this.portals[x.portal.i].a;
          if (movable(this.cells[src[0]][src[1]])) {
            warps.push({ ev: 'warp', id: this.cells[src[0]][src[1]].piece.id, from: src.slice(), to: [r, c], t: tick * 45 });
            move(src[0], src[1], r, c);
            moved = true;
          }
          continue;
        }
        y = r - 1;
        while (y >= 0 && !this.cells[y][c]) y--;
        if (y < 0) {
          var top = 0;
          while (!this.cells[top][c]) top++;
          var color = noMatch ? this._safeColor(r, c) : this._int(this.colors);
          x.piece = this._newPiece(color);
          if (keys < Math.min(keyMax, needKey) && this._exitBelow(c) && this._rand() < (keys ? 0.12 : 0.5)) {
            x.piece.kind = 'key'; x.piece.color = -1; keys++;
          } else if (clocks < Math.min(clockMax, needClock) && this._rand() < (clocks ? 0.08 : 0.3)) {
            x.piece.timer = this.timerStart; clocks++;
          }
          spawned[c]++;
          track(x.piece, [r, c], true, top - spawned[c]);
          moved = true;
        } else if (movable(this.cells[y][c])) {
          move(y, c, r, c);
          moved = true;
        }
      }
      if (!moved) {
        /* nothing can fall: slide one piece diagonally into the highest cell that allows it */
        for (r = 1; r < R && !moved; r++) for (c = 0; c < C && !moved; c++) {
          if (!empty(this.cells[r][c]) || (this.cells[r][c].portal && this.cells[r][c].portal.end === 'b')) continue;
          var sides = this._rand() < 0.5 ? [-1, 1] : [1, -1];
          for (var s = 0; s < 2; s++) {
            if (movable(this._at(r - 1, c + sides[s]))) { move(r - 1, c + sides[s], r, c); moved = true; break; }
          }
        }
        if (!moved) break;
      }
      tick++;
    }
    return order.map(function (k) {
      var last = k.path[k.path.length - 1], t = k.tick * 45;
      if (!k.isNew) return { ev: 'move', id: k.piece.id, path: k.path, t: t };
      var e = { ev: 'new', id: k.piece.id, kind: k.piece.kind, color: k.piece.color, at: last.slice(), fromRow: k.fromRow, t: t };
      if (k.piece.timer !== undefined) e.timer = k.piece.timer;
      if (k.path.some(function (p) { return p[1] !== k.path[0][1]; })) e.path = k.path;
      return e;
    }).concat(warps);
  };

  P._exitBelow = function (c) {
    for (var r = this.rows - 1; r >= 0; r--) if (this.cells[r][c]) return this.cells[r][c].exit;
    return false;
  };
  P._keysAtExit = function () {
    return this._positions(function (x) { return x.exit && x.piece && x.piece.kind === 'key'; });
  };
  P._collectKeys = function (steps) {
    var self = this, at = this._keysAtExit(), ctx = this._ctx();
    at.forEach(function (p) {
      var x = self.cells[p[0]][p[1]];
      ctx.ev.push({ ev: 'keyOut', id: x.piece.id, at: p.slice(), t: 0 });
      x.piece = null;
      self._goal(ctx, 'key', undefined, p, 0);
      self._dust(ctx, p[0], p[1], 0);
    });
    if (at.length) steps.push(ctx.ev);
  };
  /* drop, then resolve cascades until the board rests */
  P._settle = function (steps) {
    for (var n = 0; n < 200; n++) {
      this._collectKeys(steps);
      var g = this._gravity(n >= MAX_CASCADE);
      if (g.length) steps.push(g);
      if (this._keysAtExit().length) continue;
      var groups = this._findGroups();
      if (!groups.length) return;
      var ctx = this._ctx();
      this._resolveGroups(ctx, groups, null, 0);
      this._runQueue(ctx);
      steps.push(this._order(ctx.ev));
    }
  };

  /* ---------- end of move ---------- */
  P._plain = function (x) { return !!(x && x.piece && !x.block && !isLocked(x) && x.piece.kind === 'gem' && x.piece.timer === undefined && x.turn === undefined && !x.belt); };
  P._tickClocks = function (steps) {
    var self = this, ev = [];
    this._positions(function (x) { return x.piece && x.piece.timer !== undefined; }).forEach(function (p) {
      var pc = self.cells[p[0]][p[1]].piece;
      pc.timer--;
      if (pc.timer <= 0) {
        ev.push({ ev: 'clockRing', id: pc.id, at: p.slice(), t: 0 });
        self.moves = Math.max(0, self.moves - 3);
        ev.push({ ev: 'moves', left: self.moves, t: 0 });
        pc.timer = self.timerStart;
      }
      ev.push({ ev: 'tick', id: pc.id, left: pc.timer, t: 0 });
    });
    if (ev.length) steps.push(ev);
  };
  /* move the pieces of `path` one place forward (cyclic) */
  P._cycle = function (ev, path, wraps) {
    var self = this, pcs = path.map(function (p) { return self.cells[p[0]][p[1]].piece; });
    path.forEach(function (p, i) { self.cells[p[0]][p[1]].piece = pcs[(i + path.length - 1) % path.length]; });
    pcs.forEach(function (pc, i) {
      if (!pc) return;
      var e = { ev: 'move', id: pc.id, path: [path[i].slice(), path[(i + 1) % path.length].slice()], t: 0 };
      if (wraps && i === path.length - 1) {
        var a = path[i], b = path[0];
        if (Math.abs(a[0] - b[0]) + Math.abs(a[1] - b[1]) !== 1) e.wrap = true;
      }
      ev.push(e);
    });
  };
  P._rotate = function (steps) {
    var self = this;
    if (!this.turns.length) return;
    var ev = [];
    this.turns.forEach(function (tb) {
      var path = [[tb.r, tb.c], [tb.r, tb.c + 1], [tb.r + 1, tb.c + 1], [tb.r + 1, tb.c]];
      var ids = path.map(function (p) { var pc = self.cells[p[0]][p[1]].piece; return pc ? pc.id : null; });
      ev.push({ ev: 'rotate', at: [tb.r, tb.c], ids: ids, t: 0 });
      self._cycle(ev, path, false);
    });
    steps.push(ev);
  };
  P._runBelts = function (steps) {
    var self = this, ev = [];
    this.belts.forEach(function (path, i) {
      ev.push({ ev: 'belt', index: i, t: 0 });
      self._cycle(ev, path, true);
    });
    if (ev.length) steps.push(ev);
  };
  P._webGoal = function (ev, at) {
    for (var i = 0; i < this.goals.length; i++) if (this.goals[i].type === 'web') {
      this.goals[i].left++;
      ev.push({ ev: 'goal', index: i, left: this.goals[i].left, at: at.slice(), t: 0 });
      return;
    }
  };
  P._webRoom = function () {
    var all = 0, web = 0;
    this._positions(function (x) { if (!x.block) { all++; if (x.web) web++; } return false; });
    return web < Math.floor(all * WEB_CAP);
  };
  P._spreadWeb = function (steps) {
    var self = this;
    if (this._webCleared || !this._webRoom()) return;
    var spots = this._positions(function (x, r, c) {
      return self._plain(x) && D4.some(function (d) { var y = self._at(r + d[0], c + d[1]); return !!(y && y.web); });
    });
    if (!spots.length) return;
    var p = this._pick(spots), ev = [{ ev: 'webNew', at: p.slice(), t: 0 }];
    this.cells[p[0]][p[1]].web = 1;
    this._webGoal(ev, p);
    steps.push(ev);
  };
  P._toggleOysters = function (steps) {
    var self = this, ev = [];
    this._positions(function (x) { return x.block && x.block.type === 'oyster'; }).forEach(function (p) {
      var b = self.cells[p[0]][p[1]].block;
      b.open = !b.open;
      ev.push({ ev: 'oyster', at: p.slice(), open: b.open, t: 0 });
    });
    if (ev.length) steps.push(ev);
  };
  /* the chandelier sheds webs, crates or glass every few moves; harsher as it breaks */
  P._boss = function (steps) {
    var self = this, boss = this.big.filter(function (b) { return b.type === 'chandelier'; })[0];
    if (!boss || this.turnNo % (this.level.bossEvery || 3)) return;
    var phase = boss.hp > boss.max * 2 / 3 ? 1 : boss.hp > boss.max / 3 ? 2 : 3;
    var drop = ['web', 'crate', 'glass'][phase - 1];
    var all = 0, stuck = 0;
    this._positions(function (x) { if (!(x.block && (x.block.big || x.block.type === 'marble'))) { all++; if (x.block || isLocked(x)) stuck++; } return false; });
    var spots = this._positions(function (x) { return self._plain(x); });
    var n = Math.min(this.level.bossDrop || 2, Math.floor(all * WEB_CAP) - stuck);
    var ev = [], at = [];
    for (var i = 0; i < n && spots.length; i++) {
      var p = spots.splice(this._int(spots.length), 1)[0];
      this._drop(ev, p, drop);
      at.push(p);
    }
    if (!at.length) return;
    ev.push({ ev: 'boss', phase: phase, drop: drop, at: at, t: 100 });
    if (drop === 'web') at.forEach(function (p) { self._webGoal(ev, p); });
    steps.push(ev);
  };
  P._burnCandles = function (steps) {
    var self = this, ctx = this._ctx();
    if (this._candlesDone()) return;
    this._positions(function (x, r, c) { return !!x.block && x.block.type === 'candle' && x.block.lit > 0 && !self._freshLit[r * 100 + c]; }).forEach(function (p) {
      var b = self.cells[p[0]][p[1]].block;
      b.lit--;
      var left = self._candlesOut();
      ctx.ev.push({ ev: 'candle', at: p.slice(), lit: b.lit, left: left, t: 0 });
      self._setGoal(ctx, 'candle', left, p, 0);
    });
    if (ctx.ev.length) steps.push(ctx.ev);
  };
  P._rise = function (steps) {
    var f = this.flood;
    if (!f || this.turnNo % f.every || this.water >= f.max) return;
    if (this.goals.some(function (g) { return g.type === 'valve' && g.left <= 0; })) return;
    this.water++;
    steps.push([{ ev: 'flood', rows: this.water, t: 0 }]);
  };
  P._hopCats = function (steps) {
    var self = this, ev = [];
    this.cats.forEach(function (k) {
      var spots = self._positions(function (x) { return self._plain(x); });
      if (!spots.length) return;
      var p = self._pick(spots), from = [k.r, k.c];
      self.cells[k.r][k.c].cat = 0;
      self.cells[p[0]][p[1]].cat = k.id;
      k.r = p[0]; k.c = p[1];
      ev.push({ ev: 'cat', id: k.id, from: from, to: p.slice(), hp: k.hp, t: 0 });
    });
    if (ev.length) steps.push(ev);
  };
  P._drop = function (ev, p, drop) {
    var x = this.cells[p[0]][p[1]];
    if (drop === 'web') x.web = 1;
    else if (drop === 'glass') x.glass = 1;
    else if (drop === 'veil') x.veil = 1;
    else if (drop === 'clock') x.piece.timer = this.timerStart;
    else {
      ev.push({ ev: 'clear', id: x.piece.id, at: p.slice(), color: x.piece.color, kind: x.piece.kind, t: 0 });
      x.piece = null;
      x.block = { type: 'crate', hp: 1, max: 1 };
    }
  };
  /* the clock tower shows a new colour every 3 moves and sheds obstacles every 4 */
  P._tower = function (steps) {
    var self = this, boss = this.big.filter(function (b) { return b.type === 'tower'; })[0];
    if (!boss) return;
    if (this.turnNo % 3 === 0) {
      boss.color = (boss.color + 1 + this._int(this.colors - 1)) % this.colors;
      steps.push([{ ev: 'towerColor', id: boss.id, color: boss.color, t: 0 }]);
    }
    if (this.turnNo % 4) return;
    var all = 0, stuck = 0;
    this._positions(function (x) { if (!(x.block && x.block.big)) { all++; if (x.block || isLocked(x)) stuck++; } return false; });
    var spots = this._positions(function (x) { return self._plain(x); });
    var n = Math.min(this.level.bossDrop || 2, Math.floor(all * WEB_CAP) - stuck);
    var drop = ['web', 'crate', 'veil', 'clock'][this._int(4)];
    var ev = [], at = [];
    for (var i = 0; i < n && spots.length; i++) {
      var p = spots.splice(this._int(spots.length), 1)[0];
      this._drop(ev, p, drop);
      at.push(p);
    }
    if (!at.length) return;
    var e = { ev: 'boss', phase: boss.hp > boss.max * 2 / 3 ? 1 : boss.hp > boss.max / 3 ? 2 : 3, drop: drop, at: at, t: 100 };
    if (drop === 'clock') e.timer = this.timerStart;
    ev.push(e);
    if (drop === 'web') at.forEach(function (q) { self._webGoal(ev, q); });
    steps.push(ev);
  };
  P._endOfMove = function (steps) {
    this.turnNo++;
    this._tickClocks(steps);
    this._rotate(steps);
    this._runBelts(steps);
    this._spreadWeb(steps);
    this._toggleOysters(steps);
    this._burnCandles(steps);
    this._rise(steps);
    this._hopCats(steps);
    this._boss(steps);
    this._tower(steps);
    this._settle(steps);
  };

  P._won = function () { return this.goals.every(function (g) { return g.left <= 0; }); };
  P._finishTurn = function (steps, isMove) {
    this._settle(steps);
    if (isMove && !this._won()) this._endOfMove(steps);
    if (this._won()) { this.state = 'won'; steps.push([{ ev: 'end', state: 'won' }]); return steps; }
    if (!this.hint()) this._shuffle(steps, false);
    if (this.moves <= 0) { this.state = 'lost'; steps.push([{ ev: 'end', state: 'lost' }]); }
    return steps;
  };

  P._shuffle = function (steps, forced) {
    var self = this;
    var spots = this._positions(function (x, r) { return x.piece && !isLocked(x) && !self.flooded(r) && x.piece.kind !== 'key'; });
    var pieces = spots.map(function (p) { return self.cells[p[0]][p[1]].piece; });
    function put(a) { spots.forEach(function (p, i) { self.cells[p[0]][p[1]].piece = a[i]; }); }
    for (var attempt = 0; attempt < 120 && spots.length > 1; attempt++) {
      var a = pieces.slice();
      for (var i = a.length - 1; i > 0; i--) { var j = this._int(i + 1), t = a[i]; a[i] = a[j]; a[j] = t; }
      put(a);
      if (!this._findGroups().length && this.hint()) {
        var map = {};
        spots.forEach(function (p, k) { map[a[k].id] = p.slice(); });
        steps.push([{ ev: 'shuffle', map: map, t: 0 }]);
        return true;
      }
    }
    put(pieces);
    if (forced && this.hint()) return false;
    /* no arrangement works: guarantee a move */
    var gems = this._positions(function (x, r) { return x.piece && !isLocked(x) && !self.flooded(r) && x.piece.kind === 'gem' && x.piece.timer === undefined; });
    if (gems.length) {
      var g = this._pick(gems), pc = this.cells[g[0]][g[1]].piece;
      pc.kind = 'prop'; pc.color = -1;
      steps.push([{ ev: 'morph', id: pc.id, kind: 'prop', at: g, t: 0 }]);
      if (this.hint()) return true;
    }
    /* still nothing: cleanse every lock */
    var locks = this._positions(function (x) { return isLocked(x) && x.piece; });
    if (this.water) {
      this.water = 0;
      steps.push([{ ev: 'flood', rows: 0, t: 0 }]);
      if (this.hint()) return true;
    }
    if (!locks.length) return !!gems.length;
    var ctx = this._ctx();
    locks.forEach(function (p) { while (isLocked(self.cells[p[0]][p[1]])) self._unlock(ctx, p[0], p[1], 0); });
    steps.push(this._order(ctx.ev));
    this._settle(steps);
    if (!this.hint() && !this._won()) this._shuffle(steps, false);
    return true;
  };

  /* ---------- actions ---------- */
  function adjacent(a, b) { return Math.abs(a[0] - b[0]) + Math.abs(a[1] - b[1]) === 1; }
  P._swapCells = function (a, b) {
    var x = this.cells[a[0]][a[1]], y = this.cells[b[0]][b[1]], p = x.piece;
    x.piece = y.piece; y.piece = p;
  };
  P.flooded = function (r) { return r >= this.rows - this.water; };
  P._swappable = function (p) {
    var x = this._at(p[0], p[1]);
    return !!(x && x.piece && !x.block && !isLocked(x) && !this.flooded(p[0]));
  };

  /* swap + its direct effects. Returns the event list of the effect step, or null if nothing happens. */
  P._applySwap = function (a, b) {
    this._swapCells(a, b);
    var x = this.cells[a[0]][a[1]].piece, y = this.cells[b[0]][b[1]].piece; /* y = the dragged piece, now at b */
    var ctx = this._ctx();
    if (isSpecial(x) && isSpecial(y)) this._combo(ctx, a, b, y, x);
    else if (isSpecial(x) || isSpecial(y)) {
      var sAt = isSpecial(y) ? b : a, sp = isSpecial(y) ? y : x, other = isSpecial(y) ? x : y;
      var f = { kind: sp.kind, at: sAt, t: 0 };
      if (sp.kind === 'orb') f.color = other.color;
      else this._resolveGroups(ctx, this._findGroups(), [a, b], 0);
      if (this.cells[sAt[0]][sAt[1]].piece === sp) {
        this._removePiece(ctx, sAt[0], sAt[1], 0);
        ctx.queue.push(f);
      }
    } else {
      var groups = this._findGroups();
      if (!groups.length) return null;
      this._resolveGroups(ctx, groups, [b, a], 0);
    }
    this._runQueue(ctx);
    return this._order(ctx.ev);
  };

  /* p = dragged special (now at b), q = the other (now at a) */
  P._combo = function (ctx, a, b, p, q) {
    var self = this, k1 = p.kind, k2 = q.kind;
    this._removePiece(ctx, b[0], b[1], 0);
    this._removePiece(ctx, a[0], a[1], 0);
    var has = function (k) { return k1 === k || k2 === k; };
    if (k1 === 'orb' && k2 === 'orb') ctx.queue.push({ kind: 'orbAll', at: b, t: 0 });
    else if (has('orb')) {
      var other = k1 === 'orb' ? k2 : k1, color = this._commonColor();
      var cells = this._positions(function (x) { return x.piece && !isLocked(x) && x.piece.kind === 'gem' && x.piece.color === color; });
      ctx.ev.push({ ev: 'fire', kind: 'orbCombo', at: b.slice(), t: 0, targets: cells });
      var made = cells.map(function (pos, i) {
        var pc = self.cells[pos[0]][pos[1]].piece;
        if (pc.timer !== undefined) { delete pc.timer; self._goal(ctx, 'clock', undefined, pos, 100 + i * 40); }
        pc.kind = isArrow(other) ? (self._rand() < 0.5 ? 'arrowH' : 'arrowV') : other;
        pc.color = -1;
        self._goal(ctx, 'color', color, pos, 100 + i * 40);
        ctx.ev.push({ ev: 'morph', id: pc.id, kind: pc.kind, at: pos.slice(), t: 100 + i * 40 });
        return { pos: pos, id: pc.id };
      });
      var base = 300 + cells.length * 40;
      made.forEach(function (m, i) {
        var x = self.cells[m.pos[0]][m.pos[1]];
        if (!x.piece || x.piece.id !== m.id) return; /* already chain-fired */
        var kind = x.piece.kind, t = base + i * 90;
        self._removePiece(ctx, m.pos[0], m.pos[1], t);
        ctx.queue.push({ kind: kind, at: m.pos, t: t });
        self._runQueue(ctx);
      });
    } else if (has('prop')) {
      if (k1 === 'prop' && k2 === 'prop') {
        ctx.ev.push({ ev: 'fire', kind: 'prop', at: b.slice(), t: 0, targets: [] });
        ctx.fx = {};
        D4.forEach(function (d) { self._hitCell(ctx, b[0] + d[0], b[1] + d[1], 40); });
        for (var i = 0; i < 3; i++) this._fly(ctx, b, 80 + i * 90);
      } else {
        ctx.queue.push({ kind: 'prop', at: b, t: 0, carry: k1 === 'prop' ? k2 : k1 });
      }
    } else if (k1 === 'bomb' && k2 === 'bomb') ctx.queue.push({ kind: 'bomb9', at: b, t: 0 });
    else if (has('bomb')) ctx.queue.push({ kind: 'cross3', at: b, t: 0 });
    else ctx.queue.push({ kind: 'cross', at: b, t: 0 });
  };

  P.swap = function (a, b) {
    this._freshLit = {};
    if (this.state !== 'play' || !adjacent(a, b)) return [];
    var x = this._at(a[0], a[1]), y = this._at(b[0], b[1]);
    if (!x || !y || !x.piece || !y.piece) return [];
    var back = [[{ ev: 'swap', a: a.slice(), b: b.slice(), back: true, t: 0 }]];
    if (!this._swappable(a) || !this._swappable(b)) return back;
    this._webCleared = false;
    var ev = this._applySwap(a, b);
    if (!ev) { this._swapCells(a, b); return back; }
    this.moves--;
    var steps = [[{ ev: 'swap', a: a.slice(), b: b.slice(), back: false, t: 0 }, { ev: 'moves', left: this.moves, t: 0 }], ev];
    return this._finishTurn(steps, true);
  };

  P.tap = function (p) {
    this._freshLit = {};
    if (this.state !== 'play' || !this._swappable(p)) return [];
    var pc = this.cells[p[0]][p[1]].piece;
    if (!isSpecial(pc)) return [];
    this.moves--;
    this._webCleared = false;
    var ctx = this._ctx();
    this._removePiece(ctx, p[0], p[1], 0);
    ctx.queue.push({ kind: pc.kind, at: p.slice(), t: 0 });
    this._runQueue(ctx);
    return this._finishTurn([[{ ev: 'moves', left: this.moves, t: 0 }], this._order(ctx.ev)], true);
  };

  P.booster = function (name, p, p2) {
    this._freshLit = {};
    if (this.state !== 'play') return [];
    var steps = [], ctx = this._ctx();
    if (name === 'shuffle') {
      return this._shuffle(steps, true) ? steps : [];
    }
    if (name === 'hammer') {
      var x = p && this._at(p[0], p[1]);
      if (!x || (!x.piece && !x.block) || (x.block && (x.block.type === 'marble' || (x.block.type === 'oyster' && !x.block.open))) || (x.piece && x.piece.kind === 'key')) return [];
      ctx.ev.push({ ev: 'fire', kind: 'hammer', at: p.slice(), t: 0, targets: [p.slice()] });
      this._hitCell(ctx, p[0], p[1], 120);
      this._runQueue(ctx);
      steps.push(this._order(ctx.ev));
    } else if (name === 'rowblast') {
      if (!p || !(p[0] >= 0 && p[0] < this.rows)) return [];
      ctx.queue.push({ kind: 'rowblast', at: p.slice(), t: 0 });
      this._runQueue(ctx);
      steps.push(this._order(ctx.ev));
    } else if (name === 'glove') {
      if (!p || !p2 || !adjacent(p, p2) || !this._swappable(p) || !this._swappable(p2)) return [];
      var ev = this._applySwap(p, p2);
      steps.push([{ ev: 'swap', a: p.slice(), b: p2.slice(), back: false, t: 0 }]);
      if (ev) steps.push(ev);
    } else return [];
    return this._finishTurn(steps);
  };

  P.addMoves = function (n) {
    if (this.state === 'won') return [];
    this.moves += n;
    this.state = 'play';
    var steps = [[{ ev: 'moves', left: this.moves, t: 0 }]];
    if (!this.hint()) this._shuffle(steps, false);
    return steps;
  };

  /* after a win: leftover moves become arrows/bombs, then everything goes off */
  P.finale = function () {
    var self = this, steps = [];
    if (this.state !== 'won' || this._finaleDone) return steps;
    this._finaleDone = true;
    for (var round = 0; round < 60; round++) {
      var ev = [], n = 0;
      while (this.moves > 0 && n < 8) {
        var gems = this._positions(function (x) { return x.piece && !isLocked(x) && x.piece.kind === 'gem'; });
        if (!gems.length) break;
        var p = this._pick(gems), pc = this.cells[p[0]][p[1]].piece, r = this._rand();
        pc.kind = r < 0.4 ? 'arrowH' : r < 0.8 ? 'arrowV' : 'bomb';
        pc.color = -1;
        delete pc.timer;
        this.moves--;
        this.coins += 3;
        var t = n * 110;
        ev.push({ ev: 'morph', id: pc.id, kind: pc.kind, at: p.slice(), t: t });
        ev.push({ ev: 'moves', left: this.moves, t: t });
        ev.push({ ev: 'coins', add: 3, at: p.slice(), t: t });
        n++;
      }
      if (ev.length) steps.push(ev);
      var specials = this._positions(function (x) { return x.piece && !isLocked(x) && isSpecial(x.piece); });
      if (!specials.length) break;
      var ctx = this._ctx();
      specials.forEach(function (p, i) {
        var x = self.cells[p[0]][p[1]];
        if (!x.piece || !isSpecial(x.piece)) return;
        var kind = x.piece.kind;
        self._removePiece(ctx, p[0], p[1], i * 120);
        ctx.queue.push({ kind: kind, at: p, t: i * 120 });
        self._runQueue(ctx);
      });
      steps.push(this._order(ctx.ev));
      this._settle(steps);
    }
    steps.push([{ ev: 'end', state: 'won' }]);
    return steps;
  };

  /* best available move: {a,b,shape}; shape orb|bomb|arrow|prop|three|combo|special|tap. null if none. */
  P.moveList = function () {
    var out = [], self = this, RANK = { orb: 6, bomb: 5, arrow: 4, prop: 3, three: 1 };
    this._positions(function (x, r, c) {
      if (!self._swappable([r, c])) return false;
      if (isSpecial(x.piece)) out.push({ a: [r, c], b: [r, c], shape: 'tap', score: 2 });
      [[r, c + 1], [r + 1, c]].forEach(function (q) {
        if (!self._swappable(q)) return;
        var p1 = x.piece, p2 = self.cells[q[0]][q[1]].piece;
        if (isSpecial(p1) && isSpecial(p2)) out.push({ a: [r, c], b: q, shape: 'combo', score: 8 });
        else if (isSpecial(p1) || isSpecial(p2)) {
          var sp = isSpecial(p1) ? [r, c] : q, o = isSpecial(p1) ? q : [r, c];
          out.push({ a: sp, b: o, shape: 'special', score: 2.5 });
        } else if (p1.color !== p2.color) {
          self._swapCells([r, c], q);
          if (self._makesMatch(r, c, p2.color) || self._makesMatch(q[0], q[1], p1.color)) {
            var best = 'three', score = 1;
            self._findGroups().forEach(function (G) {
              var k = self._classify(G, null).kind;
              var s = k ? (isArrow(k) ? 'arrow' : k) : 'three';
              if (RANK[s] > RANK[best]) best = s;
              score += G.cells.length;
            });
            /* a is the piece the player should drag */
            var aa = [r, c], bb = q;
            if (!self._makesMatch(q[0], q[1], p1.color)) { aa = q; bb = [r, c]; }
            out.push({ a: aa, b: bb, shape: best, score: RANK[best] + score / 100 });
          }
          self._swapCells([r, c], q);
        }
      });
      return false;
    });
    return out;
  };
  P.hint = function () {
    var list = this.moveList(), best = null;
    for (var i = 0; i < list.length; i++) if (!best || list[i].score > best.score) best = list[i];
    return best ? { a: best.a, b: best.b, shape: best.shape } : null;
  };

  var Core = {
    create: function (level, seed, opts) { return new Game(level, seed === undefined ? 1 : seed, opts); },
    BLOCK_HP: BLOCK_HP,
    DRAWER_CH: DRAWER_CH,
    BIG: BIG
  };
  root.Core = Core;
  if (typeof module !== 'undefined' && module.exports) module.exports = Core;
})(typeof window !== 'undefined' ? window : globalThis);
