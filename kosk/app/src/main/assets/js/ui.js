/* İstanbul Boğazı - ekranlar, ekonomi ve kayıt. Global: UI */
(function (root) {
'use strict';
var $ = function (id) { return document.getElementById(id); };
var KEY = 'bk1', LIFE_MS = 20 * 60 * 1000;
/* Mekânlar tablo ile tanımlıdır: yeni mekân eklemek için bir satır yeterli. lines = her görevden önceki söz */
var ROOMS = [
  { name: 'Karargâh Salonu', opened: 'Karargâh Salonu açıldı', tasks: [
    [1, 'Zemini ve duvarları onar', 'Parkeler yeniden nefes aldı. Cila kokusunu duyuyor musunuz?'],
    [2, 'Pencereler ve perdeler', 'Boğaz yeniden salonun içinde. Nöbet tutmak bile keyifli olurdu.'],
    [3, 'Kristal avizeyi yak', 'Avize yıllar sonra ilk kez ışıldıyor. İtiraf edeyim, nefesimi tutmuştum.'],
    [3, 'Şömine ve yaldızlı ayna', 'Şömine hazır. Kış akşamları için mazeretiniz kalmadı.'],
    [4, 'Koltuklar, halı ve yeşillikler', 'Salon tamam! İlk kahveyi sizin şerefinize pişiriyorum.']],
    lines: ['Merhaba, ben Yüzbaşı Salih. Bu kışla yıllardır sizi bekliyor; birlikte hayata döndürelim mi?', 'Güzel başlangıç. Sırada pencereler var; manzara hazır, çerçevesi eksik.', 'Perdeler takıldı. Akşam için size bir avize lazım.', 'Işıklar yandı. Şömine sabırsızlanıyor.', 'Az kaldı. Salonu döşeyip bitirelim.'] },
  { name: 'Koğuş', opened: 'Koğuş açıldı', tasks: [
    [6, 'Zemini ve pencereleri onar', 'İçeri ışık girdi. Tahtalar bile gıcırdamayı bıraktı.'],
    [6, 'Ranzalar ve temiz battaniyeler', 'Battaniyeler cetvelle ölçülmüş gibi. Ben yapmadım, yemin ederim.'],
    [7, 'Dolaplar ve döküm soba', 'Soba çıtırdıyor. Eski kışla geceleri böyle ısınırmış.'],
    [8, 'Lambaları yak, postalları diz', 'Koğuş hazır. Postallar sırada; sizden bir selam yeter.']],
    lines: ['Sırada koğuş. Tozu silkelemeye hazır mısınız?', 'Zemin sağlam. Ranzaları içeri alalım.', 'Yataklar tamam; bir soba ve dolap gerek.', 'Son dokunuş: lambalar.'] },
  { name: 'Yemekhane ve Mutfak', opened: 'Yemekhane açıldı', tasks: [
    [6, 'Çinileri ve ocağı yenile', 'Çiniler tek tek temizlendi. Her biri ayrı desen, fark ettiniz mi?'],
    [6, 'Bakır kazanları parlat', 'Kazanlar ayna gibi. Saçımı bile düzeltebiliyorum.'],
    [7, 'Uzun masaları kur', 'Masalar yerinde. Kalabalık bir sofra burayı güzelleştirir.'],
    [8, 'Sofrayı hazırla', 'Çorba kaynıyor. İlk kase sizin.']],
    lines: ['Aç karnına plan yapamıyorum. Mutfağa geçelim.', 'Ocak hazır; kazanlar parlatılmayı bekliyor.', 'Şimdi oturacak yer lazım.', 'Sofrayı kuralım, davet sizden.'] },
  { name: 'Talim Avlusu', opened: 'Talim Avlusu açıldı', tasks: [
    [6, 'Taş zemini döşe', 'Taşlar yerine oturdu. Adım sesleri bile düzgün çıkıyor.'],
    [6, 'Kemerleri onar', 'Kemerler dimdik. Ustalarına selam olsun.'],
    [7, 'Parkur ipleri ve kirişler', 'Parkur hazır. İlk turu ben koşayım, siz süre tutun.'],
    [8, 'Ağaçlar, banklar ve flamalar', 'Avlu canlandı. Flamalar rüzgârı pek sevdi.']],
    lines: ['Dışarı çıkalım; avlu bizi bekliyor.', 'Zemin tamam, sıra kemerlerde.', 'Talim parkurunu yeniden kuralım.', 'Biraz yeşil ve gölge fena olmaz.'] },
  { name: 'Harita Odası', opened: 'Harita Odası açıldı', tasks: [
    [6, 'Rafları ve paftaları düzenle', 'Paftalar rulo rulo yerinde. Aradığımı ilk kez buluyorum.'],
    [6, 'Büyük harita masası', 'Masa geniş, plan hazır. Kahveyi kenara koyun lütfen.'],
    [7, 'Küreler ve telgraf', 'Telgraf tıkırdadı: “Harika iş çıkarıyorsunuz.” Tamam, onu ben yazdım.'],
    [8, 'Pirinç lambaları yak', 'Harita odası ışıl ışıl. Burada geç saatlere kalınır.']],
    lines: ['Rulo haritalar karışmış. Harita Odası’na bakalım.', 'Raflar düzenli; ortaya bir masa gerek.', 'Küreleri ve telgrafı onaralım.', 'Akşam çalışması için ışık lazım.'] },
  { name: 'Demirhane ve Silahhane', opened: 'Demirhane açıldı', tasks: [
    [5, 'Ocağı ve körüğü onar', 'Ocak harlandı. Demirin dili çözülüyor.'],
    [6, 'Örsleri yerine koy', 'Örsün sesi tok. İyi demir iyi örs ister.'],
    [6, 'Kılıç ve tüfek raflarını kur', 'Raflar dizildi; hepsi törenlik, pırıl pırıl.'],
    [7, 'Zırh sehpalarını parlat', 'Demirhane hazır. Orduya hazırlık başlıyor.']],
    lines: ['Sırada demirhane. Ocağı yeniden yakalım.', 'Ocak hazır; örsler nerede?', 'Raflar boş duruyor.', 'Son bir parlatma kaldı.'] },
  { name: 'Ahır', opened: 'Ahır açıldı', tasks: [
    [5, 'Kemerli tavanı onar', 'Tonozlar sapasağlam. Taş işçiliğine bakın.'],
    [6, 'Bölmeler ve saman', 'Mis gibi saman kokusu. Hapşırmazsam iyi.'],
    [6, 'Eyerler ve fenerler', 'Deriler yağlandı, fenerler yandı.'],
    [7, 'Atları yuvalarına getir', 'Hoş geldiniz demek size düşer. Havuç cebimde.']],
    lines: ['Ahıra uğrayalım; atlar haber bekliyor.', 'Tavan tamam, sıra bölmelerde.', 'Eyerleri ve fenerleri unutmayalım.', 'Artık misafirlerimizi çağırabiliriz.'] },
  { name: 'Tophane', opened: 'Tophane açıldı', tasks: [
    [5, 'Döküm fırınlarını onar', 'Fırınlar yeniden nefes alıyor.'],
    [6, 'Kalıpları hazırla', 'Kalıplar ölçüsünde. Sabrın mimarisi bu.'],
    [6, 'Tunç topları parlat', 'Tunç, güneş gibi parlıyor. Törene hazırlar.'],
    [7, 'Top arabalarını kur', 'Tophane tamam. Ustalık geri döndü.']],
    lines: ['Tophane bizi bekliyor. Fırınlar soğuk.', 'Sıra kalıplarda.', 'Tunçlar parlatılmalı.', 'Arabalar hazır olunca tamam.'] },
  { name: 'Nizamiye ve Saat Kulesi', opened: 'Nizamiye açıldı', tasks: [
    [6, 'Büyük kapıyı onar', 'Kapı ardına kadar açık. Kışla yeniden misafir kabul ediyor.'],
    [6, 'Cepheyi ve bahçeyi düzenle', 'Taşlar temiz, bahçe yeşil. Vapurdakiler dönüp bakacak.'],
    [7, 'İskele ve fenerler', 'Fenerler yandı. Boğaz bize göz kırpıyor.'],
    [8, 'Saat kulesini çalıştır', 'Saat yeniden vuruyor. Bu kışlayı siz hayata döndürdünüz; teşekkür ederim.']],
    lines: ['Geldik büyük finale: nizamiye ve saat kulesi.', 'Kapı tamam, cephe bizi bekliyor.', 'İskeleyi ve fenerleri kuralım.', 'Tek eksik saatin sesi.'] },
  { name: 'Liman ve Tersane', opened: 'Liman açıldı', tasks: [
    [5, 'Rıhtımı döşe', 'Rıhtım sağlam. Gemiler yanaşabilir.'],
    [6, 'Vinçleri ve ambarları onar', 'Vinç dönüyor, ambarlar dolmaya hazır.'],
    [6, 'Yelkenlileri donat', 'Yelkenler açıldı. Ne manzara ama.'],
    [7, 'Deniz fenerini yak', 'Fener yandı. Kışla da çevresi de sizinle yeniden doğdu; teşekkür ederim.']],
    lines: ['Halil Komutan’ın gittiği yol: liman. Onaralım.', 'Rıhtım tamam, vinçler paslı.', 'Gemiler donatılmayı bekliyor.', 'Son ışık sizin: deniz feneri.'] }];
var TASKS = [], LINES = [];
ROOMS.forEach(function (room, r) { room.first = TASKS.length; room.tasks.forEach(function (t, k) { TASKS.push({ cost: t[0], name: t[1], say: t[2], room: r, k: k }); LINES.push(room.lines[k]); }); });
LINES.push('Kışla ve çevresi ihtişamına kavuştu. Yeni bölümlerde keyfinize bakın.');
/* Her on bölümde bir gelen yeni parça (sıra = geliş sırası) */
var ELEMENTS = [
  ['safe', 'b_safe3', 'Kasa', 'Yanında eşleştirme yaparak ya da güçlü taşlarla vurarak kasayı darbe darbe açın.'],
  ['web', 'b_web', 'Örümcek Ağı', 'Ağdaki taşı eşleştirin; hiç ağ temizlemediğiniz hamlede ağ komşu taşa yayılır.'],
  ['key', 'b_key', 'Antika Anahtar', 'Altındaki taşları temizleyip anahtarı pirinç çıkış yuvasına indirin.'],
  ['glass', 'b_glass3', 'Kristal Fanus', 'Fanus altındaki taşı kendi rengiyle eşleştirerek camı kat kat çatlatın.'],
  ['turn', 'b_turn', 'Döner Tabla', 'Tabla her hamleden sonra üzerindeki dört taşı saat yönünde döndürür.'],
  ['cabinet', 'b_cabinet', 'Vitrin', 'Vitrindeki her eşyayı, yanında kendi renginde eşleştirme yaparak alın.'],
  ['clock', 'b_clock', 'Kurmalı Saat', 'Sayaç sıfıra inmeden saatli taşı temizleyin, yoksa üç hamle kaybedersiniz.'],
  ['belt', 'b_belt', 'Yürüyen Halı', 'Halının üzerindeki her şey, her hamleden sonra bir kare ilerler.'],
  ['oyster', 'b_oysterc', 'İnci İstiridyesi', 'İstiridye yalnızca açıkken darbe alır; iki darbede incisini bırakır.'],
  ['chandelier', 'b_chand3', 'Büyük Avize', 'Dev avizeyi darbelerle indirin; o da her üç hamlede tahtaya yeni engel bırakır.'],
  ['candle', 'b_candle1', 'Şamdan', 'Yanında eşleştirme yapınca yanar, dört hamle sonra söner. Hepsini aynı anda yakın.'],
  ['veil', 'b_veil', 'Örtülü Taş', 'Örtü taşın rengini gizler; yanında eşleştirme yaparak kaldırın.'],
  ['flood', 'b_valve', 'Su Baskını', 'Su her dört hamlede yükselir. Suyu kesmek için bütün vanaları kapatın.'],
  ['portal', 'b_portala', 'Gizli Geçit', 'Geçide düşen taş, eşi olan çıkıştan yoluna devam eder.'],
  ['piano', 'b_piano', 'Piyano', 'Sıradaki notanın renginde, piyanonun yanında eşleştirme yapın.'],
  ['samovar', 'b_samovar', 'Semaver', 'Dört kez yanında eşleştirin; dolunca tahtaya iki güçlü taş ikram eder.'],
  ['carpet', 'b_carpetroll', 'Rulo Halı', 'Her darbe halıyı bir kare toplar. Tamamen sarın.'],
  ['mosaic', 'b_mosaic1', 'Gömülü Mozaik', 'Tozun altındaki resmi, bütün karelerini temizleyerek ortaya çıkarın.'],
  ['cat', 'b_cat', 'Kışla Kedisi', 'Kedi bir taşa kurulur ve her hamlede yer değiştirir. Üç kez dokundurup uğurlayın.'],
  ['tower', 'b_tower3', 'Saat Kulesi', 'Kulenin gösterdiği renkte eşleştirmeler üç kat etkilidir. Saati yeniden kurun.']];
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
  return { sir: 0, relics: 0, relicAt: {}, relicScene: 0, v: 1, level: 1, stars: 0, coins: 300, lives: 5, lifeAt: 0, tasks: 0, streak: 0,
    inv: { hammer: 2, glove: 2, rowblast: 2, shuffle: 2, arrow: 2, bomb: 2, orb: 1 },
    chests: {}, usta: 0, lossRun: 0, chat: [], daily: { last: '', i: 0 }, set: { music: true, sfx: true, vib: true }, seen: {} };
}
var S = fresh();
function load() {
  try {
    var ham = localStorage.getItem(KEY);
    /* Yeni telefon ya da yeniden kurulum: Google yedeğinden dönen kayıt */
    if (!ham && root.Yerel && root.Yerel.oku) ham = root.Yerel.oku() || null;
    var o = JSON.parse(ham);
    if (o && o.v === 1) { var d = fresh(); o.tasks = Math.max(0, o.tasks | 0); for (var k in d) if (o[k] === undefined) o[k] = d[k]; for (var j in d.inv) if (o.inv[j] === undefined) o.inv[j] = d.inv[j]; S = o; }
  } catch (e) {}
}
function save() {
  var t = JSON.stringify(S);
  try { localStorage.setItem(KEY, t); } catch (e) {}
  try { if (root.Yerel && root.Yerel.yaz) root.Yerel.yaz(t); } catch (e2) {}
}
/* Geçiş reklamı yalnızca bölüm bitip ana ekrana dönülürken; 10 dakikada en fazla 1 kuralını uygulama tutar (Reklam.java) */
function adBreak() { try { if (root.Yerel && root.Yerel.reklam) root.Yerel.reklam(); } catch (e) {} }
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
/* Aynı ruh hali için birkaç yüz: her seferinde başka biri */
var FACES = { idle: ['idle', 'smile', 'aside'], happy: ['happy', 'grin', 'laugh', 'proud', 'wink'], worry: ['worry', 'think', 'doubt', 'scared'], lost: ['sad', 'worry', 'relief', 'think'] }, faceAt = {};
function face(f) { var a = FACES[f] || [f]; faceAt[f] = faceAt[f] === undefined ? Math.floor(Math.random() * a.length) : (faceAt[f] + 1) % a.length; return a[faceAt[f]]; }
function bust(f) { return '<div class="bust"><img src="img/salih_on_' + face(f) + '.webp" alt=""></div>'; }
function el(html) { var d = document.createElement('div'); d.innerHTML = html; return d.firstChild; }
function on(node, f) { if (node) node.addEventListener('click', function (e) { Sfx.play('tick'); f(e); }); }
function toast(t, ms) { var n = $('toast'); n.classList.toggle('uzun', !!ms); n.textContent = t; n.classList.add('on'); clearTimeout(toastT); toastT = setTimeout(function () { n.classList.remove('on'); }, ms || 1800); }
function show(name) {
  screen = name;
  ['home', 'game', 'map'].forEach(function (s) { $(s).classList.toggle('on', s === name); });
}
/* opts.back: geri tuşu davranışı; opts.x: kapatma düğmesi */
function modal(html, opts) {
  opts = opts || {};
  var c = $('card');
  c.classList.remove('newc');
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
function levelDef(n, usta) {
  var base = LEVELS[(n - 1) % levelCount()];
  if (!usta) return base;
  var d = {}; for (var k in base) d[k] = base[k]; d.moves = Math.max(8, base.moves - 2); return d;
}
function allDone() { return S.level > levelCount(); }
function ustaLevel() { return (S.usta % levelCount()) + 1; }
function goalArt(g) {
  if (g.type === 'color') return 'g' + g.color;
  if (g.type === 'crate') return 'b_crate1';
  if (g.type === 'vase') return 'b_vase2';
  if (g.type === 'dust') return 'b_dust2';
  if (g.type === 'drawer') return 'b_drawer' + (g.color || 0);
  var el0 = ELEMENTS.filter(function (e) { return e[0] === g.type; })[0];
  if (g.type === 'candle') return 'b_candle1';
  if (g.type === 'valve') return 'b_valve';
  return el0 ? el0[1] : 'b_' + g.type;
}
function hardTag(d) { return d.hard ? '<div class="tag">' + (d.hard > 1 ? 'Çok Zor' : 'Zor') + ' Bölüm</div>' : ''; }

/* ---------------- Ana ekran ---------------- */
/* görev sayısından oda ve aşama */
function curRoom(t) { return TASKS[Math.min(TASKS.length - 1, t)].room; }
function roomName(r, stage) { return 'room' + (r + 1) + '_' + stage; }
/* Görsel yoksa: aynı odanın önceki aşaması, o da yoksa önceki odanın son hali */
function resolveRoom(r, stage, cb) {
  var list = [], i, k;
  for (k = stage; k >= 0; k--) list.push(roomName(r, k));
  for (i = r - 1; i >= 0; i--) list.push(roomName(i, ROOMS[i].tasks.length));
  (function next(j) { Art.load(list[j], function () { if (Art.real[list[j]] || j === list.length - 1) cb(Art.real[list[j]] ? list[j] : list[0]); else next(j + 1); }); })(0);
}
function roomState() { var t = Math.min(TASKS.length, S.tasks), r = curRoom(t); return { r: r, done: t - ROOMS[r].first, total: ROOMS[r].tasks.length }; }
function artLayer(name) { return '<div class="art" style="background-image:url(\'' + Art.url(name) + '\')"></div>'; }
var wantRoom = '';
function setRoom() {
  var st = roomState(), key = roomName(st.r, st.done);
  wantRoom = key;
  if ($('homeBg').getAttribute('data-room') === key) return;
  resolveRoom(st.r, st.done, function (name) {
    if (wantRoom !== key) return;
    $('homeBg').setAttribute('data-room', key);
    $('homeBg').innerHTML = '<div class="layer">' + artLayer(name) + '</div>';
  });
}
function renderTop() {
  tickLives();
  var left = '';
  if (S.lives < 5) { var ms = Math.max(0, LIFE_MS - (Date.now() - S.lifeAt)), m = Math.floor(ms / 60000), s = Math.floor(ms / 1000) % 60; left = '<small>' + m + ':' + (s < 10 ? '0' : '') + s + '</small>'; }
  $('topbar').innerHTML = '<div class="stat panel">' + art('i_heart') + '<b>' + S.lives + '</b>' + left + '</div><div class="stat panel">' + art('i_coin') + '<b>' + S.coins + '</b></div><div class="stat panel">' + art('i_star') + '<b>' + S.stars + '</b></div>';
}
function today() { var d = new Date(); return d.getFullYear() + '-' + (d.getMonth() + 1) + '-' + d.getDate(); }
function chestInfo() { var done = allDone() ? S.usta : S.level - 1, next = Math.floor(done / 5) * 5 + 5; return { have: done % 5, next: next }; }
/* Salih'in kısa sözleri: tek satır, alttaki konuşma kutusunda */
function homeLine() { return S.tasks < TASKS.length && S.stars >= TASKS[S.tasks].cost ? 'Yıldızınız hazır. Onarıma başlayalım mı?' : LINES[Math.min(TASKS.length, S.tasks)]; }
function say(text, mood) { Dialog.play([{ who: 'salih', mood: mood || 'smile', text: text }], null, { clear: true }); }
function renderHome() {
  setRoom(); renderTop();
  var canTask = S.tasks < TASKS.length && S.stars >= TASKS[S.tasks].cost, gift = S.daily.last !== today(), ch = chestInfo();
  var side = [['tasks', 'i_hammerwork', 'Onarım', canTask ? '!' : ''], ['gift', 'i_gift', 'Hediye', gift ? '!' : ''], ['chest', 'i_chest', 'Sandık', ch.have + '/5'], ['map', 'i_map', 'Harita', ''], ['set', 'i_settings', 'Ayarlar', '']];
  $('side').innerHTML = side.map(function (b) { return '<button data-k="' + b[0] + '" id="side_' + b[0] + '"><span class="round">' + art(b[1]) + (b[3] ? '<span class="badge">' + b[3] + '</span>' : '') + '</span><span class="lbl">' + b[2] + '</span></button>'; }).join('');
  Array.prototype.forEach.call($('side').children, function (b) {
    on(b, function () { var k = b.getAttribute('data-k'); if (k === 'tasks') openTasks(); else if (k === 'gift') openGift(); else if (k === 'chest') openChestInfo(); else if (k === 'map') openMap(); else openSettings(); });
  });
  var rs = roomState();
  var ready = canTask || S.tasks >= TASKS.length, hf = 'salih_on_' + (ready ? ['happy', 'grin', 'proud'] : ['idle', 'smile', 'dream', 'aside'])[(S.tasks + S.level) % (ready ? 3 : 4)];
  Art.load(hf, function () { $('homeSalih').src = Art.url(hf); });
  $('roomChip').innerHTML = ROOMS[rs.r].name + ' <b>' + rs.done + '/' + rs.total + '</b><i>&#8250;</i>';
  Sfx.theme(Math.floor((Math.min(S.level, levelCount()) - 1) / 10));
  $('playBtn').disabled = !!dlg;
  $('playBtn').textContent = allDone() ? 'Usta Turu · ' + (S.usta + 1) : 'Oyna · Bölüm ' + S.level;
  $('soon').textContent = allDone() ? 'Yeni bölümler yolda' : '';
  renderSocial();
}
function goHome(quiet) { if (G && G.over) adBreak(); closeGallery(); closeModal(); closeSheet(); Board.unload(); G = null; show('home'); renderHome(); if (quiet !== true) homeTalk(); }
/* Ana ekrana gelince bekleyen muhabbet hemen başlar (her gelişte en çok bir tane); konuşma kutusu Oyna düğmesini kaplar, düğme konuşma bitince açılır */
function homeTalk() {
  if (!S.seen.intro) { S.seen.intro = 1; save(); Dialog.play('intro', null, { clear: true }); return; }
  if (root.Army && Army.pending && Army.pending()) { Army.homeButton().open(); return; } /* Muaz'ın terfi töreni */
  if (!sirScene()) chatter(true); }

/* ---------------- Onarım ---------------- */
function openTasks() {
  var rs = roomState(), room = ROOMS[rs.r];
  var h = '<button class="x" id="sheetX">&times;</button><h2>' + room.name + '</h2><div class="prog"><i style="width:' + rs.done / rs.total * 100 + '%"></i></div><p class="progt">' + rs.done + ' / ' + rs.total + ' onarım · Mekân ' + (rs.r + 1) + ' / ' + ROOMS.length + ' <button id="galBtn">Mekânları gez &#8250;</button></p>';
  room.tasks.forEach(function (t, k) {
    var i = room.first + k, cls = i < S.tasks ? 'done' : i > S.tasks ? 'locked' : '';
    h += '<div class="task ' + cls + '">' + art(i < S.tasks ? 'i_check' : i > S.tasks ? 'i_lock' : 'i_hammerwork') + '<p>' + t[1] + '</p>' +
      (i < S.tasks ? '' : '<button class="btn primary" data-t="' + i + '"' + (i > S.tasks ? ' disabled' : '') + '>' + art('i_star') + t[0] + '</button>') + '</div>';
  });
  $('sheetBody').innerHTML = h; $('sheet').classList.add('on');
  on($('sheetX'), closeSheet);
  on($('galBtn'), function () { closeSheet(); openGallery(); });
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
  S.stars -= t.cost; S.tasks++; save(); social('onTask', { index: i });
  var finished = t.k === ROOMS[t.room].tasks.length - 1;
  cine = true; $('home').classList.add('cine');
  resolveRoom(t.room, t.k + 1, function (name) {
    var bg = $('homeBg'), layer = el('<div class="reveal">' + artLayer(name) + '</div>'), beam = el('<div class="beam"></div>'), motes = [];
    bg.appendChild(layer); bg.appendChild(beam);
    for (var k = 0; k < 28; k++) { var m = el('<i class="mote"></i>'); m.style.left = (Math.random() * 96) + '%'; m.style.top = (25 + Math.random() * 70) + '%'; m.style.animationDelay = (Math.random() * 1.8) + 's'; bg.appendChild(m); motes.push(m); }
    void layer.offsetWidth;
    setTimeout(function () { layer.classList.add('go'); beam.classList.add('go'); Sfx.play('restore'); Sfx.vibrate(20); }, 350);
    setTimeout(function () {
      beam.style.opacity = 0;
      var end = function () { cine = false; $('home').classList.remove('cine'); bg.removeAttribute('data-room'); renderHome(); };
      var find = STORY.finds[i], after = function () {
        if (finished) Dialog.play(DIALOGS.places[t.room] || [], function () {
          roomDone(t.room, end);
        }, { clear: true });
        else end();
      };
      Dialog.play(['M:' + (DIALOGS.taskMoods[i] || 'happy') + '|' + (DIALOGS.tasks[i] || 'Güzel oldu komutanım.'), 'S:' + ['happy', 'proud', 'smile', 'explain', 'laugh', 'relief', 'talk', 'dream'][i % 8] + '|' + t.say], function () {
        if (!find) { after(); return; }
        Sfx.play('star');
        Dialog.play(find.lines, after, { clear: true, src: 'img/s_' + find.art + '.webp', title: find.title, note: find.note, ribbon: 'Buluntu', hold: find.art });
      }, { clear: true });
    }, 2700);
  });
}
/* Oda tamamlandı: sıradaki odanın perdesi açılır */
function roomDone(r, end) {
  var next = ROOMS[r + 1];
  resolveRoom(next ? r + 1 : r, next ? 0 : ROOMS[r].tasks.length, function (name) {
    var o = el('<div class="roomdone">' + artLayer(name) + '<div class="rd"><small>' + ROOMS[r].name + ' tamamlandı</small><h2>' + (next ? next.opened : 'Kışla tamamlandı') + '</h2><div class="rule"></div><button class="btn primary" id="roomOk">' + (next ? 'İçeri Girin' : 'Harika') + '</button></div></div>');
    $('home').appendChild(o); Sfx.play('win');
    cineEnd = function () { o.parentNode.removeChild(o); end(); };
    on(o.querySelector('#roomOk'), cineEnd);
  });
}
/* Tamamlanan odalar arasında gezinti */
var gal = null;
function openGallery() {
  var last = roomState().r;
  gal = { i: last, last: last };
  $('gallery').classList.add('on'); drawGallery(0);
}
function drawGallery(dir) {
  var i = gal.i, stage = Math.max(0, Math.min(ROOMS[i].tasks.length, S.tasks - ROOMS[i].first));
  resolveRoom(i, stage, function (name) {
    if (!gal || gal.i !== i) return;
    var a = $('galArt'); a.style.backgroundImage = "url('" + Art.url(name) + "')"; a.setAttribute('data-room', String(i + 1));
    a.className = ''; void a.offsetWidth; a.className = dir ? (dir > 0 ? 'inr' : 'inl') : 'inf';
  });
  $('galName').textContent = ROOMS[i].name;
  $('galInfo').textContent = stage + ' / ' + ROOMS[i].tasks.length + (stage === ROOMS[i].tasks.length ? ' · tamamlandı' : ' onarım');
  $('galPrev').disabled = i === 0; $('galNext').disabled = i === gal.last;
}
function galStep(d) { if (!gal) return; var i = gal.i + d; if (i < 0 || i > gal.last) return; gal.i = i; drawGallery(d); }
function closeGallery() { gal = null; $('gallery').classList.remove('on'); }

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
function chestReward(n) { var list = [{ coins: 100, hammer: 1, rowblast: 1 }, { coins: 120, bomb: 1, rowblast: 1, glove: 1 }, { coins: 150, orb: 1, shuffle: 1, hammer: 1 }, { coins: 250, hammer: 2, orb: 1, arrow: 1 }]; return list[(n / 5 - 1) % 4]; }
function openChestInfo() {
  var c = chestInfo();
  modal('<h2>Kışla Sandığı</h2><img class="portrait" style="height:120px" src="' + Art.url('i_chest') + '" alt=""><p>Bölüm ' + c.next + ' tamamlandığında açılır.</p><p><b>' + c.have + ' / 5</b></p>' + prizes(chestReward(c.next)), { x: true });
}
var GIZLILIK = 'https://sviapp.com/istanbul-bogazi/gizlilik/';
function izinVar() { try { return !!(root.Yerel && root.Yerel.izinVar && root.Yerel.izinVar()); } catch (e) { return false; } }
function openSettings() {
  var row = function (k, n) { return '<button class="toggle ' + (S.set[k] ? 'on' : '') + '" data-a="t" data-k="' + k + '"><span>' + n + '</span><i class="switch"></i></button>'; };
  var a = {
    t: function (b) { var k = b.getAttribute('data-k'); S.set[k] = !S.set[k]; b.classList.toggle('on', S.set[k]); Sfx.config(S.set); save(); },
    how: openHow,
    priv: function () { try { if (root.Yerel && root.Yerel.adresAc) root.Yerel.adresAc(GIZLILIK); else root.open(GIZLILIK, '_blank'); } catch (e) {} },
    ads: function () { try { if (root.Yerel && root.Yerel.izinAc) root.Yerel.izinAc(); } catch (e) {} },
    reset: function () {
      modal('<h2>Sıfırlansın mı?</h2><p>Bölümler, yıldızlar, altınlar ve onarımlar silinir.</p><div class="rule"></div><div class="row"><button class="btn alt" data-a="no">Vazgeç</button><button class="btn warn" data-a="yes">Sıfırla</button></div>',
        { back: openSettings, a: { no: openSettings, yes: function () { var set = S.set; S = fresh(); S.set = set; save(); $('homeBg').removeAttribute('data-room'); goHome(); toast('İlerleme sıfırlandı'); } } });
    } };
  modal('<h2>Ayarlar</h2><div class="rule"></div>' + row('music', 'Müzik') + row('sfx', 'Ses efektleri') + row('vib', 'Titreşim') +
    '<div class="col"><button class="btn alt" data-a="how">Nasıl Oynanır</button><button class="btn alt" data-a="priv">Gizlilik</button>' + (izinVar() ? '<button class="btn alt" data-a="ads">Reklam izinleri</button>' : '') + (screen === 'game' ? '' : '<button class="btn warn" data-a="reset">Sıfırla</button>') + '</div><p class="dev">Svi App Developer</p>', { x: true, a: a });
}
function openHow() {
  var rows = [['g1', 'Komşu taşları kaydırıp üç veya daha fazlasını hizalayın.'], ['sp_arrowh', 'Dörtlü sıra: ok. Bir sırayı temizler.'], ['sp_prop', 'Kare: pervane. Bir hedefe uçar.'], ['sp_bomb', 'L ya da T: patlayıcı.'], ['sp_orb', 'Beşli sıra: küre. Bir rengi toplar.']];
  modal('<h2>Nasıl Oynanır</h2>' + rows.map(function (r) { return '<div class="how">' + art(r[0]) + '<p>' + r[1] + '</p></div>'; }).join('') + '<p>Güçlü taşları birbiriyle değiştirirseniz etkileri birleşir.</p>', { x: true, back: openSettings });
}

/* ---------------- Harita ---------------- */
var MAP = null, STEP = 92, GAP = 78;
function openMap() {
  show('map');
  var W = $('map').clientWidth, H = $('map').clientHeight, N = levelCount();
  var total = N * STEP + Math.ceil(N / 10) * GAP + 190;
  var pts = [], i;
  for (i = 1; i <= N; i++) pts.push({ x: W / 2 + Math.sin((i - 1) * .95) * W * .27, y: total - 80 - (i - 1) * STEP - Math.ceil(i / 10) * GAP });
  MAP = { W: W, H: H, N: N, pts: pts, total: total, a: -1, b: -1 };
  var mp = $('mapPath'); mp.style.height = total + 'px'; mp.innerHTML = '';
  $('mapScroll').scrollTop = pts[Math.min(N, S.level) - 1].y - H * .62;
  renderMap();
}
/* Yalnızca görünen aralıktaki düğümler çizilir */
function renderMap() {
  if (!MAP || screen !== 'map') return;
  var top = $('mapScroll').scrollTop, pts = MAP.pts, N = MAP.N, W = MAP.W, a = 1, b = N, i;
  while (a < N && pts[a - 1].y > top + MAP.H + 220) a++;
  while (b > 1 && pts[b - 1].y < top - 220) b--;
  if (a === MAP.a && b === MAP.b) return;
  MAP.a = a; MAP.b = b;
  var d = '';
  for (i = Math.max(1, a - 1); i <= Math.min(N, b + 1); i++) {
    var p = pts[i - 1];
    if (!d) d = 'M' + p.x + ' ' + p.y;
    else { var q = pts[i - 2], my = (q.y + p.y) / 2; d += ' C' + q.x + ' ' + my + ' ' + p.x + ' ' + my + ' ' + p.x + ' ' + p.y; }
  }
  var h = '<svg width="' + W + '" height="' + MAP.total + '"><path d="' + d + '" fill="none" stroke="rgba(8,14,28,.75)" stroke-width="12" stroke-linecap="round"/><path d="' + d + '" fill="none" stroke="#C9A24B" stroke-width="3" stroke-dasharray="2 11" stroke-linecap="round"/></svg>';
  for (i = a; i <= b; i++) {
    var p2 = pts[i - 1], cls = i < S.level ? 'done' : i === S.level ? 'cur' : 'locked', def = LEVELS[(i - 1) % levelCount()];
    if (i % 10 === 1) {
      var ch = Math.floor((i - 1) / 10), e = ELEMENTS[ch % ELEMENTS.length];
      h += '<div class="chapter" style="top:' + (p2.y + (i === 1 ? 62 : (STEP + GAP) / 2)) + 'px"><i></i><span>' + art(e[1]) + '<b>' + (ch + 1) + '. Kısım</b><small>' + e[2] + '</small></span><i></i></div>';
    }
    h += '<button class="node ' + cls + (i % 10 === 0 ? ' show' : '') + '" data-n="' + i + '" style="left:' + p2.x + 'px;top:' + p2.y + 'px">' + i + (def.hard ? '<span class="hard">' + (def.hard > 1 ? 'Çok Zor' : 'Zor') + '</span>' : '') + '</button>';
    if (i % 5 === 0) h += '<img class="mchest" src="' + Art.url(i < S.level ? 'i_chestopen' : 'i_chest') + '" style="left:' + (p2.x + (p2.x > W / 2 ? -62 : 62)) + 'px;top:' + p2.y + 'px" alt="">';
  }
  $('mapPath').innerHTML = h;
}
function mapClick(ev) {
  var n = ev.target.closest ? ev.target.closest('.node') : null; if (!n) return;
  Sfx.play('tick');
  var k = +n.getAttribute('data-n'); if (k === S.level && !allDone()) openPre(); else toast(k < S.level ? 'Bu bölümü tamamladınız' : 'Önceki bölümleri tamamlayın');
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
  var usta = allDone(), n = usta ? ustaLevel() : S.level, def = levelDef(n, usta);
  var probe = Core.create(def, 1, {});
  picked = {};
  var h = '<h2>' + (usta ? 'Usta Turu ' + (S.usta + 1) : 'Bölüm ' + n) + '</h2>' + hardTag(def) +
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
    go: function () { startLevel(n, undefined, usta); } } });
}
function buy(k, item, back) {
  modal('<h2>' + item.name + '</h2><img class="portrait" style="height:96px" src="' + Art.url(item.art || 'bo_' + k) + '" alt=""><p>3 adet ' + item.price * 2 + ' altın. Kasanızda ' + S.coins + ' altın var.</p><div class="row" style="margin-top:14px"><button class="btn alt" data-a="no">Vazgeç</button><button class="btn primary" data-a="yes"' + (S.coins < item.price * 2 ? ' disabled' : '') + '>Al</button></div>',
    { back: back, a: { no: back, yes: function () { if (S.coins < item.price * 2) return; S.coins -= item.price * 2; S.inv[k] += 3; save(); Sfx.play('coin'); back(); renderBoosters(); } } });
}

