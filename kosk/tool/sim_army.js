/* "Orduya Hazırlık" malzeme dengesi: gerçek motorla (hint botu) her bölümü oynayıp istatistik toplar.
   Kullanım: node tool/sim_army.js [bölüm=200]. Bölüm sayısı azsa bölümler başa sararak kullanılır.
   Kazanamayan bot +5 hamle alır (oyuncu tekrar denemiş gibi); yalnızca kazanç hesaplanır. */
'use strict';
const path = require('path'), js = p => require(path.join(__dirname, '../app/src/main/assets/js', p));
const Core = js('core.js'), lv = js('levels.js'), Army = js('army.js');
const LEVELS = lv.LEVELS || lv, D = Army._data, N = +process.argv[2] || 200;
const GONE = { ivyGone: 'ivy', webGone: 'web', glassGone: 'glass', veilGone: 'veil', valveGone: 'valve', mosaicFound: 'mosaic' };
/* board.js collect() ile aynı sayım */
function play(def, seed) {
  const g = Core.create(def, seed, {}), st = { colors: [0, 0, 0, 0, 0, 0], specials: { arrow: 0, prop: 0, bomb: 0, orb: 0 }, combos: 0, blocks: {} };
  const kind = {};
  const scan = () => g.cells.forEach(r => r.forEach(c => { if (c && c.piece) kind[c.piece.id] = c.piece; }));
  const color = id => { const p = kind[id]; if (p && p.kind === 'gem' && p.color < 6) st.colors[p.color]++; };
  const block = t => { st.blocks[t] = (st.blocks[t] || 0) + 1; };
  scan();
  for (let turn = 0; turn < 150 && g.state !== 'won'; turn++) {
    if (g.state === 'lost') g.addMoves(5);
    const h = g.hint(); if (!h) break;
    const steps = h.shape === 'tap' ? g.tap(h.a) : g.swap(h.a, h.b);
    if (!steps.length) break;
    for (const step of steps) for (const e of [].concat(step)) {
      if (e.ev === 'clear') color(e.id);
      else if (e.ev === 'spawnSpecial') { (e.from || []).forEach(color); const k = String(e.kind).replace(/[HV]$/, ''); if (k in st.specials) st.specials[k]++; }
      else if (e.ev === 'new') kind[e.id] = { kind: e.kind, color: e.color };
      else if (e.ev === 'blockGone' || e.ev === 'bigGone') block(e.type);
      else if (GONE[e.ev]) block(GONE[e.ev]);
    }
    scan();
  }
  return st;
}
const a = { demir: 0, ahsap: 0, pirinc: 0, deri: 0 }, income = { demir: 0, ahsap: 0, pirinc: 0, deri: 0 };
let done = 0, made = {}, marks = [];
for (let n = 1; n <= N; n++) {
  const def = LEVELS[(n - 1) % LEVELS.length];
  const g = D.gain(play(def, n * 7919), def.hard, a, n);
  for (const m of D.MATS) { a[m] += g[m]; income[m] += g[m]; }
  for (let again = true; again;) {
    again = false;
    const o = D.order(done);
    o.items.forEach((it, i) => {
      if (made[i] || !D.MATS.every(m => a[m] >= (it.cost[m] || 0))) return;
      D.MATS.forEach(m => a[m] -= it.cost[m] || 0); made[i] = 1; again = true;
    });
    if (o.items.every((x, i) => made[i])) { done++; made = {}; marks.push(n); again = true; }
  }
}
const total = D.MATS.reduce((t, m) => t + income[m], 0);
console.log('bölüm', N, '(tanımlı', LEVELS.length + ')', 'sevkiyat', done, 'ortalama aralık', (N / done).toFixed(1));
console.log('bölüm başı kazanç', (total / N).toFixed(1), 'toplam', JSON.stringify(income), 'kalan', JSON.stringify(a));
console.log('tamamlanan bölümler', marks.join(' '));
