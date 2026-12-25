/* İstanbul Boğazı - Bölük (klan). events.js'den sonra yüklenir; Social._club olarak bağlanır.
   - fb/config.js ve Firebase SDK Bölük ekranı açılınca ya da günde bir giriş kaydı (visit) için yüklenir.
   - Kullanıcı metni yalnızca textContent ile yazılır.
   - DÜRÜSTLÜK NOTU: puanları istemci bildirir; değiştirilmiş bir istemci sahte galibiyet yazabilir.
     Kurallar yalnızca hızı ve miktarı sınırlar. Ödüller yerel oyun altınıdır, gerçek değer taşımaz.
     Kesin doğrulama sunucu kodu (Cloud Functions, ücretli plan) gerektirir. */
(function (root) {
'use strict';
var Social = root.Social, K = Social && Social._kit;
if (!K) return;
var h = K.h, add = K.add, btn = K.btn;
var MAX = 30, TEXT_MAX = 200, WK = 100000, FRIENDS = 50, MSG_GAP = 3000, REQ_GAP = 4 * 3600000, WIN_GAP = 20000, DONORS = 5;
/* Haftalık bölük sandıkları: [bölük galibiyeti, altın, güçlendirici, adet] */
var TIERS = [[20, 30], [50, 50, 'hammer', 1], [100, 80, 'rowblast', 1], [200, 150, 'bomb', 2], [350, 300, 'orb', 2]];
/* Bölük seviyesi: toplam galibiyet eşikleri. Her seviye günlük istihkakı ve galibiyet desteğini büyütür. */
var LEVELS = [0, 30, 100, 250, 500, 900, 1500, 2500, 4000, 6000];
/* Haftalık lig: ilk 3 ve ilk 10 */
var LEAGUE = [[300, 3], [200, 2], [150, 1]], LEAGUE_REST = [75, 0];
var BOOST = { hammer: 'Çekiç', glove: 'Eldiven', rowblast: 'Sıra temizleyici', shuffle: 'Karıştır', arrow: 'Ok', bomb: 'Patlayıcı', orb: 'Küre' };
/* İhlal basamakları (dakika): uyarı, 10 dk, 1 saat, 1 gün, 7 gün. 30 gün temiz kalınca sayaç sıfırlanır. */
var MUTE = [0, 10, 60, 1440, 10080], CLEAN = 30 * 86400000;
function level(xp) { var l = 1; LEVELS.forEach(function (n, i) { if (K.int(xp) >= n) l = i + 1; }); return l; }
var ROLES = { owner: 'Bölük Komutanı', elder: 'Çavuş', member: 'Er' };

/* ---------------- Metin süzgeci ----------------
   Kelime bazlıdır: "sık, götür, sikke, amin, amca" gibi sözcükler engellenmez.
   İstemci süzgecidir; kesin değildir, bu yüzden şikâyet/engelleme de vardır. */
var EXACT = ('amk aq amq mk mq sg oç sik göt götü götün götüne götveren götlek pic piç bok salak aptal ibne puşt pust yavşak yavsak gavat kahpe kaltak ' +
  'gerzek dangalak dallama lavuk kevaşe kevase sürtük surtuk haysiyetsiz ahlaksız beyinsiz embesil lan ulan amına amcık oruspu yarak dalyarak ' +
  'shit dick cunt slut whore porn porno sex seks').split(' ');
var PREFIX = ('orospu orosbu orspu siktir siktiğ siktig siktim sikti sikey sikim siker sikiş sikis sikik sikiyim amcık amcik amına amina aminakoy ananısik ananisik ' +
  'yarrak yarak piçl pezevenk şerefsiz serefsiz gerizekal götver kahpe yavşak ibnel fuck motherfuck bitch asshole bastard nigger faggot').split(' ');
var LEET = { '0': 'o', '1': 'i', '3': 'e', '4': 'a', '5': 's', '7': 't', '@': 'a', '$': 's' };
function lower(s) { return String(s).replace(/I(?=[a-z])/g, function () { return 'ı'; }).toLocaleLowerCase('tr'); }
function tokens(s) {
  var t = lower(s).replace(/[\u200B-\u200F\u2060\uFEFF]/g, '').replace(/[013457@$]/g, function (c) { return LEET[c]; });
  var parts = t.split(/[^a-zçğıöşüâîû]+/).filter(Boolean), out = [], one = '';
  parts.forEach(function (p) { if (p.length === 1) { one += p; return; } if (one) { out.push(one); one = ''; } out.push(p); });
  if (one) out.push(one);
  return out;
}
function profane(s) {
  /* İngilizce büyük I harfi Türkçede ı olur; iki okuma da denenir */
  return [tokens(s), tokens(String(s).replace(/I/g, 'i'))].some(function (list, reading) {
    return list.some(function (w) {
      return [w, w.replace(/(.)\1{2,}/g, '$1'), w.replace(/(.)\1+/g, '$1')].some(function (v, i) {
        /* 'SIK SIK' = 'sık sık' */
        if (i < 2 && !(reading && v === 'sik') && EXACT.indexOf(v) >= 0) return true;
        return PREFIX.some(function (p) { return v.indexOf(p) === 0; });
      });
    });
  });
}
var LINK = /(https?:|www\.|\bt\.me\b|[a-z0-9-]{2,}\s?(\.|\(dot\)|\[\.\])\s?(com|net|org|tr|io|me|co|ly|gg|xyz|info|app)(?![a-zçğıöşü])|@[a-z0-9_.]{3,})/i;
var PHONE = /(\d[\s().,_*+\-\/]{0,3}){7,}/;
var MAIL = /(\S\s*@\s*\S|\(at\)|\[at\]|\b(g\s?mail|hotmail|outlook|yandex|icloud|yahoo|proton\s?mail|e-?posta(m|mı)|mailim)\b|nokta\s?com)/i;
var NUMS = ' sıfır bir iki üç dört beş altı yedi sekiz dokuz on yirmi otuz kırk elli altmış yetmiş seksen doksan yüz ';
/* yazıyla numara: art arda 6 sayı sözcüğü ya da rakam öbeği */
function spoken(s) {
  var run = 0;
  return lower(s).split(/[^a-zçğıöşü0-9]+/).filter(Boolean).some(function (w) { run = NUMS.indexOf(' ' + w + ' ') >= 0 || /^\d+$/.test(w) ? run + 1 : 0; return run >= 6; });
}
/* numarayı parça parça gönderme: son 2 dakikadaki rakam mesajları birleştirilir */
var bits = [];
function pieces(s, t) {
  bits = bits.filter(function (b) { return t - b[0] < 120000; });
  var d = s.replace(/\D/g, ''), letters = s.replace(/[^a-zçğıöşü]/gi, '');
  if (d.length < 2 || letters.length > 2) return false;
  var all = bits.reduce(function (n, b) { return n + b[1]; }, d.length);
  if (all >= 7) return true;
  bits.push([t, d.length]); return false;
}
function clean(s) { return String(s === null || s === undefined ? '' : s).replace(/[\u0000-\u001F\u007F\u2028\u2029\u202A-\u202E\u2066-\u2069]/g, ' ').replace(/\s+/g, ' ').trim(); }
/* sorun varsa açıklaması, yoksa '' */
function problem(s, min, max) {
  if (s.length < min) return 'En az ' + min + ' karakter yazın';
  if (s.length > max) return 'En fazla ' + max + ' karakter';
  if (MAIL.test(s)) return 'E-posta paylaşılamaz';
  if (LINK.test(s)) return 'Bağlantı paylaşılamaz';
  if (PHONE.test(s) || spoken(s)) return 'Telefon numarası paylaşılamaz';
  if (profane(s)) return 'Uygunsuz ifade kullanılamaz';
  return '';
}

/* ---------------- Veri bağdaştırıcısı ----------------
   {connect()->uid, get(path), query(path,{where:[f,v],order:[f,dir],limit}), listen(path,opts,cb,err)->kapat,
    batch([{op:'set'|'update'|'delete',path,data}]), id(), deleteUser(), ts, inc(n), union(x)}
   Testler kendi bellek içi bağdaştırıcısını init({clubAdapter}) ile verir; üründe yalnızca Firestore vardır. */
function loadScript(src) {
  return new Promise(function (ok, fail) {
    var s = document.createElement('script'); s.src = src; s.onload = ok;
    s.onerror = function () { s.parentNode.removeChild(s); fail(new Error('yüklenemedi ' + src)); };
    document.head.appendChild(s);
  });
}
function firestoreAdapter(cfg) {
  var fb, db, auth, FV;
  function q(path, o) {
    var r = db.collection(path);
    if (o.where) r = r.where(o.where[0], o.where[2] || '==', o.where[1]);
    if (o.order) r = r.orderBy(o.order[0], o.order[1]);
    return r.limit(o.limit || 30);
  }
  function doc(d) { if (!d.exists) return null; var x = d.data({ serverTimestamps: 'estimate' }); for (var k in x) if (x[k] && x[k].toMillis) x[k] = x[k].toMillis(); x.id = d.id; return x; }
  return {
    connect: function () {
      fb = root.firebase;
      if (!fb.apps.length) fb.initializeApp(cfg);
      db = fb.firestore(); auth = fb.auth(); FV = fb.firestore.FieldValue;
      this.ts = FV.serverTimestamp(); this.inc = function (n) { return FV.increment(n); }; this.union = function (x) { return FV.arrayUnion(x); }; this.date = function (ms) { return fb.firestore.Timestamp.fromMillis(ms); };
      /* kayıtlı anonim oturum varsa onu kullan */
      return new Promise(function (ok, fail) {
        var off = auth.onAuthStateChanged(function (u) {
          off();
          if (u) ok(u.uid); else auth.signInAnonymously().then(function (c) { ok(c.user.uid); }, fail);
        }, fail);
      });
    },
    get: function (path) { return db.doc(path).get({ source: 'server' }).then(doc); },
    query: function (path, o) { return q(path, o).get({ source: 'server' }).then(function (s) { return s.docs.map(doc); }); },
    listen: function (path, o, cb, err) { return q(path, o).onSnapshot(function (s) { cb(s.docs.map(doc)); }, err); },
    batch: function (ops) {
      var b = db.batch();
      ops.forEach(function (o) { var r = db.doc(o.path); if (o.op === 'delete') b.delete(r); else if (o.op === 'update') b.update(r, o.data); else if (o.op === 'merge') b.set(r, o.data, { merge: true }); else b.set(r, o.data); });
      return b.commit();
    },
    id: function () { return db.collection('_').doc().id; },
    deleteUser: function () { return auth.currentUser ? auth.currentUser.delete() : Promise.resolve(); }
  };
}
var configP = null;
function config() {
  if (root.BK_FB !== undefined) return Promise.resolve(root.BK_FB);
  if (!configP) configP = loadScript('fb/config.js').then(function () { return root.BK_FB || null; }, function () { configP = null; return null; });
  return configP;
}
function timed(p) { return new Promise(function (ok, fail) { var t = setTimeout(function () { fail(new Error('zaman aşımı')); }, 12000); p.then(function (v) { clearTimeout(t); ok(v); }, function (e) { clearTimeout(t); fail(e); }); }); }

/* ---------------- Durum ---------------- */
var A = null, uid = null, me = null, club = null, member = null, msgs = [], unsub = null, connecting = null, busy = false, data = {}, lastSend = 0, winT = 0, giftT = 0, draft = '', room = 'club';
function now() { var c = K.ctx; return c && c.now ? c.now() : Date.now(); }
function week() { return Math.floor((Math.floor(now() / 86400000) + 3) / 7); }
function L() { var c = K.D().club; if (!c.gifts || typeof c.gifts !== 'object') c.gifts = {}; if (!Array.isArray(c.seen)) c.seen = []; if (!Array.isArray(c.tiers)) c.tiers = []; return c; }
/* haftalık yerel sayaç: geçen haftanın katkısı lig ödülü için saklanır */
function roll() { var l = L(), w = week(); if (l.wkW !== w) { l.prev = l.wkW === w - 1 && l.wkC ? { w: l.wkW, c: l.wkC, n: K.int(l.wkN) } : null; l.wkW = w; l.wkN = 0; l.tiers = []; } return l; }
function isStaff() { return member && (member.role === 'owner' || member.role === 'elder'); }
function err(e) {
  if (root.console) console.error(e);
  var code = String(e && (e.code || e.message) || e);
  K.toast(/permission/.test(code) ? 'İşlem şu an yapılamadı' : 'Bağlantı kurulamadı');
}
function run(p) {
  if (busy) return Promise.resolve();
  busy = true;
  return Promise.resolve().then(p).then(function () { busy = false; redraw(); }, function (e) { busy = false; err(e); redraw(); });
}
function connect() {
  if (uid) return Promise.resolve(true);
  if (connecting) return connecting;
  var injected = K.ctx && K.ctx.clubAdapter;
  connecting = (injected ? Promise.resolve(injected) : config().then(function (cfg) {
    if (!cfg) return null;
    var ready = root.firebase && root.firebase.firestore ? Promise.resolve() :
      loadScript('fb/firebase-app-compat.js').then(function () { return loadScript('fb/firebase-auth-compat.js'); }).then(function () { return loadScript('fb/firebase-firestore-compat.js'); });
    return ready.then(function () { return firestoreAdapter(cfg); });
  })).then(function (a) {
    if (!a) return false;
    A = a;
    return timed(A.connect()).then(function (id) { uid = id; return true; });
  }).then(function (v) { connecting = null; return v; }, function (e) { connecting = null; throw e; });
  return connecting;
}
function profilePath() { return 'profiles/' + uid; }
function cp(cid) { return 'clubs/' + (cid || club.id); }
function refresh() {
  return timed(A.get(profilePath())).then(function (p) {
    me = p; club = null; member = null; stop();
    if (!p || !p.clubId) return;
    return timed(A.get('clubs/' + p.clubId + '/members/' + uid)).then(function (m) {
      /* atılmış ya da kapanmış bölük: kendi kaydını temizle */
      if (!m) return timed(A.batch([{ op: 'update', path: profilePath(), data: { clubId: '' } }])).then(function () { me.clubId = ''; });
      return timed(A.get('clubs/' + p.clubId)).then(function (c) { club = c; member = m; });
    });
  }).then(function () { if (me) { var l = roll(); l.joined = !!club; l.lvl = club ? level(club.xp) : 0; l.wkC = club ? club.id : ''; K.persist(); seen(); flushWins(); flushGifts(); } });
}
function stop() { if (unsub) { unsub(); unsub = null; } msgs = []; }
function seen() { if (now() - K.int(me.seenAt) < 300000) return; me.seenAt = now(); A.batch([{ op: 'update', path: profilePath(), data: { seenAt: A.ts } }]).catch(function () {}); }
/* Günlük giriş kaydı: oyuncu başına günde bir, isimsiz (stats/{uid}) ve günün sayacı (daily/{gün}). Gün Türkiye saatine göredir. Hata oyuncuya gösterilmez. */
var visiting = false;
function trDay() { return Math.floor((now() + 10800000) / 86400000); }
function visit() {
  var l = L(), day = trDay();
  if (visiting || l.vDay === day) return Promise.resolve();
  visiting = true;
  return connect().then(function (ok) {
    if (!ok) return;
    var id = uid, path = 'stats/' + id;
    return timed(A.get(path)).then(function (s) {
      if (s && s.day >= day) { l.vDay = day; K.persist(); return; }
      var days = (s && Array.isArray(s.days) ? s.days : []).filter(function (d) { return d > day - 30 && d < day; }).concat([day]);
      var data = { last: A.ts, day: day, n: K.int(s && s.n) + 1, days: days, level: K.int(K.ctx.save.level) };
      if (!s) data.first = A.ts;
      return timed(A.batch([{ op: s ? 'update' : 'set', path: path, data: data }, { op: 'merge', path: 'daily/' + day, data: { day: day, n: A.inc(1), yeni: A.inc(s ? 0 : 1) } }])).then(function () { l.vDay = day; K.persist(); });
    });
  }).then(function () { visiting = false; }, function () { visiting = false; });
}
function online(p) { return p && now() - K.int(p.seenAt) < 420000; }
function square() { return room === 'sq' || !club; }
function mpath() { return square() ? 'square' : cp() + '/msgs'; }
function listen() {
  if (unsub || !me) return;
  var path = mpath(), sq = square();
  if (sq) sweep();
  unsub = A.listen(path, { order: ['at', 'desc'], limit: sq ? 30 : 50 }, function (list) {
    if (mpath() !== path) return;
    msgs = list.slice().reverse(); if (!sq) collectLives(); redraw(true);
  }, function (e) { stop(); err(e); });
}

/* Meydan'da 3 günden eski mesajları ilk giren temizler */
var swept = 0;
function sweep() {
  if (now() - swept < 3600000) return;
  swept = now();
  A.query('square', { order: ['at', 'asc'], limit: 20 }).then(function (list) {
    var old = list.filter(function (m) { return now() - K.int(m.at) > 3 * 86400000 + 600000; });
    if (old.length) return A.batch(old.map(function (m) { return { op: 'delete', path: 'square/' + m.id }; }));
  }).catch(function () {});
}

/* ---------------- Galibiyet ve armağan ---------------- */
function win() {
  var l = L();
  if (!l.accepted) return;
  roll();
  if (l.joined) { l.wkN = K.int(l.wkN) + 1; K.ctx.coins(2 * K.int(l.lvl)); }
  if (l.week !== week()) { l.week = week(); l.pending = 0; }
  l.pending = Math.min(20, K.int(l.pending) + 1);
  flushWins(); flushGifts();
}
/* yazım başına en çok 5 galibiyet ve galibiyet başına 20 sn: kurallarla aynı */
function flushWins() {
  var l = L();
  clearTimeout(winT);
  if (!uid || !me || !K.int(l.pending)) return Promise.resolve();
  if (l.week !== week()) { l.pending = 0; return Promise.resolve(); }
  var n = Math.min(5, l.pending), wait = K.int(me.lastWinAt) + WIN_GAP * n + 1000 - now();
  if (wait > 0) { winT = setTimeout(flushWins, wait); return Promise.resolve(); }
  var w = week(), same = me.week === w, ops = [{ op: 'update', path: profilePath(), data: { week: w, wins: (same ? K.int(me.wins) : 0) + n, rank: w * WK + (same ? K.int(me.wins) : 0) + n, total: K.int(me.total) + n, lastWinAt: A.ts } }];
  var c = club, m = member, mw = 0;
  l.pending -= n; K.persist();
  return (c ? timed(A.get('clubs/' + c.id)).then(function (fresh) {
    if (!fresh) return;
    mw = (m.week === w ? K.int(m.wins) : 0) + n;
    var score = (fresh.week === w ? K.int(fresh.score) : 0) + n;
    ops.push({ op: 'update', path: 'clubs/' + c.id + '/members/' + uid, data: { week: w, wins: mw, lastWinAt: A.ts } });
    var up = { week: w, xp: A.inc(n), score: fresh.week === w ? A.inc(n) : n, rank: fresh.week === w ? A.inc(n) : w * WK + n };
    if (fresh.week !== w) up.prank = K.int(fresh.rank);
    ops.push({ op: 'update', path: 'clubs/' + c.id, data: up });
    c.week = w; c.score = score; c.xp = K.int(fresh.xp) + n; l.lvl = level(c.xp);
  }) : Promise.resolve()).then(function () { return timed(A.batch(ops)); }).then(function () {
    me.week = w; me.wins = ops[0].data.wins; me.total = ops[0].data.total; me.lastWinAt = now();
    if (m && mw) { m.week = w; m.wins = mw; }
    redraw(true);
  }, function (e) { l.pending = Math.min(20, K.int(l.pending) + n); K.persist(); if (root.console) console.error(e); });
}
function gift(place) {
  var l = L();
  if (!l.accepted || !l.joined) return;
  l.gifts[place] = l.gifts[place] || 1; K.persist();
  flushGifts();
}
function flushGifts() {
  var l = L(), k = Object.keys(l.gifts).filter(function (x) { return l.gifts[x] === 1; })[0];
  clearTimeout(giftT);
  if (k === undefined || !uid || !club) return;
  if (now() - lastSend < MSG_GAP + 500) { giftT = setTimeout(flushGifts, MSG_GAP + 600); return; }
  l.gifts[k] = 2; K.persist();
  post('gift', '', { place: +k }).catch(function (e) { l.gifts[k] = 1; if (root.console) console.error(e); });
}
function post(type, text, extra, path) {
  var id = A.id(), d = { uid: uid, name: me.name, emblem: me.emblem, type: type, text: text, at: A.ts };
  for (var k in extra) d[k] = extra[k];
  var p = { lastMsgId: id, lastMsgAt: A.ts, seenAt: A.ts };
  if (type === 'life') p.lastReqAt = A.ts;
  lastSend = now();
  return timed(A.batch([{ op: 'set', path: (path || cp() + '/msgs') + '/' + id, data: d }, { op: 'update', path: profilePath(), data: p }])).then(function () {
    me.lastMsgId = id; if (type === 'life') me.lastReqAt = now();
  });
}
function mutedMs() { return Math.max(K.int(me && me.mutedUntil), K.int(L().mute)) - now(); }
function span(ms) { var m = Math.ceil(ms / 60000); return m < 60 ? m + ' dakika' : m < 1440 ? Math.ceil(m / 60) + ' saat' : Math.ceil(m / 1440) + ' gün'; }
/* argo ve küfür: mesaj gitmez, ihlal yazılır, tekrarında yazma hakkı durur */
function strike() {
  var n = (now() - K.int(me.strikeAt) > CLEAN ? 0 : K.int(me.strikes)) + 1, mins = MUTE[Math.min(n, MUTE.length) - 1], old = K.int(me.mutedUntil);
  var until = mins ? Math.max(old, now() + mins * 60000) : old, next = MUTE[Math.min(n + 1, MUTE.length) - 1];
  me.strikes = n; me.strikeAt = now(); me.mutedUntil = until; L().mute = until; K.persist();
  A.batch([{ op: 'update', path: profilePath(), data: { strikes: n, strikeAt: A.ts, mutedUntil: A.date(until) } }]).catch(function (e) { if (root.console) console.error(e); });
  var v = K.view(); if (v && v.input) v.input.blur(); typing(false);
  K.dialog(mins ? 'Yazma hakkınız durduruldu' : 'Uyarı', h('div', '', h('p', '', 'Mesajınız argo ya da küfür içeriyor, gönderilmedi.'),
    h('p', 'ar-up', mins ? span(mins * 60000) + ' boyunca yazamazsınız' : 'Bu ilk ihlaliniz'), h('p', '', 'Tekrarında ceza: ' + span(next * 60000) + '. 30 gün temiz kalırsanız ihlaller silinir.')), [['Anladım', 'primary']]);
}
function send(text) {
  text = clean(text);
  if (!text) return;
  if (mutedMs() > 0) { K.toast('Yazma hakkınız ' + span(mutedMs()) + ' sonra açılır'); return; }
  if (profane(text)) { draft = ''; var w = K.view(); if (w && w.input) w.input.value = ''; strike(); return; }
  var bad = problem(text, 1, TEXT_MAX) || (pieces(text, now()) ? 'Telefon numarası paylaşılamaz' : '');
  if (bad) { K.toast(bad); return; }
  if (now() - lastSend < MSG_GAP + 100) { K.toast('Biraz bekleyin'); return; }
  draft = '';
  var v = K.view(); if (v && v.input) v.input.value = '';
  post('text', text, null, mpath()).catch(function (e) { draft = text; err(e); });
}
function askLife() {
  if (square()) return;
  if (now() - K.int(me.lastReqAt) < REQ_GAP || now() - lastSend < MSG_GAP) { K.toast('Can isteği 4 saatte bir gönderilir'); return; }
  run(function () { return post('life', '', { donors: [], got: 0 }).then(function () { K.toast('Can isteğiniz gönderildi'); }); });
}
function day() { var l = L(), d = K.today(); if (l.day !== d) { l.day = d; l.helped = 0; l.gifted = 0; } return l; }
function donate(m) {
  run(function () {
    return timed(A.batch([{ op: 'update', path: cp() + '/msgs/' + m.id, data: { donors: A.union(uid) } }])).then(function () {
      var l = day();
      if (K.int(l.helped) < 10) { l.helped = K.int(l.helped) + 1; K.ctx.coins(2); K.toast('Can gönderildi · +2 altın'); K.persist(); } else K.toast('Can gönderildi');
    });
  });
}
function collectLives() {
  msgs.forEach(function (m) {
    if (m.uid !== uid || m.type !== 'life') return;
    var n = Math.min(DONORS, (m.donors || []).length) - K.int(m.got);
    if (n <= 0 || m.taking) return;
    m.taking = true;
    timed(A.batch([{ op: 'update', path: cp() + '/msgs/' + m.id, data: { got: K.int(m.got) + n } }])).then(function () { K.ctx.life(n); K.persist(); K.toast('Bölükten ' + n + ' can geldi'); }, function (e) { if (root.console) console.error(e); });
  });
}
function takeGift(m) {
  var l = day();
  if (l.seen.indexOf(m.id) >= 0 || K.int(l.gifted) >= 5) return;
  l.seen.push(m.id); l.seen = l.seen.slice(-60); l.gifted = K.int(l.gifted) + 1;
  K.ctx.coins(10); K.persist(); K.toast('Armağan alındı · +10 altın'); redraw();
}

/* ---------------- Bölük işlemleri ---------------- */
function saveProfile(name, emblem) {
  name = clean(name);
  var bad = problem(name, 2, 16);
  if (bad) { K.toast(bad); return; }
  run(function () {
    var ops = [me ? { op: 'update', path: profilePath(), data: { name: name, emblem: emblem } } :
      { op: 'set', path: profilePath(), data: { name: name, emblem: emblem, clubId: '', week: week(), wins: 0, total: 0, rank: week() * WK, code: newCode() } }];
    if (me && club) ops.push({ op: 'update', path: cp() + '/members/' + uid, data: { name: name, emblem: emblem } });
    return timed(A.batch(ops)).then(refresh).then(function () { var v = K.view(); if (v) v.editing = false; return toChat(); });
  });
}
function newCode() { var c = '', a = 'ABCDEFGHJKLMNPRSTUVYZ23456789'; while (c.length < 6) c += a.charAt(Math.floor(Math.random() * a.length)); return c; }
function memberDoc(role) { return { name: me.name, emblem: me.emblem, role: role, week: week(), wins: 0, joinedAt: A.ts }; }
/* Bölük kurma şartı (kullanıcı: şimdilik 25 bölüm, sonra kademeli artacak). Katılmak herkese açıktır. */
var KURMA = 25;
function won() { var s = K.ctx.save || {}; return Math.max(0, K.int(s.level) - 1) + K.int(s.usta); }
function createClub(name, desc, emblem, openJoin) {
  if (won() < KURMA) { K.toast('Bölük kurmak için ' + KURMA + ' bölüm kazanın'); return; }
  name = clean(name); desc = clean(desc);
  var bad = problem(name, 3, 20) || (desc ? problem(desc, 1, 80) : '');
  if (bad) { K.toast(bad); return; }
  run(function () {
    var id = A.id();
    return timed(A.batch([
      { op: 'set', path: 'clubs/' + id, data: { name: name, desc: desc, emblem: emblem, open: !!openJoin, ownerId: uid, count: 1, week: week(), score: 0, rank: week() * WK, prank: 0, xp: 0, lastKick: '', createdAt: A.ts } },
      { op: 'set', path: 'clubs/' + id + '/members/' + uid, data: memberDoc('owner') },
      { op: 'update', path: profilePath(), data: { clubId: id } }])).then(refresh).then(toChat);
  });
}
function join(c) {
  return timed(A.batch([
    { op: 'set', path: cp(c.id) + '/members/' + uid, data: memberDoc('member') },
    { op: 'update', path: cp(c.id), data: { count: A.inc(1) } },
    { op: 'update', path: profilePath(), data: { clubId: c.id } }])).then(function () {
      delete L().requests[c.id];
      return timed(A.batch([{ op: 'delete', path: cp(c.id) + '/requests/' + uid }])).catch(function () {});
    }).then(refresh).then(toChat).then(function () { K.toast('Bölüğe katıldınız'); });
}
function apply(c) {
  return timed(A.get(cp(c.id) + '/banned/' + uid)).then(function (b) {
    if (b) { K.toast('Bu bölüğe katılamazsınız'); return; }
    if (c.open) return join(c);
    return timed(A.get(cp(c.id) + '/requests/' + uid)).then(function (r) {
      if (r && r.ok) return join(c);
      if (r) { K.toast('İsteğiniz onay bekliyor'); return; }
      return timed(A.batch([{ op: 'set', path: cp(c.id) + '/requests/' + uid, data: { name: me.name, emblem: me.emblem, ok: false, at: A.ts } }])).then(function () {
        L().requests[c.id] = 1; K.persist(); K.toast('Katılma isteği gönderildi');
      });
    });
  });
}
function leaveOps() {
  if (K.int(club.count) <= 1) return [{ op: 'delete', path: cp() + '/members/' + uid }, { op: 'delete', path: cp() }, { op: 'update', path: profilePath(), data: { clubId: '' } }];
  return [{ op: 'delete', path: cp() + '/members/' + uid }, { op: 'update', path: cp(), data: { count: A.inc(-1) } }, { op: 'update', path: profilePath(), data: { clubId: '' } }];
}
function leave() {
  if (!club) return Promise.resolve();
  stop();
  return timed(A.get(cp())).then(function (c) {
    club = c;
    if (member.role !== 'owner' || K.int(c.count) <= 1) return;
    /* komutan ayrılırken görevi önce bir çavuşa, yoksa en eski ere devreder */
    return timed(A.query(cp() + '/members', { limit: MAX })).then(function (list) {
      var others = list.filter(function (m) { return m.id !== uid; }).sort(function (a, b) { return (b.role === 'elder') - (a.role === 'elder') || K.int(a.joinedAt) - K.int(b.joinedAt); });
      return others.length ? transfer(others[0].id) : null;
    });
  }).then(function () { return timed(A.batch(leaveOps())); }).then(function () { club = null; member = null; if (me) me.clubId = ''; L().joined = false; K.persist(); });
}
function transfer(id) {
  return timed(A.batch([
    { op: 'update', path: cp(), data: { ownerId: id } },
    { op: 'update', path: cp() + '/members/' + id, data: { role: 'owner' } },
    { op: 'update', path: cp() + '/members/' + uid, data: { role: 'elder' } }])).then(function () { member.role = 'elder'; club.ownerId = id; });
}
function kick(id) {
  run(function () {
    return timed(A.batch([
      { op: 'delete', path: cp() + '/members/' + id },
      { op: 'update', path: cp(), data: { count: A.inc(-1), lastKick: id } },
      { op: 'set', path: cp() + '/banned/' + id, data: { by: uid, at: A.ts } }])).then(function () { club.count--; return loadTab('mem'); });
  });
}
function setRole(id, role) { run(function () { return timed(A.batch([{ op: 'update', path: cp() + '/members/' + id, data: { role: role } }])).then(function () { return loadTab('mem'); }); }); }
function delMsg(m) { var path = mpath() + '/' + m.id; run(function () { return timed(A.batch([{ op: 'delete', path: path }])); }); }
function block(id, name) { unfriend(id, true); K.D().blocked[id] = clean(name).slice(0, 16); K.persist(); K.toast('Oyuncu engellendi'); redraw(); }
function report(kind, target, m) {
  if (now() - K.int(me.lastReportAt) < 10500) { K.toast('Biraz bekleyin'); return; }
  run(function () {
    var id = A.id(), d = { by: uid, kind: kind, target: target, clubId: club ? club.id : '', msgId: m && m.msg || '', text: clean(m && m.text).slice(0, TEXT_MAX), at: A.ts };
    var ops = [{ op: 'set', path: 'reports/' + id, data: d }, { op: 'update', path: profilePath(), data: { lastReportId: id, lastReportAt: A.ts } }];
    /* 3 ayrı oyuncu şikâyet edince mesaj herkeste gizlenir */
    if (kind === 'msg' && (m.flags || []).indexOf(uid) < 0 && (m.flags || []).length < 5) ops.push({ op: 'update', path: m.path, data: { flags: A.union(uid) } });
    return timed(A.batch(ops)).then(function () { me.lastReportAt = now(); K.toast('Şikâyetiniz iletildi'); });
  });
}
function deleteAccount() {
  run(function () {
    var mine = club ? timed(A.query(cp() + '/msgs', { where: ['uid', uid], limit: 400 })) : Promise.resolve([]);
    return mine.then(function (list) {
      return list.length ? timed(A.batch(list.map(function (m) { return { op: 'delete', path: cp() + '/msgs/' + m.id }; }))) : null;
    }).then(function () {
      return timed(A.query('square', { where: ['uid', uid], limit: 400 })).then(function (list) { return list.length ? timed(A.batch(list.map(function (m) { return { op: 'delete', path: 'square/' + m.id }; }))) : null; });
    }).then(function () {
      return timed(A.query('friends', { where: ['users', uid, 'array-contains'], limit: 100 })).then(function (list) { return list.length ? timed(A.batch(list.map(function (f) { return { op: 'delete', path: 'friends/' + f.id }; }))) : null; });
    }).then(function () {
      return Promise.all(Object.keys(L().requests).map(function (cid) { return timed(A.batch([{ op: 'delete', path: cp(cid) + '/requests/' + uid }])).catch(function () {}); }));
    }).then(leave).then(function () { return timed(A.batch([{ op: 'delete', path: profilePath() }, { op: 'delete', path: 'stats/' + uid }])); })
      .then(function () { return A.deleteUser().catch(function (e) { if (root.console) console.error(e); }); })
      .then(function () {
        var d = K.D(); d.club = { vDay: trDay() }; d.blocked = {}; K.persist();
        uid = null; me = null; data = {}; stop(); K.toast('Hesabınız ve verileriniz silindi'); K.close();
      });
  });
}
/* ---------------- Dostlar ----------------
   friends/{küçükKimlik_büyükKimlik}: iki kişinin ortak belgesi. sent/took: günlük can armağanı (UTC gün). */
function pair(o) { return 'friends/' + (uid < o ? uid + '_' + o : o + '_' + uid); }
function utcDay() { return Math.floor(now() / 86400000); }
function other(f) { return f.users[0] === uid ? f.users[1] : f.users[0]; }
function befriend(id, name) {
  if (id === uid) { K.toast('Bu sizsiniz'); return; }
  if (K.D().blocked[id]) { K.toast('Önce engeli kaldırın'); return; }
  run(function () {
    return timed(A.query('friends', { where: ['users', uid, 'array-contains'], limit: 100 })).then(function (list) {
      var f = list.filter(function (x) { return other(x) === id; })[0];
      if (f && f.ok) { K.toast('Zaten dostsunuz'); return; }
      if (f && f.from === uid) { K.toast('İsteğiniz yanıt bekliyor'); return; }
      if (f) return accept(f);
      if (list.length >= FRIENDS) { K.toast('En fazla ' + FRIENDS + ' dost'); return; }
      if (now() - K.int(me.lastFrAt) < 11000) { K.toast('Biraz bekleyin'); return; }
      var path = pair(id);
      return timed(A.batch([{ op: 'set', path: path, data: { users: [uid, id].sort(), from: uid, to: id, ok: false, at: A.ts, sent: {}, took: {} } },
        { op: 'update', path: profilePath(), data: { lastFrAt: A.ts, lastFrId: path.slice(8) } }])).then(function () { me.lastFrAt = now(); K.toast((name || 'Oyuncu') + ' için dostluk isteği gönderildi'); return loadTab('fr'); });
    });
  });
}
function accept(f) { return timed(A.batch([{ op: 'update', path: 'friends/' + f.id, data: { ok: true } }])).then(function () { K.toast('Artık dostsunuz'); return loadTab('fr'); }); }
function unfriend(id, quiet) {
  if (quiet) { A.batch([{ op: 'delete', path: pair(id) }]).catch(function () {}); if (data.fr) data.fr = data.fr.filter(function (f) { return other(f) !== id; }); return; }
  run(function () { return timed(A.batch([{ op: 'delete', path: pair(id) }])).then(function () { return loadTab('fr'); }); });
}
function byCode(code) {
  code = String(code || '').toUpperCase().replace(/[^A-Z0-9]/g, '');
  if (code.length !== 6) { K.toast('Kod 6 karakterdir'); return; }
  timed(A.query('profiles', { where: ['code', code], limit: 1 })).then(function (r) { if (r.length) befriend(r[0].id, r[0].name); else K.toast('Bu kodla oyuncu bulunamadı'); }, err);
}
function sendLife(f) {
  run(function () { var d = {}; d['sent.' + uid] = utcDay(); return timed(A.batch([{ op: 'update', path: 'friends/' + f.id, data: d }])).then(function () { f.sent = f.sent || {}; f.sent[uid] = utcDay(); K.toast('Can gönderildi'); }); });
}
function takeLife(f) {
  run(function () { var d = {}, n = K.int((f.sent || {})[other(f)]); d['took.' + uid] = n; return timed(A.batch([{ op: 'update', path: 'friends/' + f.id, data: d }])).then(function () { f.took = f.took || {}; f.took[uid] = n; K.ctx.life(1); K.persist(); K.toast('+1 can'); }); });
}
function friends(body) {
  var code = field('Dostunuzun kodu', 8);
  add(body, h('div', 'so-box so-code', h('small', '', 'Sizin dost kodunuz'), h('b', '', me.code || ''), h('div', 'so-compose', code, btn('Ekle', 'primary', function () { byCode(code.value); }))));
  if (!data.fr) { add(body, h('p', 'so-note', 'Yükleniyor…')); return; }
  var blocked = K.D().blocked, day = utcDay(), w = week(), pf = data.fp || {};
  var list = data.fr.filter(function (f) { return !blocked[other(f)] && pf[other(f)]; });
  list.filter(function (f) { return !f.ok && f.to === uid; }).forEach(function (f) {
    var p = pf[other(f)];
    add(body, h('div', 'so-row ready', K.emblem(p.emblem, 38), h('div', 'so-grow', h('b', '', p.name), h('small', '', 'Dost olmak istiyor')), btn('Kabul et', 'primary', function () { run(function () { return accept(f); }); }), btn('Ret', 'alt', function () { unfriend(other(f)); })));
  });
  var ok = list.filter(function (f) { return f.ok; }).sort(function (a, b) { return online(pf[other(b)]) - online(pf[other(a)]) || K.int(pf[other(b)].rank) - K.int(pf[other(a)].rank); });
  ok.forEach(function (f) {
    var o = other(f), p = pf[o], got = K.int((f.sent || {})[o]) > K.int((f.took || {})[uid]), gave = K.int((f.sent || {})[uid]) >= day;
    var who = h('button', 'so-friend', K.emblem(p.emblem, 38), h('span', 'so-grow', h('b', '', p.name), h('small', online(p) ? 'so-on' : '', online(p) ? 'Şimdi burada' : 'Bu hafta ' + (p.week === w ? K.int(p.wins) : 0) + ' galibiyet')));
    who.type = 'button'; who.addEventListener('click', function () { friendMenu(f, p); });
    add(body, h('div', 'so-row', who, got ? btn('Canı al', 'primary', function () { takeLife(f); }) : btn(gave ? 'Gönderildi' : 'Can gönder', 'alt', function () { sendLife(f); }, gave)));
  });
  list.filter(function (f) { return !f.ok && f.from === uid; }).forEach(function (f) { var p = pf[other(f)]; add(body, h('div', 'so-row', K.emblem(p.emblem, 38), h('div', 'so-grow', h('b', '', p.name), h('small', '', 'Yanıt bekleniyor')), btn('Geri al', 'alt', function () { unfriend(other(f)); }))); });
  if (!list.length) add(body, h('p', 'so-note', 'Henüz dostunuz yok. Sohbette bir ada dokunup “Dost olarak ekle” deyin ya da kodunuzu arkadaşınıza verin.'));
  else add(body, h('p', 'so-note', 'Dostlar her gün birbirine 1 can gönderebilir.'));
}
function friendMenu(f, p) {
  var o = other(f), box = h('div', 'so-col'), name = String(p.name || '').slice(0, 16);
  function item(text, cls, fn) { add(box, btn(text, cls + ' wide', function () { K.closeDialog(); fn(); })); }
  if (p.clubId && !club) item('Bölüğüne katıl', 'primary', function () { run(function () { return timed(A.get('clubs/' + p.clubId)).then(function (c) { if (!c) { K.toast('Bölük bulunamadı'); return; } if (K.int(c.count) >= MAX) { K.toast('Bölük dolu'); return; } return apply(c); }); }); });
  item('Dostluktan çıkar', 'alt', function () { unfriend(o); });
  item('Şikâyet et', 'alt', function () { report('user', o, { text: name }); });
  item('Engelle', 'warn', function () { block(o, name); });
  K.dialog(name, box, [['Kapat', 'alt']]);
}

/* ---------------- Bölük ödülleri (yerel oyun altını; gerçek değeri yoktur) ---------------- */
function give(c, b, n) { K.ctx.coins(c); if (b && n) K.ctx.booster(b, n); K.persist(); K.toast('+' + c + ' altın' + (b && n ? ' · +' + n + ' ' + BOOST[b] : '')); redraw(); }
function prizeText(c, b, n) { return c + ' altın' + (b && n ? ' + ' + n + ' ' + BOOST[b] : ''); }
function claimTier(i) {
  var l = roll(), w = week(), t = TIERS[i];
  if (!club || l.tiers.indexOf(i) >= 0 || club.week !== w || club.score < t[0] || member.week !== w || !member.wins) return;
  l.tiers.push(i); give(t[1], t[2], t[3]);
}
function ration() { var v = level(club.xp), kinds = ['shuffle', 'hammer', 'arrow', 'glove', 'rowblast', 'bomb']; return { c: 10 + 5 * v, b: v >= 3 ? kinds[K.today() % kinds.length] : '', n: v >= 7 ? 2 : 1 }; }
function claimRation() { var l = L(); if (!club || l.ration === K.today()) return; l.ration = K.today(); var r = ration(); give(r.c, r.b, r.n); }
function leaguePrize(place) { return LEAGUE[place - 1] || LEAGUE_REST; }
function claimLeague() { var l = L(), g = data.league; if (!g || l.leagueW === g.w) return; l.leagueW = g.w; data.league = null; var z = leaguePrize(g.place); give(z[0], 'orb', z[1]); }
/* geçen haftanın sırası: bu hafta henüz oynamamış bölüklerde rank, oynamışlarda prank */
function loadLeague() {
  var l = roll(), w = week() - 1;
  data.league = null;
  if (!l.prev || l.prev.w !== w || !l.prev.n || l.leagueW === w || !club || l.prev.c !== club.id) return Promise.resolve();
  var q = function (f) { return timed(A.query('clubs', { where: [f, w * WK + WK, '<'], order: [f, 'desc'], limit: 10 })).then(function (list) { return list.filter(function (c) { return c[f] > w * WK; }).map(function (c) { return [c.id, c[f]]; }); }); };
  return Promise.all([q('rank'), q('prank')]).then(function (r) {
    var all = r[0].concat(r[1]).sort(function (a, b) { return b[1] - a[1]; }), place = all.map(function (x) { return x[0]; }).indexOf(club.id) + 1;
    if (place >= 1 && place <= 10) data.league = { w: w, place: place };
  });
}

/* ---------------- Veri yükleme (yalnızca açılan sekme) ---------------- */
function loadTab(tab) {
  if (!uid || !me) return Promise.resolve();
  var w = week(), p;
  if (tab === 'mem' && club) p = Promise.all([timed(A.query(cp() + '/members', { limit: MAX })), isStaff() && !club.open ? timed(A.query(cp() + '/requests', { where: ['ok', false], limit: 20 })) : Promise.resolve([]), timed(A.get(cp()))])
    .then(function (r) { data.mem = r[0]; data.req = r[1]; if (r[2]) club = r[2]; });
  else if (tab === 'goal' && club) p = Promise.all([timed(A.get(cp())), timed(A.get(cp() + '/members/' + uid)), loadLeague()]).then(function (r) { if (r[0]) club = r[0]; if (r[1]) member = r[1]; });
  else if (tab === 'top') p = Promise.all([timed(A.query('profiles', { where: ['rank', w * WK, '>'], order: ['rank', 'desc'], limit: 30 })), timed(A.query('clubs', { where: ['rank', w * WK, '>'], order: ['rank', 'desc'], limit: 20 }))])
    .then(function (r) { data.players = r[0]; data.clubs = r[1]; });
  else if (tab === 'find') p = timed(A.query('clubs', { order: ['count', 'desc'], limit: 30 })).then(function (r) { data.find = r; });
  else if (tab === 'fr') p = timed(A.query('friends', { where: ['users', uid, 'array-contains'], limit: 100 })).then(function (list) {
    var pf = data.fp || {};
    return Promise.all(list.map(function (f) { var o = other(f); return timed(A.get('profiles/' + o)).then(function (x) { pf[o] = x; }, function () {}); })).then(function () { data.fr = list; data.fp = pf; });
  });
  else return Promise.resolve();
  return p.then(function () { redraw(); }, err);
}

/* ---------------- Ekranlar ---------------- */
function mine() { var v = K.view(); return v && v.club ? v : null; }
function redraw(fromData) {
  var v = mine();
  if (!v) return;
  /* yazı yazılırken yalnızca mesaj listesi güncellenir; klavye kapanmaz */
  if (v.list && v.tab === 'chat' && v.input && v.input.isConnected) { if (fromData || v.drawn === 'chat') { fillChat(v.list); return; } }
  K.draw();
}
function setTabs() {
  var v = mine(); if (!v) return;
  var tabs = club ? [['chat', 'Sohbet'], ['fr', 'Dostlar'], ['mem', 'Üyeler'], ['goal', 'Ödüller'], ['top', 'Sıra']] : [['find', 'Bölükler'], ['chat', 'Meydan'], ['fr', 'Dostlar'], ['new', 'Kur'], ['top', 'Sıra']];
  v.tabs = me ? tabs : [];
  if (me && !tabs.some(function (t) { return t[0] === v.tab; })) v.tab = tabs[0][0];
}
function toChat() { var v = mine(); if (!v) return; data = {}; setTabs(); v.tab = club ? 'chat' : 'find'; v.list = v.input = null; room = 'club'; if (club) listen(); else return loadTab('find'); }
function note(body, title, text, extra) { add(body, h('div', 'so-hero', K.emblem(0, 96), h('h3', '', title), h('p', '', text), extra)); }
function open() {
  var v = K.open('Bölük', [], render, { onClose: function () { stop(); typing(false); } });
  v.club = true; v.state = 'loading'; v.onTab = function (t) { v.editing = false; v.list = v.input = null; typing(false); if (t === 'chat') listen(); else { stop(); loadTab(t); } };
  v.up = function () { if (v.editing) { v.editing = false; K.draw(); return true; } if (v.el.classList.contains('typing')) { v.input.blur(); typing(false); return true; } return false; };
  K.draw();
  var injected = K.ctx.clubAdapter;
  (injected ? Promise.resolve(true) : config()).then(function (cfg) {
    if (mine() !== v) return;
    if (!cfg) { v.state = 'soon'; K.draw(); return; }
    if (!L().accepted) { v.state = 'rules'; K.draw(); return; }
    enter(v);
  });
}
function enter(v) {
  v.state = 'loading'; K.draw();
  connect().then(function (ok) {
    if (!ok) throw new Error('yok');
    return refresh();
  }).then(function () {
    if (mine() !== v) { stop(); return; }
    if (!L().requests) L().requests = {};
    room = 'club'; if (!club) v.tab = 'find'; v.state = 'ok'; setTabs(); K.draw();
    if (me) { if (club) listen(); else loadTab('find'); }
  }).catch(function (e) { if (root.console) console.error(e); if (mine() === v) { v.state = 'offline'; K.draw(); } });
}
var RULES = ['Saygılı olun: argo, küfür, hakaret, taciz ve ayrımcılık yasaktır.', 'Argo ve küfürde önce uyarı, sonra 10 dakika, 1 saat, 1 gün ve 7 gün yazma yasağı gelir.', 'Telefon, e-posta, adres, gerçek ad ve bağlantı paylaşmayın; bu mesajlar gönderilmez.', 'Siyaset, din tartışması ve reklam yapmayın.',
  'Kurallara uymayan mesajı ya da oyuncuyu şikâyet edin veya engelleyin. Üç şikâyet alan mesaj gizlenir.', 'Komutan ve çavuşlar mesaj silebilir, oyuncu çıkarabilir.'];
function rulesList() { return h('ol', 'so-rules', RULES.map(function (r) { return h('li', '', r); })); }
function render(body, tab, foot) {
  var v = K.view();
  if (!v.state || v.state === 'loading') { note(body, 'Bölük', 'Bağlanılıyor…'); return; }
  if (v.state === 'soon') { note(body, 'Bölükler yakında', 'Bölük kurma, sohbet ve sıralama çok yakında açılacak. Bu sırada görevler, koleksiyon ve etkinlikler sizi bekliyor.'); return; }
  if (v.state === 'offline') { note(body, 'Bağlantı yok', 'İnternet bağlantınızı kontrol edip yeniden deneyin. Oyun çevrim dışı da oynanır.', btn('Yeniden dene', 'primary', function () { enter(v); })); return; }
  if (v.state === 'rules') {
    add(body, h('div', 'so-box', h('h3', '', 'Topluluk kuralları'), rulesList(), h('p', 'so-note', 'Devam ederseniz sizin için adsız bir hesap açılır; takma adınız, ambleminiz, puanlarınız, dostlarınız ve mesajlarınız sunucuda saklanır. Meydan’daki mesajları bütün oyuncular görür. Bölük için 13 yaşından büyük olmalısınız.')));
    add(foot, btn('Kabul ediyorum', 'primary wide', function () { L().accepted = 1; K.persist(); enter(v); }));
    return;
  }
  if (!me || v.editing) { profileForm(body, foot); return; }
  if (tab === 'chat') chat(body, foot);
  else if (tab === 'fr') friends(body);
  else if (tab === 'mem') members(body, foot);
  else if (tab === 'goal') goal(body);
  else if (tab === 'top') top(body);
  else if (tab === 'find') find(body);
  else if (tab === 'new') createForm(body, foot);
}
function field(placeholder, max, value) {
  var i = h('input', 'so-input'); i.type = 'text'; i.maxLength = max; i.placeholder = placeholder; i.value = value || ''; i.autocomplete = 'off';
  i.addEventListener('focus', function () { setTimeout(function () { if (i.isConnected && i.scrollIntoView && !i.closest('.so-foot')) i.scrollIntoView({ block: 'center' }); }, 250); });
  return i;
}
function picker(selected, onPick) {
  var g = h('div', 'so-picker');
  K.EMBLEMS.forEach(function (e, i) {
    var b = h('button', 'so-pick' + (i === selected ? ' on' : ''), K.emblem(i, 46)); b.type = 'button'; b.setAttribute('aria-label', e[0]);
    b.addEventListener('click', function () { Array.prototype.forEach.call(g.children, function (x) { x.classList.remove('on'); }); b.classList.add('on'); onPick(i); });
    add(g, b);
  });
  return g;
}
function profileForm(body, foot) {
  var pick = me ? me.emblem : 0, name = field('Takma adınız', 16, me && me.name);
  add(body, h('div', 'so-box', h('h3', '', 'Takma adınız'), name, h('p', 'so-note', 'Gerçek adınızı yazmayın.'), h('h3', '', 'Ambleminiz'), picker(pick, function (i) { pick = i; })));
  if (me) add(body, [h('div', 'so-box', h('h3', '', 'Hesap'), btn('Engellenenler', 'alt wide', blockedList), btn('Topluluk kuralları', 'alt wide', function () { K.dialog('Topluluk kuralları', rulesList(), [['Kapat', 'alt']]); }),
    btn('Hesabımı ve verilerimi sil', 'warn wide', function () {
      K.dialog('Hesap silinsin mi?', h('p', '', 'Takma adınız, puanlarınız, bölük üyeliğiniz ve mesajlarınız silinir. Oyun ilerlemeniz telefonunuzda kalır.'), [['Vazgeç', 'alt'], ['Sil', 'warn', deleteAccount]]);
    }))]);
  add(foot, btn(me ? 'Kaydet' : 'Devam', 'primary wide', function () { saveProfile(name.value, pick); }));
}
function blockedList() {
  var b = K.D().blocked, keys = Object.keys(b);
  K.dialog('Engellenenler', h('div', 'so-scroll', keys.length ? keys.map(function (id) {
    var row = h('div', 'so-row', h('b', 'so-grow', b[id]), btn('Kaldır', 'alt', function () { delete b[id]; K.persist(); row.parentNode.removeChild(row); }));
    return row;
  }) : h('p', '', 'Engellediğiniz kimse yok.')), [['Kapat', 'alt']]);
}
function meRow() {
  return h('div', 'so-row', K.emblem(me.emblem, 44), h('div', 'so-grow', h('b', '', me.name), h('small', '', 'Bu hafta ' + (me.week === week() ? K.int(me.wins) : 0) + ' galibiyet')), btn('Profil', 'alt', function () { K.view().editing = true; K.draw(); }));
}
function clubRow(c, right) {
  return h('div', 'so-row', K.emblem(c.emblem, 46), h('div', 'so-grow', h('b', '', c.name), h('small', '', (c.desc ? c.desc + ' · ' : '') + K.int(c.count) + '/' + MAX + ' · ' + (c.open ? 'Herkese açık' : 'Onaylı'))), right);
}
function find(body) {
  add(body, meRow());
  var q = field('Bölük ara', 20, data.q), box = h('div');
  function fill() {
    box.textContent = '';
    if (!data.find) { add(box, h('p', 'so-note', 'Yükleniyor…')); return; }
    var f = lower(q.value.trim()), list = data.find.filter(function (c) { return !f || lower(c.name).indexOf(f) >= 0; });
    if (!list.length) add(box, h('p', 'so-note', f ? 'Bu adda bölük bulunamadı.' : won() < KURMA ? 'Henüz bölük yok. ' + KURMA + ' bölüm kazanan bölük kurabilir.' : 'Henüz bölük yok. İlkini siz kurun.'));
    list.forEach(function (c) { add(box, clubRow(c, btn(c.open ? 'Katıl' : 'İste', 'primary', function () { run(function () { return apply(c); }); }, K.int(c.count) >= MAX))); });
  }
  q.addEventListener('input', function () { data.q = q.value; fill(); });
  q.addEventListener('keydown', function (e) {
    /* tam adla arama: ilk 30 dışındaki bölükler için */
    if (e.key !== 'Enter' || !q.value.trim()) return;
    q.blur();
    timed(A.query('clubs', { where: ['name', clean(q.value)], limit: 10 })).then(function (r) { if (r.length) { data.find = r.concat((data.find || []).filter(function (c) { return !r.some(function (x) { return x.id === c.id; }); })); fill(); } }, err);
  });
  add(body, [q, box]); fill();
}
function createForm(body, foot) {
  if (won() < KURMA) {
    note(body, 'Bölük kurma kilitli', 'Bölük kurmak için ' + KURMA + ' bölüm kazanmanız gerekir. Şu ana kadar: ' + won() + ' / ' + KURMA + '. O zamana dek bir bölüğe katılabilirsiniz.', btn('Bölüklere bak', 'primary', function () { K.view().tab = 'find'; loadTab('find'); K.draw(); }));
    return;
  }
  var pick = 0, openJoin = true, name = field('Bölük adı', 20), desc = field('Kısa açıklama (isteğe bağlı)', 80);
  var mode = btn('Herkese açık', 'alt wide', function (b) { openJoin = !openJoin; b.textContent = openJoin ? 'Herkese açık' : 'Onay gerekli'; });
  add(body, h('div', 'so-box', h('h3', '', 'Yeni bölük'), name, desc, mode, h('h3', '', 'Bölük amblemi'), picker(0, function (i) { pick = i; })));
  add(foot, btn('Bölüğü kur', 'primary wide', function () { createClub(name.value, desc.value, pick, openJoin); }));
}
function fillChat(list) {
  var blocked = K.D().blocked, atEnd = !list.lastChild || list.scrollHeight - list.scrollTop - list.clientHeight < 60, l = day();
  list.textContent = '';
  var shown = msgs.filter(function (m) { return !blocked[m.uid] && (m.uid === uid || (m.flags || []).length < 3); });
  if (!shown.length) add(list, h('p', 'so-note', 'Henüz mesaj yok. İlk selamı siz verin.'));
  shown.forEach(function (m) {
    var own = m.uid === uid, content;
    if (m.type === 'life') {
      var n = (m.donors || []).length, gave = (m.donors || []).indexOf(uid) >= 0;
      content = [h('span', '', 'Can istiyor · ' + Math.min(n, DONORS) + '/' + DONORS), !own && !gave && n < DONORS ? btn('Can gönder', 'primary', function () { donate(m); }) : null];
    } else if (m.type === 'gift') {
      content = [h('span', '', 'Bir mekânın onarımını tamamladı. Bölüğe armağanı var.'), !own && l.seen.indexOf(m.id) < 0 && K.int(l.gifted) < 5 ? btn('Armağanı al', 'primary', function () { takeGift(m); }) : null];
    } else content = h('span', '', String(m.text || '').slice(0, TEXT_MAX));
    var who = h('button', 'so-who', String(m.name || '').slice(0, 16)); who.type = 'button';
    who.addEventListener('click', function () { msgMenu(m); });
    var bubble = h('div', 'so-msg' + (own ? ' own' : ''), own ? null : K.emblem(m.emblem, 32), h('div', 'so-bubble', who, content));
    add(list, bubble);
  });
  if (atEnd) list.scrollTop = list.scrollHeight;
}
function msgMenu(m) {
  var path = mpath() + '/' + m.id, own = m.uid === uid, name = String(m.name || '').slice(0, 16), acts = [];
  var box = h('div', 'so-col');
  if (m.type === 'text') add(box, h('p', 'so-quote', String(m.text || '').slice(0, TEXT_MAX)));
  function item(text, cls, fn) { add(box, btn(text, cls + ' wide', function () { K.closeDialog(); fn(); })); }
  if (!own) {
    item('Dost olarak ekle', 'primary', function () { befriend(m.uid, name); });
    item('Mesajı şikâyet et', 'alt', function () { report('msg', m.uid, { msg: m.id, text: m.text, flags: m.flags, path: path }); });
    item('Oyuncuyu şikâyet et', 'alt', function () { report('user', m.uid, { text: name }); });
    item('Oyuncuyu engelle', 'alt', function () { block(m.uid, name); });
  }
  if (own || (!square() && isStaff())) item('Mesajı sil', 'warn', function () { delMsg(m); });
  acts.push(['Kapat', 'alt']);
  K.dialog(name, box, acts);
}
/* klavye açıkken sohbet ekranın üst bölümüne sığar */
function typing(on) {
  var v = K.view();
  if (!v || !v.el) return;
  v.el.classList.toggle('typing', !!on);
  var vv = root.visualViewport, full = root.innerHeight;
  if (!on) { v.el.style.height = ''; return; }
  var fit = function () {
    if (!v.el.classList.contains('typing')) return;
    v.el.style.height = Math.round(vv && vv.height < full * .8 ? vv.height : full * .56) + 'px';
    if (v.list) v.list.scrollTop = v.list.scrollHeight;
  };
  fit(); setTimeout(fit, 350);
}
function chat(body, foot) {
  var v = K.view(), list = h('div', 'so-chat'), input = field('Mesaj yazın', TEXT_MAX, draft);
  v.list = list; v.input = input;
  input.enterKeyHint = 'send';
  input.addEventListener('input', function () { draft = input.value; });
  input.addEventListener('focus', function () { typing(true); });
  input.addEventListener('blur', function () { setTimeout(function () { if (document.activeElement !== input) typing(false); }, 200); });
  input.addEventListener('keydown', function (e) { if (e.key === 'Enter') { e.preventDefault(); send(input.value); } });
  if (club) {
    add(body, h('div', 'so-seg so-rooms', [['club', club.name], ['sq', 'Meydan']].map(function (x) { return btn(x[1], 'so-tab' + ((square() ? 'sq' : 'club') === x[0] ? ' on' : ''), function () { if (room === x[0]) return; room = x[0]; stop(); v.list = v.input = null; K.draw(); listen(); }); })));
    list.classList.add('seg');
  }
  if (mutedMs() > 0) input.placeholder = 'Yazma hakkı ' + span(mutedMs()) + ' sonra açılır';
  add(body, list);
  var sendB = btn('Gönder', 'primary', function () { send(input.value); });
  /* düğmeye basınca klavye kapanmasın */
  sendB.addEventListener('pointerdown', function (e) { e.preventDefault(); });
  var life = btn('', 'alt so-life', askLife); life.appendChild(K.img('i_heart')); life.setAttribute('aria-label', 'Can iste');
  add(foot, h('div', 'so-compose', square() ? null : life, input, sendB));
  fillChat(list);
  setTimeout(function () { list.scrollTop = list.scrollHeight; }, 0);
}
function members(body, foot) {
  add(body, [clubRow(club, null), meRow()]);
  if (!data.mem) { add(body, h('p', 'so-note', 'Yükleniyor…')); return; }
  (data.req || []).forEach(function (r) {
    add(body, h('div', 'so-row', K.emblem(r.emblem, 38), h('div', 'so-grow', h('b', '', r.name), h('small', '', 'Katılmak istiyor')),
      btn('Onayla', 'primary', function () { run(function () { return timed(A.batch([{ op: 'update', path: cp() + '/requests/' + r.id, data: { ok: true } }])).then(function () { K.toast('Onaylandı'); return loadTab('mem'); }); }); }),
      btn('Ret', 'alt', function () { run(function () { return timed(A.batch([{ op: 'delete', path: cp() + '/requests/' + r.id }])).then(function () { return loadTab('mem'); }); }); })));
  });
  var w = week(), blocked = K.D().blocked;
  data.mem.slice().sort(function (a, b) { return (b.week === w ? b.wins : 0) - (a.week === w ? a.wins : 0); }).forEach(function (m, i) {
    var name = blocked[m.id] ? 'Engellenen oyuncu' : String(m.name || '').slice(0, 16);
    var row = h('button', 'so-row so-tap' + (m.id === uid ? ' own' : ''), h('em', '', i + 1), K.emblem(blocked[m.id] ? 0 : m.emblem, 38), h('span', 'so-grow', h('b', '', name), h('small', '', ROLES[m.role] || ROLES.member)), h('strong', '', (m.week === w ? K.int(m.wins) : 0)));
    row.type = 'button';
    row.addEventListener('click', function () { if (m.id !== uid) memberMenu(m); });
    add(body, row);
  });
  add(foot, btn('Bölükten ayrıl', 'alt wide', function () {
    K.dialog('Bölükten ayrılınsın mı?', h('p', '', member.role === 'owner' && club.count > 1 ? 'Komutanlık bir çavuşa ya da en eski ere geçer.' : 'Dilediğiniz zaman başka bir bölüğe katılabilirsiniz.'),
      [['Vazgeç', 'alt'], ['Ayrıl', 'warn', function () { run(function () { return leave().then(function () { return toChat(); }); }); }]]);
  }));
}
function memberMenu(m) {
  var box = h('div', 'so-col'), name = String(m.name || '').slice(0, 16), blocked = K.D().blocked[m.id];
  function item(text, cls, fn) { add(box, btn(text, cls + ' wide', function () { K.closeDialog(); fn(); })); }
  if (member.role === 'owner') {
    item(m.role === 'elder' ? 'Er yap' : 'Çavuş yap', 'alt', function () { setRole(m.id, m.role === 'elder' ? 'member' : 'elder'); });
    item('Komutanlığı devret', 'alt', function () { K.dialog('Komutanlık devredilsin mi?', h('p', '', name), [['Vazgeç', 'alt'], ['Devret', 'warn', function () { run(function () { return transfer(m.id).then(function () { return loadTab('mem'); }); }); }]]); });
  }
  if (member.role === 'owner' || (member.role === 'elder' && m.role === 'member')) item('Bölükten çıkar', 'warn', function () { kick(m.id); });
  item('Dost olarak ekle', 'primary', function () { befriend(m.id, name); });
  item('Şikâyet et', 'alt', function () { report('user', m.id, { text: name }); });
  item(blocked ? 'Engeli kaldır' : 'Engelle', 'alt', function () { if (blocked) { delete K.D().blocked[m.id]; K.persist(); K.draw(); } else block(m.id, name); });
  K.dialog(blocked ? 'Engellenen oyuncu' : name, box, [['Kapat', 'alt']]);
}
function goal(body) {
  var l = roll(), w = week(), score = club.week === w ? K.int(club.score) : 0, mineW = member.week === w ? K.int(member.wins) : 0, v = level(club.xp), next = LEVELS[v], r = ration();
  if (data.league) { var z = leaguePrize(data.league.place); add(body, h('div', 'so-hero ready', h('h3', '', 'Bölük Ligi: geçen hafta ' + data.league.place + '. olduk!'), h('p', '', 'Ödülünüz: ' + prizeText(z[0], 'orb', z[1])), btn('Lig ödülünü al', 'primary', claimLeague))); }
  add(body, h('div', 'so-banner', K.emblem(club.emblem, 60), h('div', 'so-grow', h('h3', '', club.name + ' · Seviye ' + v), next ? K.bar(K.int(club.xp) - LEVELS[v - 1], next - LEVELS[v - 1]) : null,
    h('small', '', next ? 'Seviye ' + (v + 1) + ' için ' + (next - K.int(club.xp)) + ' galibiyet' : 'En yüksek seviye'), h('small', '', 'Bölük desteği: kazandığınız her bölümde +' + 2 * v + ' altın'))));
  add(body, h('div', 'so-row', K.img('i_chest', 'so-mini'), h('div', 'so-grow', h('b', '', 'Günlük istihkak'), h('small', '', prizeText(r.c, r.b, r.n))), l.ration === K.today() ? h('span', 'so-done', '\u2713') : btn('İstihkakı al', 'primary', claimRation)));
  add(body, [h('div', 'ar-title', h('h3', 'so-grow', 'Haftalık sandıklar'), h('small', '', score + ' galibiyet · siz ' + mineW))]);
  TIERS.map(function (t, i) { return [t, i, l.tiers.indexOf(i) >= 0]; }).sort(function (a, b) { var f = function (x) { return x[2] ? 2 : score >= x[0][0] && mineW ? 0 : 1; }; return f(a) - f(b) || a[1] - b[1]; }).forEach(function (x) {
    var t = x[0], i = x[1], ready = score >= t[0] && mineW > 0;
    add(body, h('div', 'so-row' + (ready && !x[2] ? ' ready' : ''), K.img(x[2] ? 'i_chestopen' : 'i_chest', 'so-mini'), h('div', 'so-grow', h('b', '', prizeText(t[1], t[2], t[3])), K.bar(Math.min(score, t[0]), t[0]), h('small', '', Math.min(score, t[0]) + ' / ' + t[0] + ' galibiyet')),
      x[2] ? h('span', 'so-done', '\u2713') : btn('Al', 'primary', function () { claimTier(i); }, !ready)));
  });
  add(body, h('p', 'so-note', (mineW ? '' : 'Sandıklar için bu hafta en az bir bölüm kazanın. ') + 'Hafta sonunda ligde ilk 10 bölük ayrıca ödül alır: 1. ' + prizeText(300, 'orb', 3) + '.'));
}
function top(body) {
  if (!data.players) { add(body, h('p', 'so-note', 'Yükleniyor…')); return; }
  var blocked = K.D().blocked, v = K.view();
  add(body, h('div', 'so-seg', [['players', 'Oyuncular'], ['clubs', 'Bölükler']].map(function (s) { return btn(s[1], 'so-tab' + ((v.seg || 'players') === s[0] ? ' on' : ''), function () { v.seg = s[0]; K.draw(); }); })));
  var clubs = v.seg === 'clubs', list = (clubs ? data.clubs : data.players).filter(function (p) { return !blocked[p.id] && K.int(clubs ? p.score : p.wins) > 0; });
  if (!list.length) add(body, h('p', 'so-note', 'Bu hafta henüz puan yok.'));
  list.forEach(function (p, i) {
    add(body, h('div', 'so-row' + (p.id === (clubs ? me.clubId : uid) ? ' own' : ''), h('em', '', i + 1), K.emblem(p.emblem, 38), h('div', 'so-grow', h('b', '', String(p.name || '').slice(0, 20))), h('strong', '', K.int(clubs ? p.score : p.wins))));
  });
  add(body, h('p', 'so-note', 'Sıralama her pazartesi sıfırlanır.'));
}

Social._club = {
  init: function () { var l = L(); if (!l.requests) l.requests = {}; A = null; uid = null; me = null; club = null; member = null; data = {}; lastSend = 0; draft = ''; room = 'club'; bits = []; swept = 0; stop(); clearTimeout(winT); clearTimeout(giftT); },
  open: open, visit: visit, win: win, gift: gift,
  /* yalnızca testler için salt okunur yardımcılar */
  filter: { profane: profane, problem: problem }, level: level, TIERS: TIERS
};
Social.visit = visit;
})(window);