/* ---------------- Oyun ---------------- */
var G = null, tipQueue = [], seedOverride = null;
function startLevel(n, seed, usta) {
  closeModal(); closeSheet(); closeGallery();
  Sfx.theme(Math.floor((n - 1) / 10));
  usta = !!usta;
  var def = levelDef(n, usta);
  var pre = Object.keys(picked).filter(function (k) { return picked[k] && S.inv[k] > 0; });
  pre.forEach(function (k) { S.inv[k]--; });
  picked = {};
  if (seed === undefined) seed = seedOverride !== null ? seedOverride : (Date.now() ^ (Math.random() * 1e9)) >>> 0;
  var game = Core.create(def, seed, { pre: pre, streak: Math.min(3, S.streak) });
  save();
  G = { n: n, usta: usta, def: def, game: game, extra: 0, over: false, started: false, shown: game.goals.map(function (g) { return g.left; }), startMoves: game.moves };
  G.zorlu = def.hard > 1 || (def.map || []).join('').search(/[XY]/) >= 0;
  show('game');
  $('lvlName').textContent = (usta ? 'Usta Turu ' + (S.usta + 1) : 'Bölüm ' + n) + (def.hard ? (def.hard > 1 ? ' · Çok Zor' : ' · Zor') : '');
  $('goals').innerHTML = game.goals.map(function (g, i) { return '<div class="goal" id="goal' + i + '">' + art(goalArt(g)) + '<b>' + g.left + '</b></div>'; }).join('');
  setMoves(game.moves); setFace('idle'); renderBoosters();
  $('tip').classList.remove('on'); $('praise').className = '';
  Board.load(game); placeRelic();
  queueTips(n, game);
}
/* Yeni parça kartı: her parça ilk görüldüğünde bir kez */
function newElements(game) {
  var f = {};
  game.goals.forEach(function (g) { f[g.type] = 1; });
  (game.big || []).forEach(function (b) { f[b.type] = 1; });
  game.cells.forEach(function (row) { row.forEach(function (c) {
    if (!c) return;
    if (c.block) f[c.block.type] = 1; if (c.web) f.web = 1; if (c.glass) f.glass = 1; if (c.turn !== undefined && c.turn !== null) f.turn = 1; if (c.belt) f.belt = 1; if (c.veil) f.veil = 1; if (c.cat) f.cat = 1; if (c.portal) f.portal = 1; if (c.block && c.block.type === 'valve') f.flood = 1;
    if (c.piece && c.piece.kind === 'key') f.key = 1; if (c.piece && c.piece.timer !== undefined && c.piece.timer !== null) f.clock = 1;
  }); });
  if (game.level && game.level.flood) f.flood = 1;
  if (game.mosaics && game.mosaics.length) f.mosaic = 1;
  return ELEMENTS.filter(function (e) { return f[e[0]] && !S.seen['n' + e[0]]; });
}
function introCards(list, done) {
  var e = list.shift();
  if (!e) { done(); return; }
  S.seen['n' + e[0]] = 1; save(); Sfx.play('newcard');
  var next = function () { introCards(list, done); };
  var lines = DIALOGS.elements[e[0]] || ['S|' + e[3]];
  Dialog.play(lines, next, { art: e[1], title: e[2], note: e[3] });
}
function queueTips(n, game) {
  tipQueue = [];
  if (n <= 5 && !S.seen['t' + n]) tipQueue.push({ key: 't' + n, tip: TUT[n], guide: true });
  var found = {};
  game.cells.forEach(function (row) { row.forEach(function (c) { if (!c) return; if (c.block) found[c.block.type] = 1; if (c.ivy) found.ivy = 1; if (c.dust) found.dust = 1; }); });
  Object.keys(found).forEach(function (k) { if (!S.seen['b' + k] && BLOCKS[k]) tipQueue.push({ key: 'b' + k, tip: BLOCKS[k] }); });
  var g0 = G, cards = newElements(game);
  setTimeout(function () { if (G !== g0 || g0.over) return; var boss = (game.big || []).some(function (b) { return b.type === 'chandelier' || b.type === 'tower'; }), go = function () { setTimeout(nextTip, 200); };
    if (Board.relic() && !S.seen.niz) {
      S.seen.niz = 1; save(); Sfx.play('newcard');
      var go0 = go; go = function () { Dialog.play(['M:surprised|Komutanım, şu taşın altında bir şey parlıyor!', 'S:explain|Parlayan karenin üstünde iki eşleştirme yapın, iz gün yüzüne çıksın.', 'M:think|Tek iz yetmez galiba.', 'S:mystery|Altısı bir sırra götürür. Uzun yol, acele yok.'], go0, { src: 'img/s_fener.webp', title: 'Sırrın İzi', note: 'Bir sırra ulaşmak ' + SIR_ARA + ' bölüm sürer. Yolda altı iz bulun.' }); };
      if (!cards.length && !boss) { go(); return; }
    }
    if (cards.length) introCards(cards, go); else if (boss) Dialog.play(pick('bossPre'), go); else nextTip(); }, 700);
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
  var img = $('face'), same = G && G.face === f && img.getAttribute('data-f') === f;
  if (G) G.face = f;
  if (same) return;
  img.setAttribute('data-f', f);
  var name = 'salih_on_' + face(f);
  /* üç ruh hali de aynı kadrajdan: bel üstü görselin yüz kesiti */
  Art.load(name, function () { if (img.getAttribute('data-f') === f) img.src = Art.url(name); }); img.style.cssText = 'width:213%;height:auto;max-width:none;margin-left:-57%;margin-top:0';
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
  goal: function (i, left, client, src) {
    var g = G, box = $('goal' + i); if (!g || !box) return;
    var apply = function () {
      if (G !== g) return;
      /* ağ yayılınca sayaç artabilir: motorun güncel değeri gösterilir */
      g.shown[i] = g.game.goals[i].type === 'web' ? g.game.goals[i].left : Math.min(g.shown[i], left);
      var b = box.querySelector('b'); b.innerHTML = g.shown[i] ? g.shown[i] : '&#10003;';
      box.classList.toggle('done', !g.shown[i]);
      box.classList.remove('bump'); void box.offsetWidth; box.classList.add('bump');
      Sfx.play('goal');
    };
    var r = box.querySelector('img').getBoundingClientRect();
    if (client && left <= g.shown[i] && flying < 14) { flying++; flyImg(src || box.querySelector('img').src, client, [r.left + r.width / 2, r.top + r.height / 2], 34, 480, function () { flying--; apply(); }); }
    else apply();
  },
  moves: setMoves,
  relic: function (client) {
    var g = G; if (!g || S.iz >= izDue()) return;
    var x = izAt(S.iz), r = $('face').parentNode.getBoundingClientRect(), no;
    S.iz++; S.coins += 25; no = (S.iz - 1) % 6 + 1; save();
    flyImg('img/s_' + x[0] + '.webp', client, [r.left + 38, r.top + 38], 84, 1100, function () { if (G === g && !g.over) setFace('happy'); });
    word('İz ' + no + ' / 6', true); toast(x[1] + ': ' + x[2], 4200);
  },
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
  var stats = Board.stats(), movesLeft = g.game.moves;
  var steps = g.game.finale();
  var coins = 40 + g.game.coins, stars = g.def.hard ? 2 : 1;
  var num = g.usta ? S.usta + 1 : g.n, ck = g.usta ? 'u' + num : num;
  var firstChest = num % 5 === 0 && !S.chests[ck];
  S.coins += coins; S.stars += stars; S.streak = Math.min(3, S.streak + 1);
  if (g.usta) S.usta++; else if (g.n === S.level) S.level++;
  if (firstChest) S.chests[ck] = 1;
  var ts = talkState(); if (num % 2 === 0) ts.n = Math.max(0, ts.n - 1);
  var reward = firstChest ? chestReward(num) : null;
  if (reward) give(reward);
  save();
  var info = { level: g.n, hard: g.def.hard || 0, movesLeft: movesLeft, coins: coins, stats: stats };
  social('onWin', info);
  var mats = army('onWin', info); g.mats = mats; S.lossRun = 0;
  g.boss = (g.def.map || []).join('').search(/[XY]/) >= 0; save();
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
      modal('<h2>Kışla Sandığı</h2><img class="portrait" style="height:120px" src="' + Art.url('i_chestopen') + '" alt="">' + prizes(reward) + '<div class="col"><button class="btn primary" data-a="ok" id="chestOk">Al</button></div>', { back: goHome, a: { ok: goHome } });
      Sfx.play('star');
    } else goHome();
  };
  if (g.boss) { var d0 = done; done = function () { closeModal(); Dialog.play(pick('bossPost'), d0); }; }
  modal('<h2>' + (g.usta ? 'Usta Turu' : 'Bölüm ' + g.n) + ' Tamam</h2><div class="bigstar">' + st + '</div>' + bust('happy') + (!g.usta && g.n === levelCount() ? '<p><b>Bütün bölümleri bitirdiniz. Yeni bölümler yolda.</b></p>' : '') + '<div class="rule"></div><div class="reward">' + art('i_coin') + '<span id="cnt">0</span></div>' + matRow(g.mats) + '<div class="col"><button class="btn primary" data-a="ok" id="winOk">Devam</button></div>', { back: done, a: { ok: done } });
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
  loseLife(); Sfx.play('lose'); social('onLose', { level: g.n }); army('onLose', { level: g.n });
  S.lossRun = (S.lossRun || 0) + 1; save(); var cheer = S.lossRun % 2 === 0;
  var again = function () { goHome(true); openPre(); };
  var card = function () { modal('<h2>Bu sefer olmadı</h2>' + bust('lost') + '<p>Bir can gitti. Kalan can: ' + S.lives + '</p><div class="col"><button class="btn primary" data-a="again" id="againBtn">Tekrar Dene</button><button class="btn alt" data-a="home" id="homeBtn">Ana Ekran</button></div>', { back: goHome, a: { again: again, home: goHome } }); };
  if (cheer) { closeModal(); Dialog.play(pick('lose'), card); } else card();
}
function askQuit() {
  var g = G; if (!g || g.over) return;
  Board.setBooster(null); renderBoosters();
  if (!g.started) { goHome(); return; }
  modal('<h2>Bölümden çıkılsın mı?</h2><p>Bir can kaybedersiniz ve galibiyet seriniz sıfırlanır.</p><div class="rule"></div><div class="row"><button class="btn primary" data-a="no">Devam et</button><button class="btn warn" data-a="yes">Çık</button></div>',
    { back: closeModal, a: { no: closeModal, yes: function () { loseLife(); goHome(); } } });
}

