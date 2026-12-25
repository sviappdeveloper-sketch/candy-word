/* İstanbul Boğazı - "Orduya Hazırlık" atölyesi. Global: Army. Yükleme sırası: events.js, club.js, army.js.
   Galibiyet malzeme verir; malzemeyle sevkiyat parçaları hazırlanır. Bekleme süresi ve ödeme yoktur.
   Kurgusal dönem eşyaları; her şey aşağıdaki tablolardan gelir (yeni parça/sevkiyat/rütbe = tabloya satır).
   Veri: save.army. Denge: tool/sim_army.js (yaklaşık 8 bölümde bir sevkiyat). */
(function (root) {
'use strict';
var Social = root.Social, K = Social && Social._kit;
var MATS = ['demir', 'ahsap', 'pirinc', 'deri'], MAT_NAME = { demir: 'Demir', ahsap: 'Ahşap', pirinc: 'Pirinç', deri: 'Deri' };
var UNLOCK = 5, MIN = 6, MAX = 12, CAP = 999;
/* [anahtar, ad, eylem, demir, ahşap, pirinç, deri] */
var ITEMS = {};
[['kilic', 'Kılıç', 'Döv', 14, 2, 5, 5], ['tufek', 'Tüfek', 'Yap', 11, 11, 4, 2], ['top', 'Top', 'Dök', 13, 9, 14, 0], ['gulle', 'Gülle Sandığı', 'Hazırla', 14, 10, 0, 2],
  ['migfer', 'Miğfer', 'Döv', 9, 0, 9, 6], ['uniforma', 'Üniforma', 'Dik', 0, 2, 6, 16], ['cizme', 'Çizme', 'Dik', 2, 4, 2, 16], ['eyer', 'Eyer', 'Dik', 3, 6, 5, 14],
  ['durbun', 'Dürbün', 'Yap', 3, 3, 14, 6], ['pusula', 'Pusula', 'Yap', 4, 6, 12, 2], ['davul', 'Davul', 'Yap', 1, 11, 6, 8], ['sancak', 'Sancak', 'Dik', 2, 9, 7, 8]
].forEach(function (r) { ITEMS[r[0]] = { name: r[1], verb: r[2], cost: { demir: r[3], ahsap: r[4], pirinc: r[5], deri: r[6] } }; });
var ORDERS = [
  ['İlk Nöbet', 'cizme uniforma kilic'], ['Talim Hazırlığı', 'tufek davul cizme'], ['Kapı Muhafızları', 'migfer kilic sancak'], ['Süvari Takımı', 'eyer cizme kilic'],
  ['Harita Heyeti', 'pusula durbun cizme'], ['Sahil Gözcüleri', 'durbun uniforma tufek'], ['Bando Alayı', 'davul uniforma sancak'], ['Tabya Donanımı', 'top gulle migfer'],
  ['Kış Teçhizatı', 'uniforma cizme eyer tufek'], ['Tören Günü', 'sancak davul kilic migfer'], ['Keşif Kolu', 'pusula durbun eyer'], ['Kale Kapısı', 'top gulle sancak'],
  ['Yeni Erler', 'uniforma cizme tufek'], ['Demir Yumruk', 'kilic migfer gulle top'], ['Uzun Yürüyüş', 'cizme pusula davul'], ['Liman Bekçileri', 'durbun tufek gulle'],
  ['Atlı Birlik', 'eyer kilic sancak migfer'], ['Kule Nöbeti', 'durbun davul uniforma'], ['Tersane Yardımı', 'top pusula cizme'], ['Büyük Talim', 'tufek gulle davul migfer'],
  ['Selamlama Alayı', 'sancak uniforma eyer'], ['Boğaz Muhafızı', 'top gulle durbun'], ['Seçkin Bölük', 'kilic tufek migfer cizme'], ['Büyük Geçit', 'sancak davul eyer uniforma'],
  ['Paşa Teftişi', 'top kilic pusula sancak']
];
/* sevkiyat maliyet katsayısı: ilki kolay, sonra sabit */
var SCALE = [.6, .9, 1.15], BASE_SCALE = 1.39;
/* Muaz'ın rütbesi: [ad, biten sevkiyat, Salih'in rütbesi (hep üstü), ödül altını, ödül Küresi] */
var RANKS = [['Er', 0, 'Yüzbaşı', 0, 0], ['Onbaşı', 2, 'Yüzbaşı', 100, 1], ['Çavuş', 5, 'Yüzbaşı', 150, 1], ['Teğmen', 8, 'Yüzbaşı', 200, 2],
  ['Yüzbaşı', 12, 'Binbaşı', 300, 2], ['Binbaşı', 16, 'Albay', 400, 3], ['Albay', 20, 'Paşa', 500, 3], ['Paşa', 25, 'Müşir', 1000, 5]];
var ROOM = 6, ROOM_FIRST = 21, ROOM_TASKS = 4;

var ctx = null;
function int(n) { n = Math.floor(+n); return n > 0 && isFinite(n) ? n : 0; }
function S() { var s = ctx && (typeof ctx.save === 'function' ? ctx.save() : ctx.save); return s && typeof s === 'object' ? s : {}; }
function D() {
  var s = S(), a = s.army;
  if (!a || typeof a !== 'object') a = s.army = {};
  if (!a.m || typeof a.m !== 'object') a.m = {};
  if (!a.made || typeof a.made !== 'object') a.made = {};
  MATS.forEach(function (k) { a.m[k] = Math.min(CAP, int(a.m[k])); });
  a.done = int(a.done);
  if (a.ranked === undefined) { a.ranked = 0; a.orbed = rankIndex(a.done); }
  a.ranked = Math.min(RANKS.length - 1, int(a.ranked)); a.orbed = int(a.orbed);
  return a;
}
function persist() { try { if (ctx && ctx.persist) ctx.persist(); } catch (e) {} }
function toast(t) { try { if (ctx && ctx.toast) ctx.toast(t); } catch (e) {} }

/* ---------------- Kazanç ----------------
   sandık türleri -> ahşap, metal engeller ve patlayıcı -> demir, altın saat ve güçler -> pirinç, diğerleri -> deri.
   Toplam 6..12 (zor bölümde iki katı); tamamlama eldeki en az malzemeye, kırpma en bol malzemeden yapılır. */
function gain(stats, hard, stock, n) {
  stats = stats && typeof stats === 'object' ? stats : {};
  var b = stats.blocks || {}, sp = stats.specials || {}, c = stats.colors || [];
  function sum(keys) { return keys.reduce(function (t, k) { return t + int(b[k]); }, 0); }
  var other = 0, i; for (i = 0; i < 6; i++) if (i !== 3) other += int(c[i]);
  var g = {
    ahsap: 1 + Math.min(3, Math.floor(sum(['crate', 'drawer', 'cabinet', 'carpet']) / 5)),
    demir: 1 + Math.min(3, sum(['safe', 'valve', 'chandelier', 'tower', 'piano', 'marble']) * 2 + int(sp.bomb)),
    pirinc: 1 + Math.min(3, Math.floor(int(c[3]) / 20) + Math.floor((int(sp.arrow) + int(sp.prop) + int(sp.orb)) / 3)),
    deri: 1 + Math.min(3, Math.floor(sum(['ivy', 'dust', 'vase', 'web', 'glass', 'veil', 'mosaic', 'oyster', 'candle']) / 8) + Math.floor(other / 80))
  };
  var have = function (k) { return int(stock && stock[k]) + g[k]; };
  function total() { return MATS.reduce(function (t, k) { return t + g[k]; }, 0); }
  function pick(better, ok) {
    var best = null;
    for (var j = 0; j < 4; j++) { var k = MATS[(j + int(n)) % 4]; if (ok(k) && (best === null || better(have(k), have(best)))) best = k; }
    return best;
  }
  while (total() < MIN) g[pick(function (x, y) { return x < y; }, function () { return true; })]++;
  while (total() > MAX) g[pick(function (x, y) { return x > y; }, function (k) { return g[k] > 1; })]--;
  /* bol malzemeden az olana bir birim aktar: hiçbir malzeme sevkiyatı kilitlemesin */
  for (i = 0; i < 2; i++) {
    var lo = pick(function (x, y) { return x < y; }, function () { return true; }), hi = pick(function (x, y) { return x > y; }, function (k) { return g[k] > 1; });
    if (hi && have(hi) - have(lo) > 8) { g[hi]--; g[lo]++; }
  }
  if (hard) MATS.forEach(function (k) { g[k] *= 2; });
  return g;
}

/* ---------------- Sevkiyat ---------------- */
function order(i) {
  var o = ORDERS[i % ORDERS.length], scale = i < SCALE.length ? SCALE[i] : BASE_SCALE, round = Math.floor(i / ORDERS.length);
  return { name: o[0] + (round ? ' ' + (round + 1) : ''), items: o[1].split(' ').map(function (key) {
    var it = ITEMS[key], cost = {};
    MATS.forEach(function (m) { if (it.cost[m]) cost[m] = Math.max(1, Math.round(it.cost[m] * scale * (o[1].split(' ').length > 3 ? .82 : 1))); });
    return { key: key, name: it.name, verb: it.verb, cost: cost };
  }) };
}
function crewName(who, done) { var c = RANKS[rankIndex(done === undefined ? D().done : done)]; return who === 'salih' ? c[2] + ' Salih' : c[0] + ' Muaz'; }
var PROMO = [null,
  ['S:explain|Muaz, hazır ol! Emir geldi: bugünden sonra Onbaşı Muaz’sın.', 'M:surprised|Ben mi? Komutanım, kâğıdı ters tutmuyorsunuz değil mi?', 'S:laugh|Düz tutuyorum. Tebrikler. Çay yine de sende.'],
  ['S:happy|Çavuş oldun Muaz. Artık sesin gür çıkacak.', 'M:shy|Dün denedim komutanım. Kedi bile dönüp bakmadı.', 'S:smirk|Kedi rütbeye değil, balığa bakar.'],
  ['S:proud|Tebrikler Teğmen Muaz. Bunu alnının teriyle kazandın.', 'M:dream|Annem mahalleye çoktan haber salmıştır komutanım.', 'S:grin|Salmış. Tebrik telgrafı senden önce geldi.'],
  ['M:proud|Komutanım, emir geldi. Siz Binbaşı oldunuz, ben de Yüzbaşı!', 'S:proud|Yüzbaşı Muaz... Eski rütbemi sana emanet ediyorum.', 'M:shy|Çayın demini de emanet edin komutanım, onu hâlâ tutturamadım.'],
  ['S:happy|Yine terfi var Muaz. Sen Binbaşı oldun, ben Albay.', 'M:laugh|Kedi hâlâ onbaşı komutanım. Çok bozuldu.', 'S:smirk|Ona da bir tabak süt yazdır. Resmî evrakla.'],
  ['S:proud|Albay Muaz! Şapkasını at yiyen o er nereye gitti?', 'M:dream|Bir yere gitmedi komutanım. Şapkayı hâlâ arıyor.', 'S:laugh|Rütben büyüdü, sen aynı kaldın. İyi ki.'],
  ['S:proud|Paşa oldun Muaz. Bir gün olur muyum diye sormuştun.', 'M:shocked|Siz de o gün “çayı düzeltirsen” demiştiniz!', 'S:laugh|Çay hâlâ kötü. Ama yürek tamam, Muaz Paşa.']];
function promoLines(k) { return PROMO[k].map(function (t) { var m = /^([SM]):(\w+)\|(.*)$/.exec(t); return { who: m[1] === 'S' ? 'salih' : 'muaz', mood: m[2], text: m[3] }; }); }
/* Alınmamış terfi ödülü. a.ranked = ödülü alınmış son rütbe; a.orbed = eski sürümde 1 Küresi verilmiş son rütbe */
function prize() {
  var a = D(), k = rankIndex(a.done), c = 0, o = 0;
  for (var i = a.ranked + 1; i <= k; i++) { c += RANKS[i][3]; o += RANKS[i][4] - (i <= a.orbed ? 1 : 0); }
  return k > a.ranked ? { k: k, coins: c, orbs: o, text: prizeText(c, o) } : null;
}
function prizeText(c, o) { return [c ? c + ' altın' : '', o ? o + ' Küre' : ''].filter(String).join(' ve '); }
function claim() {
  var z = prize(); if (!z) return null;
  D().ranked = z.k; if (z.coins) ctx.coins(z.coins); if (z.orbs) ctx.booster('orb', z.orbs);
  persist(); return z;
}
function rankIndex(done) { var r = 0; RANKS.forEach(function (x, i) { if (done >= x[1]) r = i; }); return r; }
function canMake(it) { var a = D(); return MATS.every(function (m) { return a.m[m] >= (it.cost[m] || 0); }); }
/* parçayı üretir; sevkiyat tamamlandıysa ödül bilgisini döndürür */
function make(i) {
  var a = D(), o = order(a.done), it = o.items[i];
  if (!it || a.made[i] || !canMake(it)) return null;
  MATS.forEach(function (m) { a.m[m] -= it.cost[m] || 0; });
  a.made[i] = 1;
  var res = { item: it, complete: false };
  if (o.items.every(function (x, k) { return a.made[k]; })) {
    var before = rankIndex(a.done);
    a.done++; a.made = {};
    res.complete = true; res.order = o.name; res.number = a.done; res.rewards = [];
    var boost = ['hammer', 'glove', 'rowblast', 'shuffle', 'arrow', 'bomb'][a.done % 6];
    var names = { hammer: 'Çekiç', glove: 'Eldiven', rowblast: 'Sıra temizleyici', shuffle: 'Karıştır', arrow: 'Ok', bomb: 'Patlayıcı' };
    ctx.coins(50); res.rewards.push('+50 altın');
    ctx.booster(boost, 1); res.rewards.push('+1 ' + names[boost]);
    if (a.done % 3 === 0 && K && K.addCard) { try { res.rewards.push(K.addCard().text); } catch (e) {} }
    if (rankIndex(a.done) > before) { res.rank = rankIndex(a.done); }
  }
  persist();
  return res;
}

/* ---------------- Konuşmalar ----------------
   Teğmen Muaz sevkiyatı getirir, Yüzbaşı Salih onaylar. Dialog.play varsa o gösterir, yoksa düz metin. */
var SAY = {
  order: [
    ['Komutanım, yeni sevkiyat emri geldi: {ad}.', 'Güzel. Listeyi kontrol et Muaz, sonra ocağı yakalım.', 'talk', 'smile'],
    ['{ad} için emir var komutanım. Körüğü ben çekerim!', 'Çek ama bu sefer kaşlarını da yakma Muaz. Onaylandı.', 'grin', 'doubt'],
    ['Komutanım, sırada {ad} var. Malzemeyi saydım, iki kere.', 'İki kere saydıysan üçüncüye ben bakarım. Başlayalım.', 'proud', 'smirk'],
    ['{ad} bizi bekliyor komutanım. Çay da demlendi.', 'Sevkiyat onaylandı Muaz. Çayı... biraz açık koy.', 'wink', 'cringe']],
  delivered: [
    ['Araba yola çıktı komutanım! Tek bir sandık bile düşmedi.', 'Aferin Muaz. Sizin de elinize sağlık, iyi iş çıkardık.', 'laugh', 'proud'],
    ['Teslim edildi komutanım. Arabacı selam söyledi.', 'Aleykümü sonra, sıradaki liste önce. Şaka Muaz, sağ olsun.', 'happy', 'wink'],
    ['Komutanım, atölyede iğne ipliğine kadar yerli yerinde.', 'Gördüm. Siz de görün: bu kışla yeniden çalışıyor.', 'proud', 'happy']]
};
SAY.delivered[1][1] = 'Sağ olsun. Sıradaki listeye geçmeden bir soluklan Muaz.';
function lines(pair, name, mood) {
  return [{ who: 'muaz', mood: pair[2] || mood || 'happy', text: pair[0].replace('{ad}', name) }, { who: 'salih', mood: pair[3] || (mood === 'idle' ? 'idle' : 'happy'), text: pair[1].replace('{ad}', name) }];
}
function hasDialog() { return !!(root.Dialog && typeof root.Dialog.play === 'function'); }
function talk(list, then) { try { root.Dialog.play(list, then || function () {}); return true; } catch (e) { if (root.console) console.error(e); return false; } }
function speech(list) {
  return K.h('div', 'ar-talk', list.map(function (l) {
    return K.h('div', 'ar-line ar-' + l.who, pic(l.who + '_head', 'ar-head', l.who === 'salih' ? 2 : 10), K.h('p', '', K.h('b', '', l.name || crewName(l.who)), l.text));
  }));
}
function orderLines() { var a = D(); return lines(SAY.order[a.done % SAY.order.length], order(a.done).name, 'idle'); }
function deliveryLines(res) {
  var list = lines(SAY.delivered[(res.number - 1) % SAY.delivered.length], res.order);
  if (!res.rank) return list;
  list.forEach(function (l) { l.name = crewName(l.who, res.number - 1); }); /* terfi okunana dek eski rütbe yazar */
  return list.concat(promoLines(res.rank));
}
/* yeni sevkiyat bir kez duyurulur */
function announce() {
  var a = D();
  if (!unlocked() || a.told === a.done + 1 || !hasDialog()) return;
  if (talk(orderLines())) { a.told = a.done + 1; persist(); }
}

/* ---------------- Ekran ---------------- */
function pic(name, cls, fallback) {
  var i = document.createElement('img'); i.alt = ''; i.className = cls;
  i.onerror = function () { if (i.parentNode) i.parentNode.replaceChild(K.emblem(fallback || 0, 48), i); };
  i.src = 'img/' + name + '.webp';
  return i;
}
function matChip(m, text, short) { return K.h('span', 'ar-mat' + (short ? ' short' : ''), pic('m_' + m, 'ar-mi', MATS.indexOf(m)), K.h('b', '', text)); }
function background(el) {
  var stage = Math.max(0, Math.min(ROOM_TASKS, int(S().tasks) - ROOM_FIRST)), name = 'room' + ROOM + '_' + stage, probe = new Image();
  var put = function (n) { el.style.backgroundImage = 'linear-gradient(180deg,rgba(8,14,30,.86),rgba(8,14,30,.6) 45%,rgba(8,14,30,.9)),url("img/' + n + '.webp")'; };
  put('bg_board');
  probe.onload = function () { put(name); }; probe.src = 'img/' + name + '.webp';
}
function unlocked() { return int(S().level) > UNLOCK; }
function rankMedal(r, size) {
  var w = K.h('span', 'ar-rank'); w.style.width = w.style.height = size + 'px';
  w.appendChild(K.emblem([10, 10, 2, 2, 1, 1, 6, 2][r] || 2, size));
  return w;
}
function render(body) {
  var h = K.h, a = D(), r = rankIndex(a.done), next = RANKS[r + 1];
  if (!unlocked()) {
    K.add(body, h('div', 'so-hero', pic('e_araba', 'ar-cart', 10), h('h3', '', 'Atölye henüz kapalı'), h('p', '', UNLOCK + '. bölümü tamamlayınca demirhane açılır. Kazandığınız malzemeler şimdiden birikiyor.')));
    return;
  }
  K.add(body, h('div', 'so-banner', rankMedal(r, 64), h('div', 'so-grow', h('h3', '', 'Muaz’ın rütbesi: ' + RANKS[r][0]),
    h('p', '', next ? next[0] + ' için ' + (next[1] - a.done) + ' sevkiyat' : 'En yüksek rütbeye ulaştı'), K.bar(a.done - RANKS[r][1], next ? next[1] - RANKS[r][1] : 1),
    h('small', '', next ? next[0] + ' ödülü: ' + prizeText(next[3], next[4]) : ''), h('small', '', 'Komutanı: ' + crewName('salih')))));
  K.add(body, h('div', 'ar-mats', MATS.map(function (m) { var c = matChip(m, a.m[m]); c.appendChild(h('small', '', MAT_NAME[m])); return c; })));
  if (!hasDialog()) K.add(body, speech(orderLines()));
  var o = order(a.done), made = o.items.filter(function (x, i) { return a.made[i]; }).length;
  K.add(body, [h('div', 'ar-title', h('h3', 'so-grow', 'Sevkiyat ' + (a.done + 1) + ': ' + o.name), h('small', '', made + ' / ' + o.items.length))]);
  o.items.forEach(function (it, i) {
    var costs = h('div', 'ar-costs', MATS.filter(function (m) { return it.cost[m]; }).map(function (m) { return matChip(m, it.cost[m], !a.made[i] && a.m[m] < it.cost[m]); }));
    K.add(body, h('div', 'so-row ar-item' + (a.made[i] ? ' own' : ''), pic('e_' + it.key, 'ar-img', 9), h('div', 'so-grow', h('b', '', it.name), costs),
      a.made[i] ? h('span', 'so-done', '\u2713') : K.btn(it.verb, 'primary', function () { forge(i, it); }, !canMake(it))));
  });
  K.add(body, h('p', 'so-note', 'Malzeme, kazandığınız bölümlerden gelir. Zor bölümler iki kat verir.'));
}
/* üç vuruşta üretim; yarıda bırakılırsa malzeme harcanmaz */
function forge(i, it) {
  var h = K.h, hits = 0, stage = h('button', 'ar-anvil', pic('e_' + it.key, 'ar-work', 9)), bar = h('div', 'so-bar', h('i')), v = K.view();
  stage.type = 'button'; stage.setAttribute('aria-label', 'Vur'); bar.firstChild.style.width = '0';
  stage.addEventListener('click', function () {
    if (hits >= 3) return;
    hits++; bar.firstChild.style.width = Math.round(hits * 100 / 3) + '%';
    stage.classList.remove('hit'); void stage.offsetWidth; stage.classList.add('hit');
    for (var s = 0; s < 10; s++) {
      var p = h('i', 'ar-spark'); p.style.setProperty('--x', Math.round(Math.cos(s * .63 + hits) * 70) + 'px'); p.style.setProperty('--y', Math.round(Math.sin(s * .63 + hits) * 55) + 'px');
      stage.appendChild(p); setTimeout(function (n) { if (n.parentNode) n.parentNode.removeChild(n); }, 500, p);
    }
    if (root.Sfx) { try { root.Sfx.play('tick'); } catch (e) {} }
    if (hits === 3) setTimeout(function () {
      if (K.view() !== v || !v.sheet) return;
      var res = make(i);
      K.closeDialog(); K.draw();
      if (res && res.complete) deliver(res); else if (res) toast(res.item.name + ' hazır');
    }, 450);
  });
  K.dialog(it.name, h('div', '', h('p', '', 'Hazırlamak için üç kez dokunun.'), stage, bar), [['Vazgeç', 'alt']]);
}
function deliver(res) {
  var h = K.h;
  var road = h('div', 'ar-road', pic('e_araba', 'ar-wagon', 10));
  var said = deliveryLines(res);
  K.dialog('Sevkiyat yola çıktı', h('div', '', road, h('p', '', res.order + ' tamamlandı.'), res.rank ? h('p', 'ar-up', 'Muaz terfi ediyor!') : null,
    res.rewards.map(function (t) { return h('p', 'ar-reward', t); }), hasDialog() ? null : speech(said)),
    [['Devam', 'primary', function () {
      var a = D(); a.told = a.done + 1; persist();
      if (!hasDialog()) { if (res.rank) setTimeout(celebrate, 0); return; }
      if (!res.rank) { talk(said.concat(orderLines())); return; }
      talk(said, function () { celebrate(function () { talk(orderLines()); }); });
    }]]);
}
/* Terfi kutlaması: madalya, yeni rütbe, ödül */
function celebrate(then) {
  var z = prize(), v = K.view(), h = K.h;
  if (!z || !v || !v.army) { if (typeof then === 'function') then(); return; }
  if (root.Sfx) { try { root.Sfx.play('star'); } catch (e) {} }
  var rays = h('div', 'ar-ceremony', h('i', 'ar-rays'), rankMedal(z.k, 128), pic('muaz_head', 'ar-face', 10));
  K.dialog('Terfi!', h('div', '', rays, h('p', 'ar-newrank', RANKS[z.k][0] + ' Muaz'),
    h('p', '', RANKS[z.k][2] !== RANKS[z.k - 1][2] ? 'Komutanı da yükseldi: ' + RANKS[z.k][2] + ' Salih' : 'Sevkiyatlardaki emeğinin karşılığı.'), h('p', 'ar-reward', '+' + z.text)),
    [['Ödülünü al', 'primary', function () { var c = claim(); K.draw(); if (c) toast(c.text + ' hesabınıza eklendi'); if (typeof then === 'function') setTimeout(function () { if (K.view() === v) then(); }, 1900); }]]);
}
function open() {
  var v = K.open('Orduya Hazırlık', [], render);
  v.army = true; v.el.classList.add('ar'); background(v.el);
  if (unlocked() && prize()) celebrate(announce); else announce();
}
function safe(f, fallback) { return function () { if (!ctx) return fallback; try { return f.apply(null, arguments); } catch (e) { if (root.console) console.error(e); return fallback; } }; }

var Army = {
  init: function (c) { ctx = c; try { D(); persist(); } catch (e) { if (root.console) console.error(e); } },
  onWin: safe(function (x) {
    x = x || {};
    var a = D(), g = gain(x.stats, x.hard, a.m, x.level);
    MATS.forEach(function (m) { a.m[m] = Math.min(CAP, a.m[m] + g[m]); });
    persist();
    return g;
  }, null),
  onLose: function () {},
  homeButton: safe(function () {
    var a = D(), ready = unlocked() ? order(a.done).items.filter(function (it, i) { return !a.made[i] && canMake(it); }).length : 0;
    return { key: 'army', img: 'e_araba', src: 'img/e_araba.webp', label: 'Orduya Hazırlık', badge: unlocked() && prize() ? '!' : ready ? String(ready) : '', locked: !unlocked(), open: safe(open) };
  }, null),
  back: safe(function () { var v = K.view(); return v && v.army ? Social.back() : false; }, false),
  _data: { MATS: MATS, ITEMS: ITEMS, ORDERS: ORDERS, RANKS: RANKS, UNLOCK: UNLOCK, order: order, gain: gain, make: make, rankIndex: rankIndex, claim: claim, prize: prize },
  /* alınmamış terfi ödülü var mı */
  pending: function () { try { return !!ctx && unlocked() && !!prize(); } catch (e) { return false; } },
  crewName: function (who) { try { return crewName(who); } catch (e) { return ''; } }
};
root.Army = Army;
if (typeof module !== 'undefined' && module.exports) module.exports = Army;
})(typeof window !== 'undefined' ? window : globalThis);
