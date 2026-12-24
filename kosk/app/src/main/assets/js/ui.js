/* Boğaz Köşkü - ekranlar, ekonomi ve kayıt. Global: UI */
(function (root) {
'use strict';
var $ = function (id) { return document.getElementById(id); };
var KEY = 'bk1', LIFE_MS = 20 * 60 * 1000;
var TASKS = [
  { cost: 1, name: 'Zemini ve duvarları onar', say: 'Parkeler yeniden nefes aldı. Ceviz kokusunu duyuyor musunuz?' },
  { cost: 2, name: 'Pencereler ve ipek perdeler', say: 'Boğaz yeniden salonun içinde. Babaannem bu manzarayı çok severdi.' },
  { cost: 3, name: 'Kristal avizeyi yak', say: 'Avize yıllar sonra ilk kez ışıldıyor. Gözlerime inanamıyorum.' },
  { cost: 3, name: 'Şömine ve yaldızlı ayna', say: 'Şömine hazır. Kış akşamları artık burada geçer.' },
  { cost: 4, name: 'Kanepe, halı ve yeşillikler', say: 'Salon tamam! Köşk eski ihtişamına kavuştu. İlk davet sizin şerefinize.' }];
var LINES = [
  'Yalı yıllardır kapalıydı. Birlikte ayağa kaldıralım mı?',
  'Güzel bir başlangıç. Sırada pencereler var.',
  'Perdeler takıldı. Akşam için bir avize şart.',
  'Işıklar yandı. Şömine bizi bekliyor.',
  'Az kaldı. Salonu döşeyip tamamlayalım.',
  'Salon muhteşem oldu. Yeni odalar çok yakında.'];
var BOOST = {
  hammer: { name: 'Çekiç', price: 120, help: 'Çekiç: bir kareye dokunun' },
  glove: { name: 'Eldiven', price: 100, help: 'Eldiven: iki komşu taşı serbestçe değiştirin' },
  rowblast: { name: 'Sıra temizleyici', price: 140, help: 'Bir sıraya dokunun' },
  shuffle: { name: 'Karıştır', price: 80, help: '' } };
var PRE = { arrow: { art: 'sp_arrowh', name: 'Ok', price: 80 }, bomb: { art: 'sp_bomb', name: 'Patlayıcı', price: 110 }, orb: { art: 'sp_orb', name: 'Küre', price: 150 } };
var TUT = {
  1: ['g0', 'Yan yana iki taşı kaydırarak üç aynı taşı hizalayın.'],
  2: ['sp_arrowh', 'Dört taşı bir sıraya dizin: ok oluşur, bütün sırayı temizler.'],
  3: ['sp_prop', 'Kare şeklinde dört taş pervane yaratır; hedefe doğru uçar.'],
  4: ['sp_bomb', 'L veya T şekli patlayıcı yaratır; çevresini dağıtır.'],
  5: ['sp_orb', 'Beş taşı düz hizalayın: küre, bir rengin tamamını toplar.'] };
var BLOCKS = {
  crate: ['b_crate1', 'Ahşap sandık: yanında eşleştirme yaparak kırın.'],
  vase: ['b_vase2', 'Porselen vazo: iki darbede kırılır.'],
  ivy: ['b_ivy', 'Sarmaşık taşı tutar: eşleştirerek kurtarın.'],
  dust: ['b_dust2', 'Toz: üzerindeki taşı temizleyince silinir.'],
  drawer: ['b_drawer0', 'Çekmece yalnızca kendi rengindeki eşleşmeyle açılır.'],
  marble: ['b_marble', 'Mermer kırılmaz; taşlar yanından kayar.'] };
var GIFTS = [{ coins: 50 }, { hammer: 1 }, { coins: 80 }, { arrow: 1 }, { rowblast: 1 }, { coins: 120 }, { coins: 200, orb: 1 }];

/* ---------------- Kayıt ---------------- */
function fresh() {
  return { v: 1, level: 1, stars: 0, coins: 300, lives: 5, lifeAt: 0, tasks: 0, streak: 0,
    inv: { hammer: 2, glove: 2, rowblast: 2, shuffle: 2, arrow: 2, bomb: 2, orb: 1 },
    chests: {}, daily: { last: '', i: 0 }, set: { music: true, sfx: true, vib: true }, seen: {} };
}
var S = fresh();
function load() {
  try {
    var o = JSON.parse(localStorage.getItem(KEY));
    if (o && o.v === 1) { var d = fresh(); for (var k in d) if (o[k] === undefined) o[k] = d[k]; for (var j in d.inv) if (o.inv[j] === undefined) o.inv[j] = d.inv[j]; S = o; }
  } catch (e) {}
}
function save() { try { localStorage.setItem(KEY, JSON.stringify(S)); } catch (e) {} }
function tickLives() {
  if (S.lives >= 5) { S.lifeAt = 0; return; }
  if (!S.lifeAt) S.lifeAt = Date.now();
  var n = Math.floor((Date.now() - S.lifeAt) / LIFE_MS);
  if (n > 0) { S.lives = Math.min(5, S.lives + n); S.lifeAt = S.lives >= 5 ? 0 : S.lifeAt + n * LIFE_MS; save(); }
}
function loseLife() { tickLives(); if (S.lives > 0) S.lives--; if (!S.lifeAt) S.lifeAt = Date.now(); S.streak = 0; save(); }

/* ---------------- Yardımcılar ---------------- */
var screen = 'home', modalBack = null, cine = false, lastBack = 0, toastT = 0;
function art(n) { return '<img src="' + Art.url(n) + '" alt="">'; }
function bust(f) { return '<div class="bust">' + art('selin_' + f) + '</div>'; }
function el(html) { var d = document.createElement('div'); d.innerHTML = html; return d.firstChild; }
function on(node, f) { if (node) node.addEventListener('click', function (e) { Sfx.play('tick'); f(e); }); }
function toast(t) { var n = $('toast'); n.textContent = t; n.classList.add('on'); clearTimeout(toastT); toastT = setTimeout(function () { n.classList.remove('on'); }, 1800); }
function show(name) {
  screen = name;
  ['home', 'game', 'map'].forEach(function (s) { $(s).classList.toggle('on', s === name); });
}
/* opts.back: geri tuşu davranışı; opts.x: kapatma düğmesi */
function modal(html, opts) {
  opts = opts || {};
  var c = $('card');
  c.innerHTML = (opts.x ? '<button class="x" data-x>&times;</button>' : '') + html;
  c.style.animation = 'none'; void c.offsetWidth; c.style.animation = '';
  modalBack = opts.back || (opts.x ? closeModal : null);
  $('modal').classList.add('on');
  var x = c.querySelector('[data-x]'); if (x) on(x, function () { modalBack(); });
  Array.prototype.forEach.call(c.querySelectorAll('[data-a]'), function (b) { on(b, function () { var f = opts.a && opts.a[b.getAttribute('data-a')]; if (f) f(b); }); });
  return c;
}
function closeModal() { $('modal').classList.remove('on'); modalBack = null; }
function closeSheet() { $('sheet').classList.remove('on'); }
function levelCount() { return LEVELS.length; }
function levelDef(n) {
  var base = LEVELS[(n - 1) % levelCount()];
  if (n <= levelCount()) return base;
  var d = {}; for (var k in base) d[k] = base[k]; d.moves = Math.max(8, base.moves - 2); d.n = n; return d;
}
function goalArt(g) {
  if (g.type === 'color') return 'g' + g.color;
  if (g.type === 'crate') return 'b_crate1';
  if (g.type === 'vase') return 'b_vase2';
  if (g.type === 'dust') return 'b_dust2';
  if (g.type === 'drawer') return 'b_drawer' + (g.color || 0);
  return 'b_' + g.type;
}
function hardTag(d) { return d.hard ? '<div class="tag">' + (d.hard > 1 ? 'Çok Zor' : 'Zor') + ' Bölüm</div>' : ''; }

/* ---------------- Ana ekran ---------------- */
function roomArt(n) { return 'room1_' + Math.min(5, n); }
function setRoom() {
  var name = roomArt(S.tasks);
  if ($('homeBg').getAttribute('data-room') === name) return;
  Art.load(name, function () {
    if (roomArt(S.tasks) !== name) return;
    $('homeBg').setAttribute('data-room', name);
    $('homeBg').innerHTML = '<div class="layer"><div class="art" style="background-image:url(\'' + Art.url(name) + '\')"></div></div>';
  });
}
function renderTop() {
  tickLives();
  var left = '';
  if (S.lives < 5) { var ms = Math.max(0, LIFE_MS - (Date.now() - S.lifeAt)), m = Math.floor(ms / 60000), s = Math.floor(ms / 1000) % 60; left = '<small>' + m + ':' + (s < 10 ? '0' : '') + s + '</small>'; }
  $('topbar').innerHTML = '<div class="stat panel">' + art('i_heart') + '<b>' + S.lives + '</b>' + left + '</div><div class="stat panel">' + art('i_coin') + '<b>' + S.coins + '</b></div><div class="stat panel">' + art('i_star') + '<b>' + S.stars + '</b></div>';
}
function today() { var d = new Date(); return d.getFullYear() + '-' + (d.getMonth() + 1) + '-' + d.getDate(); }
function chestInfo() { var done = S.level - 1, next = Math.floor(done / 5) * 5 + 5; return { have: done % 5, next: next }; }
function renderHome() {
  setRoom(); renderTop();
  var canTask = S.tasks < TASKS.length && S.stars >= TASKS[S.tasks].cost, gift = S.daily.last !== today(), ch = chestInfo();
  var side = [['tasks', 'i_hammerwork', 'Onarım', canTask ? '!' : ''], ['gift', 'i_gift', 'Hediye', gift ? '!' : ''], ['chest', 'i_chest', 'Sandık', ch.have + '/5'], ['map', 'i_map', 'Harita', ''], ['set', 'i_settings', 'Ayarlar', '']];
  $('side').innerHTML = side.map(function (b) { return '<button data-k="' + b[0] + '" id="side_' + b[0] + '"><span class="round">' + art(b[1]) + (b[3] ? '<span class="badge">' + b[3] + '</span>' : '') + '</span><span class="lbl">' + b[2] + '</span></button>'; }).join('');
  Array.prototype.forEach.call($('side').children, function (b) {
    on(b, function () { var k = b.getAttribute('data-k'); if (k === 'tasks') openTasks(); else if (k === 'gift') openGift(); else if (k === 'chest') openChestInfo(); else if (k === 'map') openMap(); else openSettings(); });
  });
  $('speech').textContent = canTask ? 'Yıldızınız hazır. Onarıma başlayalım mı?' : LINES[S.tasks];
  $('homeSelin').src = Art.url(canTask || S.tasks >= 5 ? 'selin_happy' : 'selin_idle');
  $('playBtn').textContent = (S.level > levelCount() ? 'Usta Turu · ' : 'Oyna · Bölüm ') + S.level;
}
function goHome() { closeModal(); closeSheet(); Board.unload(); G = null; show('home'); renderHome(); }

/* ---------------- Onarım ---------------- */
function openTasks() {
  var h = '<button class="x" id="sheetX">&times;</button><h2>Büyük Salon · ' + S.tasks + '/' + TASKS.length + '</h2>';
  TASKS.forEach(function (t, i) {
    var cls = i < S.tasks ? 'done' : i > S.tasks ? 'locked' : '';
    h += '<div class="task ' + cls + '">' + art(i < S.tasks ? 'i_check' : i > S.tasks ? 'i_lock' : 'i_hammerwork') + '<p>' + t.name + '</p>' +
      (i < S.tasks ? '' : '<button class="btn primary" data-t="' + i + '"' + (i > S.tasks ? ' disabled' : '') + '>' + art('i_star') + t.cost + '</button>') + '</div>';
  });
  $('sheetBody').innerHTML = h; $('sheet').classList.add('on');
  on($('sheetX'), closeSheet);
  Array.prototype.forEach.call($('sheetBody').querySelectorAll('[data-t]'), function (b) {
    on(b, function () {
      var i = +b.getAttribute('data-t'), t = TASKS[i];
      if (i !== S.tasks) return;
      if (S.stars < t.cost) { toast('Yıldız yetersiz. Bölüm kazanarak toplayın.'); return; }
      modal('<h2>' + t.name + '</h2><p>' + t.cost + ' yıldız harcanacak.</p><div class="rule"></div><div class="row"><button class="btn alt" data-a="no">Vazgeç</button><button class="btn primary" data-a="yes">Onar</button></div>',
        { back: closeModal, a: { no: closeModal, yes: function () { closeModal(); closeSheet(); restore(i); } } });
    });
  });
}
var cineEnd = null;
function restore(i) {
  var t = TASKS[i];
  if (i !== S.tasks || S.stars < t.cost) return;
  S.stars -= t.cost; S.tasks++; save();
  var name = roomArt(S.tasks);
  cine = true; $('home').classList.add('cine');
  Art.load(name, function () {
    var bg = $('homeBg'), layer = el('<div class="reveal"><div class="art" style="background-image:url(\'' + Art.url(name) + '\')"></div></div>'), beam = el('<div class="beam"></div>'), motes = [];
    bg.appendChild(layer); bg.appendChild(beam);
    for (var k = 0; k < 28; k++) { var m = el('<i class="mote"></i>'); m.style.left = (Math.random() * 96) + '%'; m.style.top = (25 + Math.random() * 70) + '%'; m.style.animationDelay = (Math.random() * 1.8) + 's'; bg.appendChild(m); motes.push(m); }
    void layer.offsetWidth;
    setTimeout(function () { layer.classList.add('go'); beam.classList.add('go'); Sfx.play('restore'); Sfx.vibrate(20); }, 350);
    setTimeout(function () {
      beam.style.opacity = 0;
      var say = el('<div class="cinesay panel">' + art('selin_head') + '<p>' + t.say + '</p><button class="btn primary" id="cineOk" style="min-width:0;padding:8px 16px;font-size:16px">Devam</button></div>');
      $('home').appendChild(say);
      cineEnd = function () { cineEnd = null; say.parentNode.removeChild(say); cine = false; $('home').classList.remove('cine'); bg.removeAttribute('data-room'); renderHome(); };
      on(say.querySelector('#cineOk'), cineEnd);
    }, 2700);
  });
}

/* ---------------- Hediye, sandık, ayarlar ---------------- */
function give(r) { for (var k in r) { if (k === 'coins') S.coins += r[k]; else S.inv[k] += r[k]; } save(); }
function prizeArt(k) { return k === 'coins' ? 'i_coin' : BOOST[k] ? 'bo_' + k : PRE[k].art; }
function prizeName(k, n) { return k === 'coins' ? n + ' altın' : (BOOST[k] || PRE[k]).name + ' x' + n; }
function prizes(r) { return '<div class="prizes">' + Object.keys(r).map(function (k) { return '<div>' + art(prizeArt(k)) + prizeName(k, r[k]) + '</div>'; }).join('') + '</div>'; }
function openGift() {
  var can = S.daily.last !== today(), i = S.daily.i % 7;
  var h = '<h2>Günlük Hediye</h2><div class="gifts">' + GIFTS.map(function (g, k) {
    var key = g.orb ? 'orb' : Object.keys(g)[0];
    return '<div class="gift ' + (k < i ? 'got' : k === i && can ? 'today' : '') + '">' + (k + 1) + '. gün' + art(prizeArt(key)) + (g.orb ? '200 + küre' : g.coins ? g.coins : 'x1') + '</div>';
  }).join('') + '</div><div class="col"><button class="btn primary" data-a="get"' + (can ? '' : ' disabled') + '>' + (can ? 'Hediyeyi Al' : 'Yarın tekrar gelin') + '</button></div>';
  modal(h, { x: true, a: { get: function () {
    if (S.daily.last === today()) return;
    var r = GIFTS[S.daily.i % 7]; S.daily.last = today(); S.daily.i = (S.daily.i + 1) % 7; give(r); Sfx.play('star');
    modal('<h2>Hediyeniz</h2>' + prizes(r) + '<div class="col"><button class="btn primary" data-a="ok">Teşekkürler</button></div>', { back: closeModal, a: { ok: closeModal } });
    renderHome();
  } } });
}
function chestReward(n) { var list = [{ coins: 100, hammer: 1 }, { coins: 120, bomb: 1, rowblast: 1 }, { coins: 150, orb: 1, shuffle: 1 }, { coins: 250, hammer: 1, orb: 1 }]; return list[(n / 5 - 1) % 4]; }
function openChestInfo() {
  var c = chestInfo();
  modal('<h2>Köşk Sandığı</h2><img class="portrait" style="height:120px" src="' + Art.url('i_chest') + '" alt=""><p>Bölüm ' + c.next + ' tamamlandığında açılır.</p><p><b>' + c.have + ' / 5</b></p>' + prizes(chestReward(c.next)), { x: true });
}
function openSettings() {
  var row = function (k, n) { return '<button class="toggle ' + (S.set[k] ? 'on' : '') + '" data-a="t" data-k="' + k + '"><span>' + n + '</span><i class="switch"></i></button>'; };
  var a = {
    t: function (b) { var k = b.getAttribute('data-k'); S.set[k] = !S.set[k]; b.classList.toggle('on', S.set[k]); Sfx.config(S.set); save(); },
    how: openHow,
    reset: function () {
      modal('<h2>Sıfırlansın mı?</h2><p>Bölümler, yıldızlar, altınlar ve onarımlar silinir.</p><div class="rule"></div><div class="row"><button class="btn alt" data-a="no">Vazgeç</button><button class="btn warn" data-a="yes">Sıfırla</button></div>',
        { back: openSettings, a: { no: openSettings, yes: function () { var set = S.set; S = fresh(); S.set = set; save(); $('homeBg').removeAttribute('data-room'); goHome(); toast('İlerleme sıfırlandı'); } } });
    } };
  modal('<h2>Ayarlar</h2><div class="rule"></div>' + row('music', 'Müzik') + row('sfx', 'Ses efektleri') + row('vib', 'Titreşim') +
    '<div class="col"><button class="btn alt" data-a="how">Nasıl Oynanır</button>' + (screen === 'game' ? '' : '<button class="btn warn" data-a="reset">Sıfırla</button>') + '</div><p class="dev">Svi App Developer</p>', { x: true, a: a });
}
function openHow() {
  var rows = [['g1', 'Komşu taşları kaydırıp üç veya daha fazlasını hizalayın.'], ['sp_arrowh', 'Dörtlü sıra: ok. Bir sırayı temizler.'], ['sp_prop', 'Kare: pervane. Bir hedefe uçar.'], ['sp_bomb', 'L ya da T: patlayıcı.'], ['sp_orb', 'Beşli sıra: küre. Bir rengi toplar.']];
  modal('<h2>Nasıl Oynanır</h2>' + rows.map(function (r) { return '<div class="how">' + art(r[0]) + '<p>' + r[1] + '</p></div>'; }).join('') + '<p>Güçlü taşları birbiriyle değiştirirseniz etkileri birleşir.</p>', { x: true, back: openSettings });
}

/* ---------------- Harita ---------------- */
function openMap() {
  show('map');
  var W = $('map').clientWidth, H = $('map').clientHeight, step = 92, N = Math.max(levelCount(), Math.ceil(S.level / 10) * 10), total = N * step + 190;
  var pts = [], i;
  for (i = 1; i <= N; i++) pts.push({ x: W / 2 + Math.sin((i - 1) * .95) * W * .27, y: total - 80 - (i - 1) * step });
  var d = 'M' + pts[0].x + ' ' + pts[0].y;
  for (i = 1; i < N; i++) { var a = pts[i - 1], b = pts[i], my = (a.y + b.y) / 2; d += ' C' + a.x + ' ' + my + ' ' + b.x + ' ' + my + ' ' + b.x + ' ' + b.y; }
  var h = '<svg width="' + W + '" height="' + total + '"><path d="' + d + '" fill="none" stroke="rgba(8,14,28,.75)" stroke-width="12" stroke-linecap="round"/><path d="' + d + '" fill="none" stroke="#C9A24B" stroke-width="3" stroke-dasharray="2 11" stroke-linecap="round"/></svg>';
  for (i = 1; i <= N; i++) {
    var p = pts[i - 1], cls = i < S.level ? 'done' : i === S.level ? 'cur' : 'locked', def = LEVELS[(i - 1) % levelCount()];
    h += '<button class="node ' + cls + '" data-n="' + i + '" style="left:' + p.x + 'px;top:' + p.y + 'px">' + i + (def.hard ? '<span class="hard">' + (def.hard > 1 ? 'Çok Zor' : 'Zor') + '</span>' : '') + '</button>';
    if (i % 5 === 0) h += '<img class="mchest" src="' + Art.url(i < S.level ? 'i_chestopen' : 'i_chest') + '" style="left:' + (p.x + (p.x > W / 2 ? -58 : 58)) + 'px;top:' + p.y + 'px" alt="">';
  }
  var mp = $('mapPath'); mp.style.height = total + 'px'; mp.innerHTML = h;
  Array.prototype.forEach.call(mp.querySelectorAll('.node'), function (n) { on(n, function () { var k = +n.getAttribute('data-n'); if (k === S.level) openPre(); else toast(k < S.level ? 'Bu bölümü tamamladınız' : 'Önceki bölümleri tamamlayın'); }); });
  $('mapScroll').scrollTop = pts[Math.min(N, S.level) - 1].y - H * .62;
}

/* ---------------- Bölüm öncesi ---------------- */
var picked = {};
function noLives() {
  var price = 150;
  modal('<h2>Can kalmadı</h2>' + bust('worry') + '<p>Her 20 dakikada bir can yenilenir.</p><div class="col"><button class="btn primary" data-a="buy"' + (S.coins < price ? ' disabled' : '') + '>Canları doldur · ' + art('i_coin') + price + '</button><button class="btn alt" data-a="no">Bekleyeceğim</button></div>',
    { back: closeModal, a: { no: closeModal, buy: function () { if (S.coins < price) return; S.coins -= price; S.lives = 5; S.lifeAt = 0; save(); closeModal(); if (screen === 'home') renderHome(); openPre(); } } });
}
function openPre() {
  tickLives();
  if (S.lives <= 0) { noLives(); return; }
  var n = S.level, def = levelDef(n);
  var probe = Core.create(def, 1, {});
  picked = {};
  var h = '<h2>' + (n > levelCount() ? 'Usta Turu ' : 'Bölüm ') + n + '</h2>' + hardTag(def) +
    '<h3>Hedefler</h3><div class="row">' + probe.goals.map(function (g) { return '<div class="goal">' + art(goalArt(g)) + '<b>' + g.total + '</b></div>'; }).join('') + '</div>' +
    '<h3>Galibiyet serisi ' + Math.min(3, S.streak) + '/3</h3><div class="pips">' + ['arrow', 'bomb', 'orb'].map(function (k, i) { return '<img class="' + (S.streak > i ? 'on' : '') + '" src="' + Art.url(PRE[k].art) + '" alt="">'; }).join('') + '</div>' +
    '<h3>Başlangıç güçleri</h3><div class="row pre">' + Object.keys(PRE).map(function (k) { return '<button class="tile ' + (S.inv[k] ? '' : 'empty') + '" data-a="p" data-k="' + k + '">' + art(PRE[k].art) + '<span class="badge">' + (S.inv[k] || '+') + '</span></button>'; }).join('') + '</div>' +
    '<div class="col"><button class="btn primary" data-a="go" id="startBtn">Başla</button></div>';
  modal(h, { x: true, a: {
    p: function (b) {
      var k = b.getAttribute('data-k');
      if (!S.inv[k]) { buy(k, PRE[k], openPre); return; }
      picked[k] = !picked[k]; b.classList.toggle('sel', picked[k]);
    },
    go: function () { startLevel(n); } } });
}
function buy(k, item, back) {
  modal('<h2>' + item.name + '</h2><img class="portrait" style="height:96px" src="' + Art.url(item.art || 'bo_' + k) + '" alt=""><p>3 adet ' + item.price * 2 + ' altın. Kasanızda ' + S.coins + ' altın var.</p><div class="row" style="margin-top:14px"><button class="btn alt" data-a="no">Vazgeç</button><button class="btn primary" data-a="yes"' + (S.coins < item.price * 2 ? ' disabled' : '') + '>Al</button></div>',
    { back: back, a: { no: back, yes: function () { if (S.coins < item.price * 2) return; S.coins -= item.price * 2; S.inv[k] += 3; save(); Sfx.play('coin'); back(); renderBoosters(); } } });
}

/* ---------------- Oyun ---------------- */
var G = null, tipQueue = [], seedOverride = null;
function startLevel(n, seed) {
  closeModal(); closeSheet();
  var def = levelDef(n);
  var pre = Object.keys(picked).filter(function (k) { return picked[k] && S.inv[k] > 0; });
  pre.forEach(function (k) { S.inv[k]--; });
  picked = {};
  if (seed === undefined) seed = seedOverride !== null ? seedOverride : (Date.now() ^ (Math.random() * 1e9)) >>> 0;
  var game = Core.create(def, seed, { pre: pre, streak: Math.min(3, S.streak) });
  save();
  G = { n: n, def: def, game: game, extra: 0, over: false, started: false, shown: game.goals.map(function (g) { return g.left; }), startMoves: game.moves };
  show('game');
  $('lvlName').textContent = (n > levelCount() ? 'Usta Turu ' : 'Bölüm ') + n + (def.hard ? (def.hard > 1 ? ' · Çok Zor' : ' · Zor') : '');
  $('goals').innerHTML = game.goals.map(function (g, i) { return '<div class="goal" id="goal' + i + '">' + art(goalArt(g)) + '<b>' + g.left + '</b></div>'; }).join('');
  setMoves(game.moves); setFace('idle'); renderBoosters();
  $('tip').classList.remove('on'); $('praise').className = '';
  Board.load(game);
  queueTips(n, game);
}
function queueTips(n, game) {
  tipQueue = [];
  if (n <= 5 && !S.seen['t' + n]) tipQueue.push({ key: 't' + n, tip: TUT[n], guide: true });
  var found = {};
  game.cells.forEach(function (row) { row.forEach(function (c) { if (!c) return; if (c.block) found[c.block.type] = 1; if (c.ivy) found.ivy = 1; if (c.dust) found.dust = 1; }); });
  Object.keys(found).forEach(function (k) { if (!S.seen['b' + k] && BLOCKS[k]) tipQueue.push({ key: 'b' + k, tip: BLOCKS[k] }); });
  setTimeout(nextTip, 700);
}
function nextTip() {
  var t = $('tip'), g = G;
  if (!g || g.over) return;
  var q = tipQueue.shift();
  if (!q) { t.classList.remove('on'); return; }
  S.seen[q.key] = 1; save(); g.guiding = !!q.guide;
  t.innerHTML = art(q.tip[0]) + '<p>' + q.tip[1] + '</p><button id="tipOk">Anladım</button>';
  t.classList.add('on');
  on($('tipOk'), function () { Board.setGuide(null); Board.armHint(); nextTip(); });
  if (q.guide) {
    var h = g.game.hint();
    if (h) Board.setGuide(h.a, h.b);
  }
}
function setMoves(n) { $('moves').textContent = n; $('moves').parentNode.classList.toggle('low', n <= 5); if (G) setFace(n <= 5 && !G.over ? 'worry' : G.face === 'worry' ? 'idle' : G.face || 'idle'); }
function setFace(f) {
  if (G) G.face = f;
  var img = $('face');
  /* selin_head tek görsel; ruh hali tam boy görselin yüz kesitinden alınır */
  if (f === 'idle') { img.src = Art.url('selin_head'); img.style.cssText = ''; }
  else { img.src = Art.url('selin_' + f); img.style.cssText = 'width:300%;height:auto;max-width:none;margin-left:-101%;margin-top:-10%'; }
}
function renderBoosters() {
  var b = $('boosters');
  b.innerHTML = Object.keys(BOOST).map(function (k) { return '<button class="tile ' + (S.inv[k] ? '' : 'empty') + (Board.booster() === k ? ' active' : '') + '" data-k="' + k + '" aria-label="' + BOOST[k].name + '">' + art('bo_' + k) + '<span class="badge">' + (S.inv[k] || '+') + '</span></button>'; }).join('');
  Array.prototype.forEach.call(b.children, function (btn) { on(btn, function () { pickBooster(btn.getAttribute('data-k')); }); });
}
function pickBooster(k) {
  if (!G || G.over || Board.isBusy()) return;
  if (!S.inv[k]) { Board.setBooster(null); renderBoosters(); buy(k, BOOST[k], closeModal); return; }
  Board.setGuide(null); $('tip').classList.remove('on'); tipQueue = [];
  if (k === 'shuffle') { useBooster(k); return; }
  var onNow = Board.booster() === k;
  Board.setBooster(onNow ? null : k); renderBoosters();
  if (!onNow) toast(BOOST[k].help);
}
function useBooster(k, p, p2) {
  var g = G; if (!g) return;
  Board.act(function () {
    var steps = g.game.booster(k, p, p2);
    if (steps.length) { S.inv[k]--; save(); g.started = true; }
    renderBoosters(); return steps;
  });
  renderBoosters();
}
function flyImg(src, from, to, size, dur, done) {
  var i = document.createElement('img'); i.src = src; i.style.width = i.style.height = size + 'px';
  i.style.transform = 'translate3d(' + (from[0] - size / 2) + 'px,' + (from[1] - size / 2) + 'px,0)';
  $('fly').appendChild(i); void i.offsetWidth;
  i.style.transition = 'transform ' + dur + 'ms cubic-bezier(.5,-.25,.6,1)';
  i.style.transform = 'translate3d(' + (to[0] - size / 2) + 'px,' + (to[1] - size / 2) + 'px,0) scale(.85)';
  setTimeout(function () { if (i.parentNode) i.parentNode.removeChild(i); if (done) done(); }, dur);
}
var flying = 0;
var hooks = {
  goal: function (i, left, client) {
    var g = G, box = $('goal' + i); if (!g || !box) return;
    var apply = function () {
      if (G !== g) return;
      g.shown[i] = Math.min(g.shown[i], left);
      var b = box.querySelector('b'); b.innerHTML = g.shown[i] ? g.shown[i] : '&#10003;';
      box.classList.toggle('done', !g.shown[i]);
      box.classList.remove('bump'); void box.offsetWidth; box.classList.add('bump');
      Sfx.play('goal');
    };
    var r = box.querySelector('img').getBoundingClientRect();
    if (client && flying < 14) { flying++; flyImg(box.querySelector('img').src, client, [r.left + r.width / 2, r.top + r.height / 2], 34, 480, function () { flying--; apply(); }); }
    else apply();
  },
  moves: setMoves,
  coins: function (add, client) { if (client) { var r = $('face').parentNode.getBoundingClientRect(); flyImg(Art.url('i_coin'), client, [r.left + 38, r.top + 38], 24, 520); } },
  praise: function (w) { word(w); if (G && G.game.moves > 5) { setFace('happy'); var g = G; setTimeout(function () { if (G === g && g.face === 'happy' && !g.over) setFace('idle'); }, 1600); } },
  banner: function (t) { word(t, true); },
  booster: function (k, p, p2) { useBooster(k, p, p2); renderBoosters(); },
  settled: function () {
    var g = G; if (!g || g.over) return;
    if (g.game.moves < g.startMoves) g.started = true;
    if (g.started && (g.guiding || $('tip').classList.contains('on'))) { g.guiding = false; nextTip(); }
    if (g.game.state === 'won') win(g);
    else if (g.game.state === 'lost') offerMoves(g);
  }
};
function word(w, small) { var p = $('praise'); p.textContent = w; p.className = small ? 'small' : ''; void p.offsetWidth; p.classList.add('go'); }

/* ---------------- Sonuç ---------------- */
function win(g) {
  g.over = true; Board.locked = true; Board.setGuide(null); $('tip').classList.remove('on'); Board.setBooster(null);
  var steps = g.game.finale();
  var coins = 40 + g.game.coins, stars = g.def.hard ? 2 : 1;
  var firstChest = g.n % 5 === 0 && !S.chests[g.n];
  S.coins += coins; S.stars += stars; S.streak = Math.min(3, S.streak + 1);
  if (g.n === S.level) S.level++;
  if (firstChest) S.chests[g.n] = 1;
  var reward = firstChest ? chestReward(g.n) : null;
  if (reward) give(reward);
  save();
  setFace('happy'); word('Tebrikler'); Sfx.play('win');
  setTimeout(function () {
    if (G !== g) return;
    Board.play(steps).then(function () { setTimeout(function () { if (G === g) winCard(g, coins, stars, reward); }, 350); });
  }, 800);
}
function winCard(g, coins, stars, reward) {
  var st = ''; for (var i = 0; i < stars; i++) st += art('i_star');
  var done = function () {
    if (reward) {
      modal('<h2>Köşk Sandığı</h2><img class="portrait" style="height:120px" src="' + Art.url('i_chestopen') + '" alt="">' + prizes(reward) + '<div class="col"><button class="btn primary" data-a="ok" id="chestOk">Al</button></div>', { back: goHome, a: { ok: goHome } });
      Sfx.play('star');
    } else goHome();
  };
  modal('<h2>Bölüm ' + g.n + ' Tamam</h2><div class="bigstar">' + st + '</div>' + bust('happy') + '<div class="rule"></div><div class="reward">' + art('i_coin') + '<span id="cnt">0</span></div><div class="col"><button class="btn primary" data-a="ok" id="winOk">Devam</button></div>', { back: done, a: { ok: done } });
  Sfx.play('star', 150);
  var t0 = Date.now();
  (function count() { var e = $('cnt'); if (!e) return; var k = Math.min(1, (Date.now() - t0) / 900); e.textContent = '+' + Math.round(coins * k); if (k < 1) requestAnimationFrame(count); })();
}
function offerMoves(g) {
  g.over = true; Board.locked = true; Board.setBooster(null); setFace('worry');
  var price = 90 * Math.pow(2, g.extra);
  var no = function () { fail(g); };
  modal('<h2>Hamle bitti</h2>' + bust('worry') + '<p>Az kaldı. Beş hamle daha ister misiniz?</p><p>Kasanız: ' + S.coins + ' altın</p><div class="col"><button class="btn primary" data-a="yes" id="moreBtn"' + (S.coins < price ? ' disabled' : '') + '>+5 Hamle · ' + art('i_coin') + price + '</button><button class="btn alt" data-a="no" id="giveUp">Vazgeç</button></div>',
    { back: no, a: { no: no, yes: function () {
      if (S.coins < price) return;
      S.coins -= price; save(); g.extra++; g.over = false; closeModal(); Board.locked = false; setFace('idle');
      var steps = g.game.addMoves(5);
      Board.play(steps).then(function () { setMoves(g.game.moves); Board.armHint(); });
    } } });
}
function fail(g) {
  loseLife(); Sfx.play('lose');
  var again = function () { goHome(); openPre(); };
  modal('<h2>Bu sefer olmadı</h2>' + bust('worry') + '<p>Bir can gitti. Kalan can: ' + S.lives + '</p><div class="col"><button class="btn primary" data-a="again" id="againBtn">Tekrar Dene</button><button class="btn alt" data-a="home" id="homeBtn">Ana Ekran</button></div>', { back: goHome, a: { again: again, home: goHome } });
}
function askQuit() {
  var g = G; if (!g || g.over) return;
  Board.setBooster(null); renderBoosters();
  if (!g.started) { goHome(); return; }
  modal('<h2>Bölümden çıkılsın mı?</h2><p>Bir can kaybedersiniz ve galibiyet seriniz sıfırlanır.</p><div class="rule"></div><div class="row"><button class="btn primary" data-a="no">Devam et</button><button class="btn warn" data-a="yes">Çık</button></div>',
    { back: closeModal, a: { no: closeModal, yes: function () { loseLife(); goHome(); } } });
}

/* ---------------- Geri tuşu ---------------- */
root.gameBack = function () {
  if (cine) { if (cineEnd) cineEnd(); return 'ok'; }
  if ($('modal').classList.contains('on')) { if (modalBack) modalBack(); return 'ok'; }
  if ($('sheet').classList.contains('on')) { closeSheet(); return 'ok'; }
  if (screen === 'game') { if (Board.booster()) { Board.setBooster(null); renderBoosters(); } else askQuit(); return 'ok'; }
  if (screen === 'map') { goHome(); return 'ok'; }
  if (Date.now() - lastBack < 2000) return 'exit';
  lastBack = Date.now(); toast('Çıkmak için tekrar basın'); return 'ok';
};

/* ---------------- Açılış ---------------- */
function boot() {
  load(); Sfx.config(S.set);
  Art.preload(function () {
    Array.prototype.forEach.call(document.querySelectorAll('[data-art]'), function (i) { i.src = Art.url(i.getAttribute('data-art')); });
    Board.init($('board'), hooks);
    Art.load('bg_map', function () { $('mapBg').style.backgroundImage = 'url(' + Art.url('bg_map') + ')'; });
    $('gameBg').style.backgroundImage = 'url(' + Art.url('bg_board') + ')';
    on($('playBtn'), openPre); on($('quitBtn'), askQuit); on($('gameSet'), openSettings); on($('mapBack'), goHome);
    show('home'); renderHome();
    setInterval(function () { if (screen === 'home' && !cine && S.lives < 5) renderTop(); }, 1000);
    UI.ready = true;
  });
}
var UI = {
  ready: false,
  get save() { return S; },
  get game() { return G && G.game; },
  get over() { return !!(G && G.over); },
  get screen() { return screen; },
  startLevel: startLevel, goHome: goHome,
  setSeed: function (s) { seedOverride = s; }
};
root.UI = UI;
boot();
})(window);