/* ---------------- Sosyal ve etkinlikler (events.js, club.js) ---------------- */
function social(fn, arg) { try { if (root.Social && typeof root.Social[fn] === 'function') return root.Social[fn](arg); } catch (e) { if (root.console) console.warn('Social.' + fn, e); } }
function army(fn, arg) { try { if (root.Army && typeof root.Army[fn] === 'function') return root.Army[fn](arg); } catch (e) { if (root.console) console.warn('Army.' + fn, e); } }
var MAT_NAMES = { demir: 'Demir', ahsap: 'Ahşap', pirinc: 'Pirinç', deri: 'Deri' };
function matRow(m) {
  if (!m) return '';
  var h = Object.keys(MAT_NAMES).filter(function (k) { return m[k]; }).map(function (k) { return '<span><img src="img/m_' + k + '.webp" alt="" onerror="this.style.display=\'none\'">' + MAT_NAMES[k] + ' +' + m[k] + '</span>'; }).join('');
  return h ? '<div class="mats">' + h + '</div>' : '';
}
/* O an hangi müzik çalmalı: konuşma > bölük, ordu ve diğer sayfalar > gezinti > oyun > ana ekran (ezgiler sfx.js'te) */
function musicScene() {
  if (dlg) return dlg.ciddi ? 'tarih' : 'sohbet' + (dlg.lines[0].text.length % 2 ? '' : '2');
  var v = root.Social && Social._kit && Social._kit.view();
  if (v) return v.club ? 'boluk' : v.army ? 'ordu' : 'gezi';
  if (gal || $('sheet').classList.contains('on')) return 'gezi';
  if (screen !== 'home' && G) return G.zorlu ? 'buyuk' : 'oyun' + Math.floor((G.n - 1) / 10) % 4;
  return '';
}
Sfx.scene(musicScene);
function refresh() { if (screen === 'home' && !cine) renderHome(); }
function initSocial() {
  var api = {
    get save() { return S; }, persist: save,
    coins: function (n) { S.coins = Math.max(0, S.coins + n); save(); refresh(); },
    life: function (n) { tickLives(); S.lives = Math.max(0, Math.min(5, S.lives + n)); if (S.lives >= 5) S.lifeAt = 0; save(); refresh(); },
    booster: function (name, n) { if (S.inv[name] !== undefined) { S.inv[name] += n === undefined ? 1 : n; save(); } },
    toast: toast,
    /* panel kapanınca rozetler ve altın yenilenir */
    goHome: function () { if (screen === 'home') refresh(); else goHome(); }
  };
  social('init', api); army('init', api);
  /* günde bir isimsiz giriş kaydı (yönetici paneli) */
  setTimeout(function () { social('visit'); }, 6000);
  document.addEventListener('visibilitychange', function () { if (!document.hidden) setTimeout(function () { social('visit'); }, 3000); });
}
function renderSocial() {
  var list = (social('homeButtons') || []).slice(0, 4), box = $('sideL'), ar = army('homeButton');
  if (ar) { ar.main = true; ar.label = 'Silahhane'; list.unshift(ar); }
  list.push({ key: 'sir', label: 'Sırlar', src: 'img/s_ferman.webp', img: 'i_book', badge: foundCount() > (S.sirSeen || 0) ? '!' : '', open: openSecrets });
  box.innerHTML = list.map(function (b) { return '<button id="soc_' + b.key + '" class="' + (b.main ? 'main' : '') + (b.locked ? ' locked' : '') + '"><span class="round"><img alt="">' + (b.badge ? '<span class="badge">' + b.badge + '</span>' : '') + '</span><span class="lbl">' + b.label + '</span></button>'; }).join('');
  Array.prototype.forEach.call(box.children, function (el2, i) {
    var b = list[i], img = el2.querySelector('img');
    var fallback = function () { Art.load(b.img, function () { img.onerror = null; img.src = Art.url(b.img); }); };
    if (b.src) { img.onerror = fallback; img.src = b.src; } else fallback();
    on(el2, function () {
      if (b.locked) { toast('Silahhane 5. bölümden sonra açılır'); return; }
      try { b.open(); } catch (e) { toast('Bu bölüm şu an açılamıyor'); }
    });
  });
}

