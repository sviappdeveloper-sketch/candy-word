/* İstanbul Boğazı - günlük görevler, başarımlar, koleksiyon ve etkinlikler. Global: Social
   Tamamen çevrim dışı çalışır. Veriler save.social altındadır. js/club.js bunu genişletir.
   Ekrana yazılan her metin textContent ile yazılır; innerHTML yalnızca sabit SVG içindir. */
(function (root) {
'use strict';
var ctx = null, DAY = 86400000;
var BOOSTS = { hammer: 'Çekiç', glove: 'Eldiven', rowblast: 'Sıra temizleyici', shuffle: 'Karıştır', arrow: 'Ok', bomb: 'Patlayıcı', orb: 'Küre' };
var BOOST_KEYS = Object.keys(BOOSTS);
/* mekân başına onarım sayısı (CONTRACT V6); ui.js init'e placeTasks verirse o kullanılır */
var PLACE_TASKS = [5, 4, 4, 4, 4, 4, 4, 4, 4, 4];
function placeEnds() { var t = -1; return ((ctx && ctx.placeTasks) || PLACE_TASKS).map(function (n) { t += n; return t; }); }
var COLORS = ['Yakut', 'Safir', 'Zümrüt', 'Altın Saat', 'Ametist', 'İnci'];

/* ---------------- Simgeler (48x48 çizgi) ---------------- */
var EMBLEMS = [
  ['Çapa', 'M24 13v24M17 19h14M24 8a3 3 0 1 0 .1 0M12 27c1 7 6 10 12 10s11-3 12-10M12 27l-2 4M12 27l4 2M36 27l2 4M36 27l-4 2'],
  ['Pusula', 'M24 9a15 15 0 1 0 .1 0M29 19l-3 8-8 3 3-8zM24 9v4M24 35v4M9 24h4M35 24h4'],
  ['Yıldız', 'M24 8l3 11 9-7-7 9 11 3-11 3 7 9-9-7-3 11-3-11-9 7 7-9-11-3 11-3-7-9 9 7z'],
  ['Lale', 'M24 26c-8 0-10-8-9-16l5 5 4-7 4 7 5-5c1 8-1 16-9 16zM24 26v14M24 38c-7 0-11-4-11-9 7 0 11 4 11 9M24 38c7 0 11-4 11-9-7 0-11 4-11 9'],
  ['Deniz Feneri', 'M19 38l3-20h4l3 20zM21 18v-5h6v5M20 13l4-5 4 5M13 12l-5-2M35 12l5-2M14 38h20M20 29h8'],
  ['Yelkenli', 'M24 8v24M26 11c8 5 11 12 11 19H26zM22 15c-5 4-9 9-10 15h10zM9 34h30l-5 6H15z'],
  ['Saat Kulesi', 'M17 40V17h14v23M15 17l9-10 9 10M24 21a5 5 0 1 0 .1 0M24 23v3h2M21 40v-5a3 3 0 0 1 6 0v5M13 40h22'],
  ['At', 'M14 40c1-8 5-10 8-14l-9 3-3-5 10-10 3-6 3 5c9 2 12 12 10 27M19 18h.5M28 16c4 5 5 12 4 18'],
  ['Fener', 'M20 14h8M24 8v6M17 18h14l-2 18H19zM15 40h18M19 36h10M24 23c3 4 2 8 0 8s-3-4 0-8z'],
  ['Anahtar', 'M16 16a7 7 0 1 0 .1 0M21 26l15 15M31 36l5-5M27 32l4-4'],
  ['Defne', 'M20 40C8 34 8 18 16 9M28 40c12-6 12-22 4-31M14 15l5 2M11 23l6 1M12 31l6-1M34 15l-5 2M37 23l-6 1M36 31l-6-1M20 40h8'],
  ['Trampet', 'M10 18c0-7 28-7 28 0s-28 7-28 0M10 18v16c0 7 28 7 28 0V18M10 20l7 18 7-13 7 13 7-18M14 8l10 9M34 8l-10 9']
];
var SETS = [
  ['Karargâh Masası', '#6E1F2F', [
    ['Pirinç Hokka', 'M13 24h22l3 14H10zM18 24v-6h12v6M27 18l9-11M30 9l8-3-4 8'],
    ['Komutan Mührü', 'M18 9h12l-3 14h-6zM14 23h20v7H14zM12 36h24M17 30v6M31 30v6'],
    ['Tüy Kalem', 'M10 40l8-8c0-14 8-22 20-24-1 14-8 23-20 24M18 32L32 15M22 27l-7-2M27 21l8 1'],
    ['Deri Dosya', 'M10 14h11l4 4h13v20H10zM10 23h28M24 27a3 3 0 1 0 .1 0'],
    ['Kum Saati', 'M14 8h20M14 40h20M17 8c0 10 7 11 7 16s-7 6-7 16M31 8c0 10-7 11-7 16s7 6 7 16M20 35h8M22 16h4']]],
  ['Harita Odası', '#1F5C63', [
    ['Denizci Pusulası', EMBLEMS[1][1]],
    ['Uzun Dürbün', 'M8 30l8-4 4 8-8 4zM16 26l12-7 4 9-12 6M28 19l9-6 5 10-10 5M24 31l-5 10M26 31l6 10'],
    ['Yerküre', 'M24 9a12 12 0 1 0 .1 0M14 21h20M24 9c-7 7-7 17 0 24M24 9c7 7 7 17 0 24M10 14c-3 14 7 24 22 20M22 35v5M15 40h16'],
    ['Pergel', 'M24 7v5M24 12a3 3 0 1 0 .1 0M22 17l-9 23M26 17l9 23M17 30c4 3 10 3 14 0'],
    ['Rulo Harita', 'M12 12h24v24H12M12 12a4 4 0 0 0 0 8V12zM12 36a4 4 0 0 1 0-8v8zM18 20l6 5 4-3 5 8M19 30h.5']]],
  ['Yemekhane', '#7A4A22', [
    ['Bakır Kazan', 'M9 18h30M12 18c0 26 24 26 24 0M9 18c-4 0-4 7 3 7M39 18c4 0 4 7-3 7M18 12c-3-3 3-4 0-7M28 12c-3-3 3-4 0-7'],
    ['Cezve', 'M14 18h18l-3 20H17zM14 18l-3-5h9M32 22l11-9M16 30h14'],
    ['Sefer Tası', 'M15 16h18v24H15zM15 24h18M15 32h18M11 16v20M37 16v20M11 16c0-12 26-12 26 0'],
    ['Gümüş Tepsi', 'M6 28c0-10 36-10 36 0S6 38 6 28M11 28c0-6 26-6 26 0s-26 6-26 0M20 17v-6h8v6'],
    ['Su Güğümü', 'M19 9h10M21 9v8c-10 5-11 16-5 23h16c6-7 5-18-5-23V9M31 15c10 0 10 13 2 15M14 27h20']]],
  ['Koğuş', '#3C4A2A', [
    ['Gaz Lambası', 'M18 40h12l-3-9h-6zM16 31h16M19 31c-6-6 0-12 2-16h6c2 4 8 10 2 16M22 15V8h4v7M24 21c3 3 2 6 0 6s-3-3 0-6'],
    ['Çalar Saat', 'M24 14a13 13 0 1 0 .1 0M24 19v9l6 3M14 15l-4-4 6-4 3 3M34 15l4-4-6-4-3 3M15 37l-3 4M33 37l3 4'],
    ['Tıraş Takımı', 'M11 22h14l-2 16h-10zM13 22c-2-6 3-8 5-5 2-5 9-2 6 5M32 8v20M29 28h6l2 12h-10zM29 8h6'],
    ['Ahşap Bavul', 'M8 17h32v22H8zM18 17v-6h12v6M14 17v22M34 17v22M21 26h6v5h-6z'],
    ['Sıladan Mektup', 'M7 13h34v24H7zM7 13l17 14 17-14M7 37l13-13M41 37L28 24']]],
  ['Bando Odası', '#4B2A5E', [
    ['Bando Trampeti', EMBLEMS[11][1]],
    ['Borazan', 'M6 22h20c8 0 10-6 16-9v22c-6-3-8-9-16-9H6zM6 19v10M14 26v7c0 4 12 4 12 0v-7M16 16v6M21 16v6'],
    ['Metronom', 'M18 8h12l6 32H12zM24 34L33 12M28 19l5 2M14 32h20'],
    ['Nota Defteri', 'M10 8h28v32H10zM15 8v32M22 30a3 2.5 0 1 0 .1 0M32 27a3 2.5 0 1 0 .1 0M25 32V17l10-3v15'],
    ['Akordeon', 'M8 11h9v26H8zM31 11h9v26h-9zM17 13l4 3 3-3 3 3 4-3M17 35l4-3 3 3 3-3 4 3M21 16v16M24 13v22M27 16v16M12 17h.5M12 24h.5M12 31h.5M36 17h.5M36 24h.5']]],
  ['Revir', '#2C6A55', [
    ['Eczacı Havanı', 'M10 22h28c0 10-5 15-9 16H19c-4-1-9-6-9-16zM17 40h14M27 22l9-14 4 3-8 11'],
    ['Şurup Şişesi', 'M20 7h8v7l5 6v20H15V20l5-6zM20 7h8M19 26h10v8H19zM24 28v4M22 30h4'],
    ['Pirinç Mikroskop', 'M24 7l7 4-8 15-7-4zM27 20c9 5 9 16-2 18M13 40h24M17 31h14M20 38v-7'],
    ['Cıva Termometre', 'M21 10a3 3 0 0 1 6 0v19a7 7 0 1 1-6 0zM24 18v17M24 33a3 3 0 1 0 .1 0M30 12h4M30 18h4M30 24h4'],
    ['Dinleme Borusu', 'M13 8v12c0 14 18 14 18 0V8M10 8h6M28 8h6M22 31c0 12 17 12 17 0M39 24a4 4 0 1 0 .1 0']]],
  ['Ahır', '#5E3218', [
    ['Uğurlu Nal', 'M14 40c-12-18-6-32 10-32s22 14 10 32l-6-3c7-13 6-22-4-22s-11 9-4 22zM14 24h.5M33 24h.5M17 33h.5M30 33h.5'],
    ['Deri Eyer', 'M8 18c8 6 14 4 18 2s10-8 14-6c2 10-2 16-10 16H18c-6 0-10-5-10-12M18 30v5a4 6 0 1 0 8 0v-5M22 21v9'],
    ['Ahır Feneri', EMBLEMS[8][1]],
    ['Pirinç Çıngırak', 'M14 32c4-4 1-20 10-20s6 16 10 20zM11 32h26M24 12V8M24 7a2 2 0 1 0 .1 0M21 36a3 3 0 0 0 6 0'],
    ['Tımar Fırçası', 'M8 18c0-8 32-8 32 0v8H8zM12 26v10M17 26v12M22 26v10M27 26v12M32 26v10M36 26v12M16 18c0-4 16-4 16 0']]],
  ['Saat Kulesi', '#22406E', [
    ['Köstekli Saat', 'M24 15a13 13 0 1 0 .1 0M24 20v8h6M21 10h6v5h-6M24 10c0-5 10-5 14 2M24 18v1M24 37v1M14 28h1M33 28h1'],
    ['Kurma Anahtarı', EMBLEMS[9][1]],
    ['Kule Çanı', 'M12 34c6-4 1-23 12-23s6 19 12 23zM9 34h30M18 11h12M24 7v4M24 34v3M24 37a2.5 2.5 0 1 0 .1 0M15 29h18'],
    ['Dişli Çark', 'M24 17a7 7 0 1 0 .1 0M21 6h6l1 6 4 2 5-4 4 4-4 5 2 4 6 1v6l-6 1-2 4 4 5-4 4-5-4-4 2-1 6h-6l-1-6-4-2-5 4-4-4 4-5-2-4-6-1v-6l6-1 2-4-4-5 4-4 5 4 4-2z'],
    ['Güneş Saati', 'M6 34c0-9 36-9 36 0S6 43 6 34M24 34V12l12 22M24 7V5M13 12l-2-2M35 12l2-2M9 21H6M42 21h-3']]]
];
var CARDS = [];
SETS.forEach(function (s, i) { s[2].forEach(function (c) { CARDS.push({ name: c[0], d: c[1], set: i }); }); });
var gid = 0;
/* altın madalyon; yalnızca sabit verilerden kurulur */
function medal(d, tint, size, dim) {
  var id = 'sog' + (++gid), box = document.createElement('span');
  box.className = 'so-medal' + (dim ? ' dim' : ''); box.style.width = box.style.height = size + 'px';
  box.innerHTML = '<svg viewBox="0 0 64 64" width="100%" height="100%" aria-hidden="true"><defs>' +
    '<linearGradient id="' + id + 'g" x1="0" y1="0" x2="0" y2="64" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#FFF3C8"/><stop offset=".5" stop-color="#D9B45C"/><stop offset="1" stop-color="#8A6526"/></linearGradient>' +
    '<radialGradient id="' + id + 'r" cx=".5" cy=".3" r=".75"><stop offset="0" stop-color="' + (dim ? '#263252' : tint) + '"/><stop offset="1" stop-color="#0B1428"/></radialGradient></defs>' +
    '<circle cx="32" cy="32" r="30.5" fill="url(#' + id + 'r)" stroke="url(#' + id + 'g)" stroke-width="2.2"/><circle cx="32" cy="32" r="26.6" fill="none" stroke="url(#' + id + 'g)" stroke-width=".7" stroke-dasharray="1 2.6"/>' +
    '<g transform="translate(11.6 11.6) scale(.85)" fill="none" stroke-linecap="round" stroke-linejoin="round"><path d="' + d + '" stroke="#05091a" stroke-opacity=".55" stroke-width="2.6" transform="translate(0 1.4)"/><path d="' + d + '" stroke="url(#' + id + 'g)" stroke-width="2.1"/></g></svg>';
  return box;
}
function emblem(i, size) { i = Math.max(0, Math.min(11, i | 0)); return medal(EMBLEMS[i][1], ['#6E1F2F', '#1F5C63', '#22406E', '#3C4A2A'][i % 4], size || 40); }

/* ---------------- Kayıt ---------------- */
function obj(o) { return o && typeof o === 'object' && !Array.isArray(o) ? o : {}; }
function int(n) { n = Math.floor(+n); return n > 0 && isFinite(n) ? n : 0; }
function S() { var s = ctx && (typeof ctx.save === 'function' ? ctx.save() : ctx.save); return obj(s); }
function D() {
  var s = S();
  if (!s.social || typeof s.social !== 'object') s.social = {};
  var d = s.social;
  ['stats', 'ach', 'cards', 'sets', 'club', 'blocked'].forEach(function (k) { if (!d[k] || typeof d[k] !== 'object') d[k] = {}; });
  return d;
}
function persist() { try { if (ctx && ctx.persist) ctx.persist(); } catch (e) {} }
function toast(t) { try { if (ctx && ctx.toast) ctx.toast(t); } catch (e) {} }
function level() { return Math.max(1, int(S().level)); }

/* ---------------- Zaman ----------------
   Saat geri alınırsa en ileri görülen gün geçerli kalır (ödül yeniden alınamaz).
   30 günden büyük geri dönüş, düzeltilmiş yanlış saat sayılır. */
function nowDate() { return new Date(ctx && ctx.now ? ctx.now() : Date.now()); }
function today() {
  var n = nowDate(), t = Math.round(Date.UTC(n.getFullYear(), n.getMonth(), n.getDate()) / DAY), d = D(), m = int(d.maxDay);
  if (t >= m || m - t > 30) { d.maxDay = t; return t; }
  return m;
}
function dow(day) { return new Date(day * DAY).getUTCDay(); }
function monthId(day) { var x = new Date(day * DAY); return x.getUTCFullYear() * 12 + x.getUTCMonth(); }
function weekendId(day) { var w = dow(day); return w === 5 ? day : w === 6 ? day - 1 : w === 0 ? day - 2 : 0; }

/* ---------------- Ödüller ---------------- */
function cardId(rnd) {
  var have = D().cards, miss = [];
  CARDS.forEach(function (c, i) { if (!have[i]) miss.push(i); });
  if (miss.length && rnd() < .7) return miss[Math.floor(rnd() * miss.length)];
  return Math.floor(rnd() * CARDS.length);
}
function rnd() { return ctx && ctx.random ? ctx.random() : Math.random(); }
function addCard() {
  var d = D(), i = cardId(rnd);
  if (d.cards[i]) { d.cards[i]++; ctx.coins(10); return { id: i, dup: true, text: CARDS[i].name + ' (tekrar): +10 altın' }; }
  d.cards[i] = 1; return { id: i, dup: false, text: 'Yeni eser: ' + CARDS[i].name };
}
function randomBoost() { var k = ['hammer', 'glove', 'rowblast', 'shuffle', 'arrow', 'bomb']; return k[Math.floor(rnd() * k.length)]; }
/* r: {c:altın, b:güçlendirici|'?', card:1, life:n}. Metin döndürür. */
function give(r) {
  var out = [];
  if (r.c) { ctx.coins(r.c); out.push('+' + r.c + ' altın'); }
  if (r.b) { var k = r.b === '?' ? randomBoost() : r.b; ctx.booster(k, 1); out.push('+1 ' + BOOSTS[k]); }
  if (r.life) { ctx.life(r.life); out.push('+' + r.life + ' can'); }
  if (r.card) out.push(addCard().text);
  return out.join(' · ');
}
function label(r) { var a = []; if (r.c) a.push(r.c + ' altın'); if (r.b) a.push('güç'); if (r.card) a.push('eser'); return a.join(' + '); }

/* ---------------- Günlük görevler ---------------- */
var TASKS = {
  win2: { n: 2, t: '2 bölüm kazanın', g: 0 }, win3: { n: 3, t: '3 bölüm kazanın', g: 0 }, spare: { n: 1, t: 'En az 5 hamle artırarak bir bölüm kazanın', g: 0 },
  color: { n: 60, t: '', g: 1 },
  arrow: { n: 4, t: '4 ok oluşturun', g: 2 }, prop: { n: 4, t: '4 pervane oluşturun', g: 2, min: 3 }, bomb: { n: 2, t: '2 patlayıcı oluşturun', g: 2, min: 4 },
  orb: { n: 1, t: '1 küre oluşturun', g: 2, min: 5 }, combo: { n: 1, t: 'İki güçlü taşı birleştirin', g: 2, min: 5 }, blocks: { n: 20, t: '20 engel kaldırın', g: 2, min: 8 }
};
var BONUS = { c: 20, b: '?', card: 1 }, TASK_C = 10;
function seeded(n) { var a = n | 0; return function () { a = (a + 0x6D2B79F5) | 0; var t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
function daily() {
  var d = D(), day = today(), q = d.daily;
  if (!q || q.day !== day || !Array.isArray(q.tasks) || q.tasks.some(function (t) { return !t || !TASKS[t.id]; })) {
    var r = seeded(day * 7919 + 17), lv = level(), list = [0, 1, 2].map(function (g) {
      var pool = Object.keys(TASKS).filter(function (k) { return TASKS[k].g === g && (TASKS[k].min || 1) <= lv; });
      var t = { id: pool[Math.floor(r() * pool.length)], p: 0, done: false };
      if (t.id === 'color') t.color = Math.floor(r() * (lv < 4 ? 4 : 5));
      return t;
    });
    q = d.daily = { day: day, tasks: list, bonus: false };
    persist();
  }
  return q;
}
function taskText(t) { return t.id === 'color' ? TASKS.color.n + ' ' + COLORS[t.color] + ' taşı toplayın' : TASKS[t.id].t; }
function progressTasks(w) {
  daily().tasks.forEach(function (t) {
    var add = 0;
    if (t.id === 'win2' || t.id === 'win3') add = 1;
    else if (t.id === 'spare') add = w.movesLeft >= 5 ? 1 : 0;
    else if (t.id === 'color') add = w.colors[t.color];
    else if (t.id === 'combo') add = w.combos;
    else if (t.id === 'blocks') add = w.blocks;
    else add = w.specials[t.id];
    t.p = Math.min(TASKS[t.id].n, int(t.p) + int(add));
  });
}
function claimTask(i) {
  var t = daily().tasks[i];
  if (!t || t.done || t.p < TASKS[t.id].n) return;
  t.done = true; toast(give({ c: TASK_C })); persist();
}
function claimBonus() {
  var q = daily();
  if (q.bonus || !q.tasks.every(function (t) { return t.done; })) return;
  q.bonus = true; D().stats.bonus = int(D().stats.bonus) + 1; toast(give(BONUS)); persist();
}

/* ---------------- Başarımlar ---------------- */
function st(k) { return function () { return int(D().stats[k]); }; }
function tasksDone() { return Math.max(int(S().tasks), int(D().stats.tasks)); }
function uniqueCards() { var c = D().cards; return CARDS.filter(function (x, i) { return c[i]; }).length; }
var ACH = [
  ['wins', 'Zafer Yolu', 'bölüm kazanın', [10, 50, 200], st('wins'), 6],
  ['hard', 'Çetin Ceviz', 'zor bölüm kazanın', [3, 15, 40], st('hard'), 10],
  ['c0', 'Yakut Ustası', 'yakut toplayın', [200, 1500, 6000], st('c0'), 2],
  ['c1', 'Safir Ustası', 'safir toplayın', [200, 1500, 6000], st('c1'), 0],
  ['c2', 'Zümrüt Ustası', 'zümrüt toplayın', [200, 1500, 6000], st('c2'), 3],
  ['c3', 'Saat Meraklısı', 'altın saat toplayın', [200, 1500, 6000], st('c3'), 6],
  ['c4', 'Ametist Ustası', 'ametist toplayın', [200, 1500, 6000], st('c4'), 7],
  ['c5', 'İnci Avcısı', 'inci toplayın', [100, 800, 3000], st('c5'), 10],
  ['arrow', 'Okçubaşı', 'ok oluşturun', [20, 150, 600], st('arrow'), 2],
  ['prop', 'Rüzgâr Gülü', 'pervane oluşturun', [20, 150, 600], st('prop'), 1],
  ['bomb', 'Büyük Etki', 'patlayıcı oluşturun', [10, 80, 300], st('bomb'), 2],
  ['orb', 'Küre Bilgesi', 'küre oluşturun', [5, 40, 150], st('orb'), 1],
  ['combo', 'Uyumlu İkili', 'güçlü taş birleştirin', [5, 40, 150], st('combo'), 10],
  ['blocks', 'Yol Açan', 'engel kaldırın', [50, 500, 2500], st('blocks'), 9],
  ['cascade', 'Zincirleme', 'halkalık zincir kurun', [4, 6, 8], st('cascade'), 0],
  ['spare', 'Tutumlu Kurmay', 'hamle artırın', [50, 400, 1500], st('spare'), 8],
  ['build', 'Onarım Ustası', 'onarım tamamlayın', [5, 20, 41], tasksDone, 4],
  ['place', 'Kışlanın Kalbi', 'mekânı bitirin', [1, 5, 10], function () { var t = tasksDone(); return placeEnds().filter(function (e) { return t > e; }).length; }, 6],
  ['cards', 'Koleksiyoncu', 'farklı eser bulun', [10, 25, 40], uniqueCards, 9],
  ['daily', 'Sadık Nöbetçi', 'günlük sandık açın', [3, 15, 50], st('bonus'), 8]
];
var TIER_C = [10, 20, 40];
function achState(a) {
  var claimed = Math.min(3, int(D().ach[a[0]])), v = a[4]();
  return { claimed: claimed, v: v, next: a[3][Math.min(2, claimed)], ready: claimed < 3 && v >= a[3][claimed] };
}
function claimAch(a) {
  var s = achState(a); if (!s.ready) return;
  D().ach[a[0]] = s.claimed + 1; toast(give({ c: TIER_C[s.claimed] })); persist();
}
var SET_REWARD = { c: 60, b: '?' };
function setReady(i) { var d = D(); return !d.sets[i] && SETS[i][2].every(function (c, k) { return d.cards[i * 5 + k]; }); }
function claimSet(i) { if (!setReady(i)) return; D().sets[i] = 1; toast(give(SET_REWARD)); persist(); }

/* ---------------- Etkinlikler ---------------- */
var REGATTA = [[10, { c: 10 }], [30, { c: 15 }], [50, { b: '?' }], [80, { c: 20 }], [110, { card: 1 }], [150, { c: 30 }], [190, { b: '?' }], [240, { c: 40, card: 1 }]];
var BOOK = [];
(function () { for (var i = 1; i <= 30; i++) BOOK.push([i, i % 10 === 0 ? { b: '?', c: 10 } : i === 15 || i === 25 ? { card: 1 } : i % 5 === 0 ? { c: 15 } : { c: 5 }]); })();
/* dönem bitince hak edilmiş ama alınmamış ödüller kendiliğinden verilir */
function flush(ev, table, field) {
  var n = 0;
  table.forEach(function (row, i) { if (ev[field] >= row[0] && !ev.claimed[i]) { ev.claimed[i] = 1; give(row[1]); n++; } });
  if (n) toast('Bekleyen ' + n + ' etkinlik ödülü eklendi');
}
function regatta() {
  var d = D(), id = weekendId(today()), r = d.regatta;
  if (r && r.claimed && r.id !== id) { flush(r, REGATTA, 'pts'); d.regatta = r = null; persist(); }
  if (!id) return null;
  if (!r || !r.claimed) r = d.regatta = { id: id, pts: 0, claimed: {} };
  return r;
}
function book() {
  var d = D(), id = monthId(today()), b = d.book;
  if (b && b.claimed && b.id !== id) { flush(b, BOOK, 'n'); b = null; persist(); }
  if (!b || !b.claimed) b = d.book = { id: id, n: 0, claimed: {} };
  return b;
}
function claimRow(ev, table, field, i) { if (ev && !ev.claimed[i] && ev[field] >= table[i][0]) { ev.claimed[i] = 1; toast(give(table[i][1])); persist(); } }
function readyRows(ev, table, field) { return ev ? table.filter(function (row, i) { return ev[field] >= row[0] && !ev.claimed[i]; }).length : 0; }
function claimAll(ev, table, field) {
  var msgs = [];
  table.forEach(function (row, i) { if (ev[field] >= row[0] && !ev.claimed[i]) { ev.claimed[i] = 1; msgs.push(give(row[1])); } });
  if (msgs.length) toast(msgs.length + ' ödül alındı'); persist();
}

/* ---------------- DOM ---------------- */
function h(tag, cls) {
  var n = document.createElement(tag); if (cls) n.className = cls;
  for (var i = 2; i < arguments.length; i++) add(n, arguments[i]);
  return n;
}
function add(n, c) {
  if (c === null || c === undefined || c === false) return n;
  if (Array.isArray(c)) c.forEach(function (x) { add(n, x); });
  else n.appendChild(typeof c === 'object' ? c : document.createTextNode(String(c)));
  return n;
}
function btn(text, cls, fn, disabled) {
  var b = h('button', 'so-btn ' + (cls || ''), text); b.type = 'button';
  if (disabled) b.disabled = true;
  b.addEventListener('click', function (e) { e.stopPropagation(); if (root.Sfx) { try { root.Sfx.play('tick'); } catch (x) {} } try { fn(b); } catch (x) { if (root.console) console.error(x); } });
  return b;
}
function img(name, cls) { var i = h('img', cls); i.alt = ''; i.src = root.Art && root.Art.url ? root.Art.url(name) : 'img/' + name + '.webp'; return i; }
function bar(v, max) { var i = h('i'); i.style.width = Math.min(100, Math.round(v * 100 / max)) + '%'; return h('div', 'so-bar', i); }

/* tam ekran panel */
var view = null;
function open(title, tabs, render, opts) {
  close(true);
  var el = h('div', 'so'), head = h('header', 'so-head'), body = h('div', 'so-body'), bar_ = h('nav', 'so-tabs'), foot = h('footer', 'so-foot');
  add(head, [btn('\u2039', 'so-round', function () { back(); }), h('h2', '', title), h('span', 'so-space')]);
  head.firstChild.setAttribute('aria-label', 'Geri');
  add(el, [head, bar_, body, foot]);
  view = { el: el, body: body, foot: foot, tabs: tabs || [], tab: tabs && tabs.length ? tabs[0][0] : '', render: render, bar: bar_, onClose: opts && opts.onClose, onTab: opts && opts.onTab };
  (document.getElementById('app') || document.body).appendChild(el);
  draw();
  return view;
}
function draw() {
  if (!view) return;
  var v = view, keep = v.body.scrollTop, same = v.drawn === v.tab;
  v.bar.textContent = ''; v.bar.style.display = v.tabs.length ? '' : 'none';
  v.tabs.forEach(function (t) { v.bar.appendChild(btn(t[1], 'so-tab' + (t[0] === v.tab ? ' on' : ''), function () { if (v.tab === t[0]) return; v.tab = t[0]; if (v.onTab) v.onTab(t[0]); draw(); })); });
  v.body.textContent = ''; v.foot.textContent = '';
  v.render(v.body, v.tab, v.foot);
  v.body.scrollTop = same ? keep : 0; v.drawn = v.tab;
}
function close(silent) {
  if (!view) return;
  var v = view; view = null;
  if (v.sheet) v.sheet = null;
  if (v.onClose) v.onClose();
  if (v.el.parentNode) v.el.parentNode.removeChild(v.el);
  if (!silent && ctx && ctx.goHome) { try { ctx.goHome(); } catch (e) {} }
}
/* panel üstü küçük pencere; dialog(başlık, içerik, [[yazı, sınıf, işlev]]) */
function dialog(title, content, actions) {
  if (!view) return;
  closeDialog();
  var card = h('div', 'so-card', h('h3', '', title), content, h('div', 'so-actions', actions.map(function (a) {
    return btn(a[0], a[1], function (b) { if (a[2] && a[2](b) === false) return; if (wrap.parentNode) wrap.parentNode.removeChild(wrap); if (view && view.sheet === wrap) view.sheet = null; });
  })));
  var wrap = h('div', 'so-veil', card);
  view.el.appendChild(wrap); view.sheet = wrap;
}
function closeDialog() { if (view && view.sheet) { view.sheet.parentNode.removeChild(view.sheet); view.sheet = null; return true; } return false; }
function back() {
  if (!view) return false;
  if (closeDialog()) return true;
  if (view.up && view.up()) return true;
  close(); return true;
}

/* ---------------- Ekranlar ---------------- */
function claimBtn(ready, done, fn) { return done ? h('span', 'so-done', '\u2713') : btn('Al', 'primary so-claim', function () { fn(); draw(); }, !ready); }
function ladder(body, ev, table, field, unit) {
  table.forEach(function (row, i) {
    var got = ev && ev.claimed[i], ready = ev && ev[field] >= row[0] && !got;
    add(body, h('div', 'so-step' + (ready ? ' ready' : got ? ' got' : ''), h('em', '', i + 1), h('div', 'so-grow', h('b', '', label(row[1])), h('small', '', row[0] + unit)),
      claimBtn(ready, got, function () { claimRow(ev, table, field, i); })));
  });
}
function dayTab(body) {
      var q = daily(), all = q.tasks.every(function (t) { return t.done; });
      add(body, h('p', 'so-note', 'İlerleme kazandığınız bölümlerden sayılır. Görevler her gece yenilenir.'));
      var chest = function () {
        add(body, h('div', 'so-hero', img(q.bonus ? 'i_chestopen' : 'i_chest', 'so-chest'), h('h3', '', 'Günün Sandığı'), h('p', '', '20 altın, 1 güçlendirici ve 1 eski eser'),
          q.bonus ? h('p', 'so-done', 'Bugünkü sandık açıldı') : btn('Sandığı aç', 'primary', function () { claimBonus(); draw(); }, !all)));
      };
      if (all && !q.bonus) chest();
      /* alınabilecekler en üstte, alınmış olanlar en altta */
      var rank = function (t) { return t.done ? 2 : t.p >= TASKS[t.id].n ? 0 : 1; };
      q.tasks.map(function (t, i) { return [t, i]; }).sort(function (x, y) { return rank(x[0]) - rank(y[0]) || x[1] - y[1]; }).forEach(function (r) {
        var t = r[0], i = r[1], n = TASKS[t.id].n;
        add(body, h('div', 'so-row', h('div', 'so-grow', h('b', '', taskText(t)), bar(t.p, n), h('small', '', t.p + ' / ' + n + ' · ' + TASK_C + ' altın')), claimBtn(t.p >= n, t.done, function () { claimTask(i); })));
      });
      if (!all || q.bonus) chest();
}
function achTab(body) {
      ACH.map(function (a) { return [a, achState(a)]; }).sort(function (x, y) { return (y[1].ready - x[1].ready) || ((x[1].claimed === 3) - (y[1].claimed === 3)); }).forEach(function (p) {
        var a = p[0], s = p[1], stars = h('span', 'so-tiers'), i;
        for (i = 0; i < 3; i++) add(stars, h('i', i < s.claimed ? 'on' : ''));
        add(body, h('div', 'so-row', medal(EMBLEMS[a[5]][1], '#22406E', 44), h('div', 'so-grow', h('b', '', a[1]), stars, h('small', '', s.claimed === 3 ? 'Tamamlandı' : s.next + ' ' + a[2] + ' · ' + TIER_C[s.claimed] + ' altın'), bar(Math.min(s.v, s.next), s.next)), claimBtn(s.ready, s.claimed === 3, function () { claimAch(a); })));
      });
}
function regTab(body, foot) {
      var day = today();
      var r = regatta(), left = r ? r.id + 3 - day : (5 - dow(day) + 7) % 7;
      add(body, h('div', 'so-banner', medal(EMBLEMS[5][1], '#1F5C63', 72), h('div', 'so-grow', h('h3', '', 'Boğaz Regatası'),
        h('p', '', r ? (left > 1 ? 'Bitmesine ' + left + ' gün' : 'Bugün son gün') + ' · ' + r.pts + ' puan' : 'Cuma günü başlar · ' + left + ' gün kaldı'),
        h('small', '', 'Galibiyet 10, zor bölüm 20 puan; artan hamleler ek puan getirir.'))));
      ladder(body, r, REGATTA, 'pts', ' puan');
      if (readyRows(r, REGATTA, 'pts') > 1) add(foot, btn('Hepsini al', 'primary wide', function () { claimAll(r, REGATTA, 'pts'); draw(); }));
}
function bookTab(body, foot) {
      var day = today();
      var b = book(), x = new Date(day * DAY), end = Math.round(Date.UTC(x.getUTCFullYear(), x.getUTCMonth() + 1, 0) / DAY) - day;
      add(body, h('div', 'so-banner', medal(SETS[0][2][3][1], '#6E1F2F', 72), h('div', 'so-grow', h('h3', '', 'Hatıra Defteri'), h('p', '', b.n + ' / 30 sayfa · ' + (end ? end + ' gün kaldı' : 'son gün')),
        h('small', '', 'Her galibiyet bir sayfa, zor bölüm iki sayfa. Tüm ödüller ücretsiz.'))));
      ladder(body, b, BOOK, 'n', '. sayfa');
      if (readyRows(b, BOOK, 'n') > 1) add(foot, btn('Hepsini al', 'primary wide', function () { claimAll(b, BOOK, 'n'); draw(); }));
}
var TABS = { day: dayTab, reg: regTab, book: bookTab, ach: achTab };
function openTasks() {
  open('Görevler', [['day', 'Bugün'], ['reg', 'Regata'], ['book', 'Defter'], ['ach', 'Başarım']], function (body, tab, foot) { TABS[tab](body, foot); });
}
function openCollection() {
  open('Koleksiyon', null, function (body) {
    var d = D();
    add(body, [h('p', 'so-note', uniqueCards() + ' / ' + CARDS.length + ' eser. Zor bölümler, günlük sandık ve etkinlikler eser kazandırır.'), bar(uniqueCards(), CARDS.length)]);
    SETS.forEach(function (s, i) {
      var have = s[2].filter(function (c, k) { return d.cards[i * 5 + k]; }).length, grid = h('div', 'so-set');
      s[2].forEach(function (c, k) {
        var own = d.cards[i * 5 + k];
        var cell = h('button', 'so-item' + (own ? '' : ' none'), medal(c[1], s[1], 54, !own), h('small', '', own ? c[0] : 'Bulunmadı'));
        cell.type = 'button';
        if (own) cell.addEventListener('click', function () { dialog(c[0], h('div', 'so-center', medal(c[1], s[1], 132), h('p', '', s[0] + ' takımı · ' + own + ' adet bulundu')), [['Kapat', 'alt']]); });
        add(grid, cell);
      });
      add(body, h('section', 'so-box', h('div', 'so-line', h('h3', 'so-grow', s[0]), h('small', '', have + ' / 5')), grid,
        d.sets[i] ? h('p', 'so-done', 'Takım ödülü alındı') : have === 5 ? btn('Takım ödülü · 60 altın + güç', 'primary wide', function () { claimSet(i); draw(); }) : null));
    });
  });
}
/* ---------------- Dış arayüz ---------------- */
function counters(x) {
  x = obj(x); var st_ = obj(x.stats), sp = obj(st_.specials), colors = [], blocks = 0, b = obj(st_.blocks), k;
  for (var i = 0; i < 6; i++) colors.push(int(st_.colors && st_.colors[i]));
  for (k in b) blocks += int(b[k]);
  return { level: int(x.level), hard: int(x.hard), movesLeft: int(x.movesLeft), colors: colors, blocks: blocks, combos: int(st_.combos), maxCascade: int(st_.maxCascade),
    specials: { arrow: int(sp.arrow), prop: int(sp.prop), bomb: int(sp.bomb), orb: int(sp.orb) } };
}
function safe(f, fallback) { return function () { if (!ctx) return fallback; try { return f.apply(null, arguments); } catch (e) { if (root.console) console.error(e); return fallback; } }; }
var Social = {
  init: function (c) { ctx = c; try { D(); daily(); regatta(); book(); persist(); if (Social._club) Social._club.init(); } catch (e) { if (root.console) console.error(e); } },
  onWin: safe(function (x) {
    var w = counters(x), s = D().stats, k;
    var inc = function (key, n) { if (n) s[key] = int(s[key]) + n; };
    inc('wins', 1); if (w.hard) inc('hard', 1);
    w.colors.forEach(function (n, i) { inc('c' + i, n); });
    for (k in w.specials) inc(k, w.specials[k]);
    inc('combo', w.combos); inc('blocks', w.blocks); inc('spare', w.movesLeft);
    s.cascade = Math.max(int(s.cascade), w.maxCascade);
    progressTasks(w);
    var r = regatta(); if (r) r.pts += (w.hard ? 20 : 10) + Math.min(10, Math.floor(w.movesLeft / 2));
    var b = book(); b.n = Math.min(30, b.n + (w.hard ? 2 : 1));
    if (w.hard) toast(addCard().text);
    if (Social._club) Social._club.win();
    persist();
  }),
  onLose: safe(function () {}),
  onTask: safe(function (x) {
    var i = int(obj(x).index), s = D().stats;
    s.tasks = Math.max(int(s.tasks), i + 1);
    var place = placeEnds().indexOf(i);
    if (place >= 0 && Social._club) Social._club.gift(place);
    persist();
  }),
  homeButtons: safe(function () {
    var q = daily(), r = regatta(), b = book(), tasks = 0, sets = 0, i;
    q.tasks.forEach(function (t) { if (!t.done && t.p >= TASKS[t.id].n) tasks++; });
    if (!q.bonus && q.tasks.every(function (t) { return t.done; })) tasks++;
    ACH.forEach(function (a) { if (achState(a).ready) tasks++; });
    for (i = 0; i < SETS.length; i++) if (setReady(i)) sets++;
    tasks += readyRows(r, REGATTA, 'pts') + readyRows(b, BOOK, 'n');
    var mk = function (key, image, text, badge, fn) { return { key: key, img: image, src: 'img/' + image + '.webp', label: text, badge: badge ? String(badge) : '', open: safe(fn) }; };
    return [mk('club', 'i_trophy', 'Bölük', '', function () { if (Social._club) Social._club.open(); }), mk('quests', 'i_check', 'Görevler', tasks, openTasks),
      mk('album', 'i_book', 'Koleksiyon', sets, openCollection)];
  }, []),
  back: safe(back, false),
  /* club.js için ortak parçalar */
  _kit: { get ctx() { return ctx; }, h: h, add: add, btn: btn, img: img, bar: bar, open: open, close: close, draw: draw, dialog: dialog, closeDialog: closeDialog, view: function () { return view; },
    emblem: emblem, EMBLEMS: EMBLEMS, addCard: function () { var r = addCard(); persist(); return r; }, D: D, S: S, persist: persist, toast: toast, today: today, level: level, int: int, obj: obj },
  _data: { CARDS: CARDS, SETS: SETS, ACH: ACH, TASKS: TASKS, REGATTA: REGATTA, BOOK: BOOK }
};
root.Social = Social;
})(window);