/* ---------------- Sır izleri ----------------
   Bir sırra ulaşmak SIR_ARA bölüm sürer (Usta Turu da sayılır). Yol boyunca tahtada altı iz belirir (IZ_YOL: sırrın kaç bölümü kazanılınca);
   bulunmayan iz sonraki bölümde yine çıkar. Altı iz tamam ve 50 bölüm kazanılmışsa sır ana ekranda açılır.
   İzler zorunlu hedef değildir, bölümün taş dizilimini etkilemez. */
var SIR_ARA = 50, IZ_YOL = [6, 14, 22, 30, 38, 46];
var RELICS = []; STORY.relics.forEach(function (s, k) { s.items.forEach(function (x) { RELICS.push({ set: k, art: x[0], name: x[1], note: x[2] }); }); });
function wonAll() { return S.level - 1 + S.usta; }
function izDue() {
  var w = wonAll(), k = Math.floor(w / SIR_ARA);
  return Math.min(STORY.truths.length * 6, k * 6 + IZ_YOL.filter(function (x) { return w % SIR_ARA >= x; }).length);
}
function izAt(i) { return STORY.truths[Math.floor(i / 6)].izler[i % 6]; }
/* Eski sürümden gelen kayıt: geçilmiş bölümlerin izleri bulunmuş sayılır */
function oldIz() { if (typeof S.iz !== 'number') { S.iz = Math.max(S.sir * 6, izDue()); save(); } }
function placeRelic() { Board.setRelic(S.iz < izDue() ? izAt(S.iz)[0] : null); }
/* ---------------- Sır Defteri ---------------- */
var LALE = { 13: 1, 25: 1, 30: 2, 34: 1, 38: 1 };
function findList() { return Object.keys(STORY.finds).map(Number).sort(function (a, b) { return a - b; }); }
function foundCount() { return findList().filter(function (i) { return i < S.tasks; }).length + S.sir + S.iz; }
function sirDue() { return Math.min(STORY.truths.length, Math.floor(wonAll() / SIR_ARA), Math.floor(S.iz / 6)); }
function sirScene() {
  if (screen !== 'home' || cine || dlg || S.sir >= sirDue()) return false;
  S.sir++; save(); playTruth(S.sir - 1); return true;
}
function playTruth(k, done) {
  var g = STORY.truths[k]; Sfx.play('star');
  Dialog.play(g.lines, done, { clear: true, src: 'img/s_' + g.art + '.webp', title: g.title, note: g.note + '<small class="src">' + g.src + '</small>', ribbon: 'Sır ' + (k + 1), hold: g.art, ciddi: true });
}
function openSecrets() {
  var L = findList(), n = L.filter(function (i) { return i < S.tasks; }).length, lale = 0;
  L.forEach(function (i) { if (i < S.tasks) lale += LALE[i] || 0; });
  S.sirSeen = foundCount(); save();
  var N = STORY.truths.length, cur = Math.min(S.sir, N - 1), bul = Math.max(0, Math.min(6, S.iz - cur * 6)), yol = Math.min(SIR_ARA, wonAll() - cur * SIR_ARA);
  var kart = function (attr, a, name) { return '<button ' + attr + '><img src="img/s_' + a + '.webp" alt="">' + name + '</button>'; };
  $('sheetBody').innerHTML = '<button class="x" id="sheetX">&times;</button><h2>Sır Defteri</h2><h2 class="gt">Ebu Eyyub el-Ensari’nin İzinde</h2>' +
    (S.sir < N ? '<p class="progt">' + (cur + 1) + '. sırra giden yol: ' + yol + ' / ' + SIR_ARA + ' bölüm · ' + bul + ' / 6 iz</p><div class="prog"><i style="width:' + yol / SIR_ARA * 100 + '%"></i></div><div class="sir">' +
      STORY.truths[cur].izler.map(function (x, k) { return k < bul ? kart('data-z="' + (cur * 6 + k) + '"', x[0], x[1]) : '<button class="no" disabled><b>?</b>İz ' + (k + 1) + '</button>'; }).join('') + '</div>' : '') +
    '<p class="say4">Açılan sırlar</p><p class="progt">' + S.sir + ' / ' + N + ' · Sırlar gerçek ve kaynaklı, izler oyunun süsüdür.</p><div class="sir">' +
    STORY.truths.map(function (g, k) { return k < S.sir ? kart('data-g="' + k + '"', g.art, g.title) : '<button class="no" disabled><b>?</b>Bölüm ' + (k + 1) * SIR_ARA + '</button>'; }).join('') + '</div>' +
    '<h2 class="gt">Yedi Lale</h2><p class="progt">' + n + ' / ' + L.length + ' buluntu · ' + lale + ' / 7 lale</p><div class="lale7">' + [0, 1, 2, 3, 4, 5, 6].map(function (k) { return '<img src="img/s_lale.webp" alt=""' + (k < lale ? '' : ' class="no"') + '>'; }).join('') + '</div><div class="sir">' +
    L.map(function (i) { var f = STORY.finds[i]; return i < S.tasks ? kart('data-f="' + i + '"', f.art, f.title) : '<button class="no" disabled><b>?</b>' + ROOMS[TASKS[i].room].name + '</button>'; }).join('') + '</div>' +
    (S.relics ? '<h2 class="gt">Eski Eşyalar</h2><div class="sir">' + RELICS.slice(0, S.relics).map(function (x, i) { return kart('data-r="' + i + '"', x.art, x.name); }).join('') + '</div>' : '');
  $('sheet').classList.add('on');
  on($('sheetX'), closeSheet);
  var bak = function (a, name, note, alt) { modal('<h2>' + name + '</h2><img class="sirbig" src="img/s_' + a + '.webp" alt=""><p>' + note + '</p><p class="progt">' + alt + '</p><div class="col"><button class="btn primary" data-a="ok">Kapat</button></div>', { back: closeModal, a: { ok: closeModal } }); };
  Array.prototype.forEach.call($('sheetBody').querySelectorAll('[data-r]'), function (b) { on(b, function () { var x = RELICS[+b.getAttribute('data-r')]; bak(x.art, x.name, x.note, STORY.relics[x.set].name); }); });
  Array.prototype.forEach.call($('sheetBody').querySelectorAll('[data-z]'), function (b) { on(b, function () { var k = +b.getAttribute('data-z'), x = izAt(k); bak(x[0], x[1], x[2], (Math.floor(k / 6) + 1) + '. sırrın ' + (k % 6 + 1) + '. izi'); }); });
  Array.prototype.forEach.call($('sheetBody').querySelectorAll('[data-g]'), function (b) { on(b, function () { closeSheet(); playTruth(+b.getAttribute('data-g')); }); });
  Array.prototype.forEach.call($('sheetBody').querySelectorAll('[data-f]'), function (b) {
    on(b, function () {
      var i = +b.getAttribute('data-f'), f = STORY.finds[i];
      modal('<h2>' + f.title + '</h2><img class="sirbig" src="img/s_' + f.art + '.webp" alt=""><p>' + f.note + '</p><p class="progt">' + ROOMS[TASKS[i].room].name + '</p><div class="col"><button class="btn primary" data-a="ok">Kapat</button><button class="btn alt" data-a="again">Yeniden dinle</button></div>',
        { back: closeModal, a: { ok: closeModal, again: function () { closeModal(); closeSheet(); Dialog.play(f.lines, null, { clear: true, hold: f.art }); } } });
    });
  });
  renderSocial();
}

/* ---------------- İki kişilik sahneler ---------------- */
var dlg = null, skipping = false;
var WHO = { salih: 'Yüzbaşı Salih', muaz: 'Teğmen Muaz' };
function parseLine(l) {
  if (typeof l !== 'string') return l;
  var i = l.indexOf('|'), tag = l.slice(0, i);
  return { who: tag.charAt(0) === 'M' ? 'muaz' : 'salih', mood: tag.charAt(1) === ':' ? tag.slice(2) : tag.charAt(1) === '+' ? 'happy' : tag.charAt(1) === '-' ? 'worry' : 'idle', text: l.slice(i + 1) };
}
/* Duyulan söz BİR DAHA GELMEZ (kullanıcı kuralı): her listenin duyulan sıra numaraları S.duy'da tutulur.
   Önce yeni sahneler (sohbet.js), sonra eskiler, en son onlara gönderme yapanlar gelir. Hepsi bitince boş döner, kimse konuşmaz. */
function unheard(lists) {
  if (!S.duy || typeof S.duy !== 'object') S.duy = {};
  for (var k = 0; k < lists.length; k++) {
    var u = S.duy[lists[k][0]] = S.duy[lists[k][0]] || [], a = lists[k][1] || [], free = [];
    for (var i = 0; i < a.length; i++) if (u.indexOf(i) < 0) free.push(i);
    if (free.length) { i = free[Math.floor(Math.random() * free.length)]; u.push(i); save(); return a[i]; }
  }
  return null;
}
function pick(group) {
  var again = group === 'chat' ? 'again' : group + 'Again';
  return unheard([['y_' + group, DIALOGS.yeni[group]], [group, DIALOGS[group]], [again, DIALOGS[again]]]);
}
/* Eski sürümün kaydı: orada duyulanlar yeniden gelmez */
function oldDecks() {
  var d = S.deck, all = function (a) { return a.map(function (x, i) { return i; }); };
  if (S.duy) return;
  S.duy = {};
  if (d && typeof d === 'object') {
    ['chat', 'lose', 'bossPre', 'bossPost'].forEach(function (g) {
      var x = d[g], b = g === 'chat' ? 'again' : g + 'Again'; if (!x || !Array.isArray(x.u)) return;
      S.duy[g] = x.r > 0 ? all(DIALOGS[g]) : x.u.slice();
      if (x.r > 0) S.duy[b] = x.r > 1 ? all(DIALOGS[b]) : x.u.slice();
    });
    ['wait', 'waitEnd'].forEach(function (g) {
      var x = d[g]; if (x && Array.isArray(x.u)) S.duy[g] = x.r > 0 ? all(STORY[g]) : x.u.filter(function (i) { return i > 0; }).map(function (i) { return i - 1; });
    });
  } else if (Array.isArray(S.chat) && S.chat.length) S.duy.chat = S.chat.slice();
  delete S.deck; S.chat = []; save();
}
/* Pozlar: yan duruş img/<kim>_<ruh>.webp; Salih tek başına konuşunca karşıdan (salih_on_<ruh>).
   Buluntuyu Muaz önce avucunda sunar (tut), sonra eşya Salih'in masasına geçer. Salih'in eli boştur. */
var ON = 'idle smile happy grin laugh proud wink worry think doubt scared sad relief aside dream explain'.split(' ');
function onName(m) { return 'salih_on_' + (ON.indexOf(m) >= 0 ? m : 'idle'); }
var SUNUS = { surprised: 'tut2', shocked: 'tut2', scared: 'tut2', ooh: 'tut2', think: 'tut3', doubt: 'tut3', worry: 'tut3', sad: 'tut3', cringe: 'tut3', angry: 'tut3' };
/* Dinleyen bu pozlarda donup kalmaz */
var AFTER = { serve: 'smile', mystery: 'worry', shocked: 'worry', scared: 'worry', laugh: 'grin', angry: 'stern', surprised: 'idle', explain: 'idle', talk: 'idle' };
function poseFor(l) {
  if (dlg.tek) return onName(l.mood);
  var m = l.mood || 'idle';
  if (l.who === 'muaz' && dlg.sun && dlg.i === 0) return 'muaz_' + (SUNUS[m] || 'tut');
  return l.who + '_' + ((DIALOGS.alias[l.who] || {})[m] || m);
}
/* yassı eşyaların altındaki boşluk (%): avuca ve masaya tam otursun */
var ALT = {"anahtar": 30, "cark": 8, "cay": 9, "foto": 10, "foto2": 10, "kutu": 19, "lale": 16, "mektup": 15, "simit": 32};
/* Duyguya uygun emoji; aynı replikte hep aynısı çıkar. Gerçek tarih sahnelerinde (ciddi) kullanılmaz. */
var EMO = { happy: '😊 😄 🎉', smile: '🙂 😊', grin: '😁 😄', laugh: '😂 🤣 😆', wink: '😉', surprised: '😮 😲', shocked: '😱 🤯', scared: '😨 🫣 😰', sad: '😢 🥺 😔', worry: '😟 😥', shy: '😅 🙈 😳', angry: '😠 😤', stern: '😐 😑', think: '🤔 🧐', doubt: '🤨 🧐', proud: '😎 💪 🏅', sleepy: '😴 🥱', relief: '😌 😮‍💨', ooh: '😯 👀', eyeroll: '🙄', smirk: '😏', dream: '💭 ✨', cringe: '😬 😖', mystery: '🤫 🕯️ 🔎', serve: '☕ 🫖', aside: '👀', explain: '☝️ 💡' };
function emoji(l) {
  var a = EMO[l.mood]; if (!a) return '';
  a = a.split(' '); return a[l.text.length % a.length];
}
function placeItem(l) {
  var give = dlg.sun && l.who === 'muaz' && dlg.i === 0, tea = dlg.lines.slice(0, dlg.i).some(function (x) { return x.mood === 'serve'; });
  var desk = dlg.tek ? '' : dlg.item ? (give ? '' : dlg.item) : tea ? 'cay' : '';
  [['itemEl', give ? dlg.item : ''], ['itemMasa', desk]].forEach(function (x) { var im = $(x[0]); if (x[1]) { im.src = 'img/s_' + x[1] + '.webp'; im.style.transform = 'translateY(' + (ALT[x[1]] || 2) + '%)'; } else im.removeAttribute('src'); });
}
/* play(kimlik | satırlar, bitince, {art, title, note, clear}) */
var Dialog = {
  queue: [],
  get active() { return !!dlg; },
  play: function (what, done, opts) {
    var lines = typeof what === 'string' ? DIALOGS[what] : what;
    if (!lines || !lines.length || skipping) { if (done) done(); return; }
    if (dlg) { Dialog.queue.push([what, done, opts]); return; }
    opts = opts || {};
    dlg = { lines: lines.map(parseLine), i: 0, done: done, at: 0, face: { salih: 'idle', muaz: 'idle' } };
    dlg.ciddi = !!opts.ciddi;
    dlg.item = opts.hold && STORY.arts.indexOf(opts.hold) >= 0 ? opts.hold : '';
    dlg.sun = !!(dlg.item && opts.src); /* yeni buluntu: avuçta sunulur */
    dlg.tek = !dlg.item && dlg.lines.every(function (l) { return l.who === 'salih'; });
    dlg.lines.forEach(function (l, k) { dlg.i = k; Art.load(poseFor(l)); }); dlg.i = 0;
    $('app').classList.add('talking'); $('playBtn').disabled = true;
    var box = $('dlg');
    box.className = 'on' + (opts.clear ? ' clear' : '') + (opts.art || opts.src ? ' kart' : '') + (dlg.tek ? ' tek' : '') + (dlg.ciddi ? ' ciddi' : '');
    $('dlgArt').innerHTML = opts.art || opts.src ? '<div class="ribbon">' + (opts.ribbon || 'Yeni') + '</div><div class="newart">' + (opts.src ? '<img src="' + opts.src + '" alt="">' : art(opts.art)) + '</div><h2>' + opts.title + '</h2><p>' + (opts.note || '') + '</p>' : '';
    Art.load('muaz_idle'); Art.load('salih_idle');
    Dialog.show();
  },
  show: function () {
    var l = dlg.lines[dlg.i];
    ['salih', 'muaz'].forEach(function (w) {
      var img = $('dlg_' + w), talking = l.who === w, me = dlg, name;
      if (talking) dlg.face[w] = l.mood || 'idle'; else if (AFTER[dlg.face[w]]) dlg.face[w] = AFTER[dlg.face[w]]; /* dinleyen son yüzünü korur */
      name = talking ? poseFor(l) : w + '_' + ((DIALOGS.alias[w] || {})[dlg.face[w]] || dlg.face[w]);
      img.parentNode.classList.toggle('talk', talking);
      if (talking) { var ek = img.parentNode; ek.setAttribute('data-m', ''); void ek.offsetWidth; ek.setAttribute('data-m', l.mood || 'idle'); }
      Art.load(name, function () { if (dlg === me && dlg.lines[dlg.i] === l) img.src = Art.url(name); });
    });
    placeItem(l);
    var p = $('dlgText'), e = dlg.ciddi ? '' : emoji(l); p.textContent = l.text; if (e) { var em = el('<span class="emo"></span>'); em.textContent = e; p.appendChild(em); } $('dlgName').textContent = l.name || (root.Army && Army.crewName && Army.crewName(l.who)) || WHO[l.who];
    $('dlgPanel').className = 'panel by-' + l.who; /* 'salih' sınıfı ana ekran figürünündür, konuşurken gizlenir */ void p.offsetWidth; p.className = 'go';
    $('dlgMore').textContent = dlg.i < dlg.lines.length - 1 ? 'Dokunun  ›' : 'Tamam';
  },
  next: function () {
    if (!dlg || Date.now() - dlg.at < 140) return;
    dlg.at = Date.now();
    if (++dlg.i < dlg.lines.length) { Sfx.play('tick'); Dialog.show(); } else Dialog.close();
  },
  close: function () {
    if (!dlg) return;
    var done = dlg.done; dlg = null; $('dlg').className = ''; $('app').classList.remove('talking'); $('playBtn').disabled = false;
    if (done) done();
    if (!dlg && Dialog.queue.length) { var q = Dialog.queue.shift(); Dialog.play(q[0], q[1], q[2]); }
  },
  /* Geç: art arda bağlı bütün konuşmaları ve bilgi kartlarını kapatır */
  skip: function () { skipping = true; try { while (dlg) Dialog.close(); } finally { skipping = false; Dialog.queue = []; } },
  reset: function () { dlg = null; Dialog.queue = []; $('dlg').className = ''; $('app').classList.remove('talking'); $('playBtn').disabled = false; }
};
/* Ana ekran sohbeti: her onarımdan sonra bir gizem sohbeti + bir latife; her iki bölümde bir latife daha.
   Hak bitince Salih'in daha önce duyulmamış tek cümlesi, o da bitince yalnızca bildirim. Aynı söz iki kez gelmez. */
var TALKS = 2;
function talkState() { if (!S.talk || S.talk.t !== S.tasks) S.talk = { t: S.tasks, n: 0, told: 0 }; return S.talk; }
function quiet() {
  var on2 = S.tasks < TASKS.length, w = on2 ? 'wait' : 'waitEnd', t;
  if (S.homeTold !== S.tasks) { S.homeTold = S.tasks; save(); t = homeLine(); }
  else t = unheard([['y_' + w, STORY[w + 'Yeni']], [w, STORY[w]]]);
  if (t) { say(t.replace('{is}', on2 ? TASKS[S.tasks].name : '')); Sfx.play('tick'); }
  else toast(on2 ? 'Yeni muhabbet sıradaki onarımdan sonra' : 'Bölüm kazandıkça yeni muhabbet açılır');
}
function chatter(auto) {
  if (screen !== 'home' || cine || dlg || $('modal').classList.contains('on') || $('sheet').classList.contains('on') || document.querySelector('.so') || gal) return;
  var st = talkState(), story = STORY.talks[S.tasks], joke;
  if (st.n < TALKS && story && !st.told) {
    st.n++; st.told = 1; save();
    var last = STORY.finds[S.tasks - 1];
    Dialog.play(story, null, { clear: true, hold: last ? last.art : undefined });
    return;
  }
  joke = st.n < TALKS ? pick('chat') : null;
  if (joke) { st.n++; save(); Dialog.play(joke, null, { clear: true }); }
  else if (auto !== true) quiet();
}

/* ---------------- Geri tuşu ---------------- */
root.gameBack = function () {
  if (dlg) { Dialog.close(); return 'ok'; }
  if (cine) { if (cineEnd) cineEnd(); return 'ok'; }
  if ($('modal').classList.contains('on')) { if (modalBack) modalBack(); return 'ok'; }
  if (gal) { closeGallery(); return 'ok'; }
  if ($('sheet').classList.contains('on')) { closeSheet(); return 'ok'; }
  if (army('back') === true || social('back') === true) return 'ok';
  if (screen === 'game') { if (Board.booster()) { Board.setBooster(null); renderBoosters(); } else askQuit(); return 'ok'; }
  if (screen === 'map') { goHome(); return 'ok'; }
  if (Date.now() - lastBack < 2000) return 'exit';
  lastBack = Date.now(); toast('Çıkmak için tekrar basın'); return 'ok';
};

/* ---------------- Açılış ---------------- */
function boot() {
  load(); oldDecks(); oldIz(); Sfx.config(S.set);
  Art.preload(function () {
    Array.prototype.forEach.call(document.querySelectorAll('[data-art]'), function (i) { i.src = Art.url(i.getAttribute('data-art')); });
    Board.init($('board'), hooks);
    Art.load('bg_map', function () { $('mapBg').style.backgroundImage = 'url(' + Art.url('bg_map') + ')'; });
    $('mapScroll').addEventListener('scroll', renderMap);
    $('mapPath').addEventListener('click', mapClick);
    $('dlg').addEventListener('click', function (e) { if (e.target.id === 'dlgSkip') { Sfx.play('tick'); Dialog.skip(); } else Dialog.next(); });
    on($('homeSalih').parentNode, function () { chatter(); });
    on($('roomChip'), openGallery); on($('galX'), closeGallery); on($('galPrev'), function () { galStep(-1); }); on($('galNext'), function () { galStep(1); });
    var gx = null;
    $('gallery').addEventListener('pointerdown', function (e) { gx = e.clientX; });
    $('gallery').addEventListener('pointerup', function (e) { if (gx !== null && Math.abs(e.clientX - gx) > 50) galStep(e.clientX < gx ? 1 : -1); gx = null; });
    $('gameBg').style.backgroundImage = 'url(' + Art.url('bg_board') + ')';
    on($('playBtn'), openPre); on($('quitBtn'), askQuit); on($('gameSet'), openSettings); on($('mapBack'), goHome);
    show('home'); initSocial(); renderHome();
    setInterval(function () { if (screen === 'home' && !cine && S.lives < 5) renderTop(); }, 1000);
    UI.ready = true;
    homeTalk();
  });
}
var UI = {
  ready: false,
  get save() { return S; }, scene: musicScene,
  get game() { return G && G.game; },
  get over() { return !!(G && G.over); },
  get screen() { return screen; },
  startLevel: startLevel, goHome: goHome,
  setSeed: function (s) { seedOverride = s; }
};
root.UI = UI;
root.Dialog = Dialog;
boot();
})(window);
