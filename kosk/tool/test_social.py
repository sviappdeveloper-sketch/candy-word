#!/usr/bin/env python3
"""Bölük / görev / koleksiyon / etkinlik testi (Playwright). Kullanım: python3 tool/test_social.py [ekran_görüntüsü_klasörü]
Bellek içi bağdaştırıcı yalnızca buradadır; güvenlik kurallarını SINAMAZ (bkz. test_rules.js)."""
import datetime as dt
import os, sys, tempfile
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = 'file://' + ROOT + '/app/src/main/assets/'
SHOTS = sys.argv[1] if len(sys.argv) > 1 else None
results = []

PAGE = """<!doctype html><html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<base href="%s"><link rel="stylesheet" href="css/ui.css"><link rel="stylesheet" href="css/social.css"></head>
<body><div id="app"><div id="toast"></div></div><script src="js/events.js"></script><script src="js/club.js"></script><script src="js/army.js"></script><script>
var T = {now: 0, store: {}, listeners: [], seq: 0, users: {}};
function clone(o) { return o === undefined ? null : JSON.parse(JSON.stringify(o)); }
function adapter(uid) {
  function resolve(old, v) {
    if (v && v.__ts) return T.now;
    if (v && v.__inc !== undefined) return (old || 0) + v.__inc;
    if (v && v.__union !== undefined) return (old || []).concat((old || []).indexOf(v.__union) < 0 ? [v.__union] : []);
    return v;
  }
  function query(path, o) {
    var out = [];
    Object.keys(T.store).forEach(function (k) {
      if (k.indexOf(path + '/') !== 0 || k.slice(path.length + 1).indexOf('/') >= 0) return;
      var d = clone(T.store[k]); d.id = k.split('/').pop();
      var w = o.where, x = w && d[w[0]]; if (!w || (w[2] === 'array-contains' ? (x || []).indexOf(w[1]) >= 0 : w[2] === '>' ? x > w[1] : w[2] === '<' ? x < w[1] : x === w[1])) out.push(d);
    });
    if (o.order) out.sort(function (a, b) { var x = a[o.order[0]], y = b[o.order[0]]; return (x > y ? 1 : x < y ? -1 : 0) * (o.order[1] === 'desc' ? -1 : 1); });
    return out.slice(0, o.limit || 30);
  }
  return {
    ts: {__ts: 1}, date: function (ms) { return ms; }, inc: function (n) { return {__inc: n}; }, union: function (x) { return {__union: x}; },
    id: function () { return 'id' + (++T.seq); },
    connect: function () { return Promise.resolve(uid); },
    get: function (p) { var d = clone(T.store[p]); if (d) d.id = p.split('/').pop(); return Promise.resolve(d); },
    query: function (p, o) { return Promise.resolve(query(p, o)); },
    listen: function (p, o, cb) { var l = {f: function () { cb(query(p, o)); }}; T.listeners.push(l); l.f(); return function () { T.listeners = T.listeners.filter(function (x) { return x !== l; }); }; },
    batch: function (ops) {
      for (var i = 0; i < ops.length; i++) if (ops[i].op === 'update' && !T.store[ops[i].path]) return Promise.reject(new Error('yok ' + ops[i].path));
      ops.forEach(function (o) {
        if (o.op === 'delete') { delete T.store[o.path]; return; }
        var d = o.op === 'set' ? {} : T.store[o.path];
        for (var k in o.data) { if (k.indexOf('.') > 0) { var q = k.split('.'); d[q[0]] = d[q[0]] || {}; d[q[0]][q[1]] = o.data[k]; } else d[k] = resolve(d[k], o.data[k]); }
        T.store[o.path] = d;
      });
      T.listeners.slice().forEach(function (l) { l.f(); });
      return Promise.resolve();
    },
    deleteUser: function () { T.deleted = uid; return Promise.resolve(); }
  };
}
/* oyuncu değiştir: her oyuncunun ayrı kaydı, ortak sunucu */
function use(uid, mock) {
  var u = T.users[uid] = T.users[uid] || {save: {level: 12, tasks: 2, coins: 300}, coins: 0, lives: 0, boosts: 0, toasts: []};
  T.u = u; Social.back(); Social.back(); Social.back();
  var c = {save: u.save, persist: function () { u.json = JSON.stringify(u.save); }, coins: function (n) { u.coins += n; }, life: function (n) { u.lives += n; },
    booster: function (k, n) { u.boosts += n; }, toast: function (t) { u.toasts.push(t); var e = document.getElementById('toast'); e.textContent = t; }, goHome: function () { u.home = 1; },
    now: function () { return T.now; }, random: (function () { var a = 7; return function () { a = (a * 16807) %% 2147483647; return a / 2147483647; }; })(),
    clubAdapter: mock ? adapter(uid) : undefined};
  Social.init(c); Army.init(c);
}
function W(o) { o = o || {}; return {level: 12, hard: o.hard || 0, movesLeft: o.moves === undefined ? 6 : o.moves, coins: 40, stats: {colors: [70, 70, 70, 70, 70, 0], specials: {arrow: 5, prop: 5, bomb: 3, orb: 1}, combos: 2, blocks: {crate: 25}, maxCascade: 5}}; }
function open(k) { Social.homeButtons().filter(function (b) { return b.key === k; })[0].open(); }
</script></body></html>""" % ASSETS


def check(name, cond, info=''):
    results.append(bool(cond))
    print(('GEÇTİ ' if cond else 'KALDI ') + name + ('' if cond else '  ' + str(info)))


def ms(y, m, d, h=12):
    return int(dt.datetime(y, m, d, h, tzinfo=dt.timezone.utc).timestamp() * 1000)


def main():
    tmp = tempfile.mkdtemp()
    path = os.path.join(tmp, 'harness.html')
    open(path, 'w').write(PAGE)
    with sync_playwright() as p:
        br = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--allow-file-access-from-files'])
        pg = br.new_page(viewport={'width': 390, 'height': 844}, timezone_id='Europe/Istanbul', has_touch=True)
        errors, loaded = [], []
        pg.on('pageerror', lambda e: errors.append(str(e)))
        pg.on('console', lambda m: m.type == 'error' and 'ERR_FILE_NOT_FOUND' not in m.text and errors.append(m.text))
        pg.on('request', lambda r: loaded.append(r.url))
        pg.goto('file://' + path)
        J = pg.evaluate

        def at(*a):
            J('t => { T.now = t }', ms(*a))

        def shot(name):
            if SHOTS:
                pg.wait_for_timeout(450)
                J("document.getElementById('toast').classList.remove('on')")
                pg.screenshot(path=os.path.join(SHOTS, name + '.png'))

        def click(text, nth=0):
            pg.locator('.so button:visible', has_text=text).nth(nth).click()
            pg.wait_for_timeout(60)

        def small_targets():
            return J("""[...document.querySelectorAll('.so button, .so input')].filter(b => { var r = b.getBoundingClientRect(); return r.width && (r.height < 43.5 || r.width < 43.5) && !b.classList.contains('so-who') && !b.classList.contains('so-item') }).map(b => b.className + ' ' + b.textContent + ' ' + b.getBoundingClientRect().width + 'x' + b.getBoundingClientRect().height)""")

        def overflow():
            return J("""(() => { var b = document.querySelector('.so-body'); return b ? b.scrollWidth - b.clientWidth : 0 })()""")

        # ---- günlük görevler (Perşembe 24 Aralık 2026) ----
        at(2026, 12, 24)
        J("use('a')")
        b = J('Social.homeButtons().map(x => [x.label, x.badge])')
        check('üç sosyal düğme + atölye', [x[0] for x in b] == ['Bölük', 'Görevler', 'Koleksiyon'] and J('Army.homeButton().label') == 'Orduya Hazırlık', b)
        t1 = J('JSON.stringify(T.u.save.social.daily.tasks)')
        check('günde 3 görev', J('T.u.save.social.daily.tasks.length') == 3)
        J('for (var i = 0; i < 3; i++) Social.onWin(W())')
        check('galibiyetlerle görevler dolar', J("Social.homeButtons()[1].badge") != '')
        J("open('quests')")
        shot('gorevler')
        J('(() => { var q = T.u.save.social.daily.tasks; T._p = q.map(t => t.p); q[0].p = 0; q[1].done = true; q[2].p = 9999; })()'); J("Social.close && Social.close()"); J("open('quests')")
        sira = J("[...document.querySelectorAll('.so-body .so-row')].map(r => r.querySelector('.so-claim:not([disabled])') ? 'al' : r.querySelector('.so-done') ? 'alindi' : 'suruyor')")
        check('alınabilecek görev en üstte, alınmış en altta', sira == ['al', 'suruyor', 'alindi'], sira)
        J('(() => { var q = T.u.save.social.daily.tasks; q.forEach((t, i) => { t.p = T._p[i]; }); q[1].done = false; })()'); J("Social.close && Social.close()"); J("open('quests')")
        check('sandık görevler alınmadan kapalı', pg.locator('.so-hero .so-btn').is_disabled())
        for i in range(3):
            pg.locator('.so-claim:not([disabled])').first.click()
        click('Sandığı aç')
        coins = J('T.u.coins')
        check('günlük toplam 50 altın (+tekrar eser) ve 1 güçlendirici', coins in (50, 60) and J('T.u.boosts') == 1, (coins, J('T.u.boosts')))
        check('44px dokunma alanları (görevler)', not small_targets(), small_targets())
        click('Başarım')
        check('20 başarım', pg.locator('.so-body .so-row').count() == 20)
        pg.locator('.so-claim:not([disabled])').first.click()
        check('başarım ödülü alınır', J('T.u.coins') == coins + 10, J('T.u.coins'))
        shot('basarim')
        check('geri tuşu paneli kapatır', J('Social.back()') is True and pg.locator('.so').count() == 0 and J('Social.back()') is False)

        # ---- gün değişimi ve geri alınan saat ----
        at(2026, 12, 25)
        J('Social.homeButtons()')
        check('yeni günde görevler yenilenir', J('T.u.save.social.daily.bonus') is False and J('JSON.stringify(T.u.save.social.daily.tasks)') != t1)
        J('for (var i = 0; i < 3; i++) Social.onWin(W())')
        J("open('quests')")
        for i in range(3):
            pg.locator('.so-claim:not([disabled])').first.click()
        click('Sandığı aç')
        c2 = J('T.u.coins')
        J('Social.back()')
        at(2026, 12, 24)
        J('Social.homeButtons()')
        check('saat geri alınınca ödül yenilenmez', J('T.u.save.social.daily.bonus') is True and J('T.u.coins') == c2)
        at(2027, 6, 1)
        J('Social.homeButtons()')
        at(2026, 12, 26)
        J('Social.homeButtons()')
        check('30 günden büyük geri dönüş saat düzeltmesi sayılır', J('T.u.save.social.daily.bonus') is False)

        # ---- hafta sonu regatası ----
        at(2026, 12, 24)
        J("use('b')")
        J('Social.onWin(W())')
        check('perşembe regata yok', not J('T.u.save.social.regatta'))
        J("open('quests')")
        click('Regata')
        check('hafta içi regata bilgisi', 'Cuma günü başlar' in pg.locator('.so').inner_text())
        J('Social.back()')
        at(2026, 12, 25, 1)
        J('for (var i = 0; i < 4; i++) Social.onWin(W({hard: i == 0 ? 1 : 0}))')
        pts = J('T.u.save.social.regatta.pts')
        check('cuma puan: 23 + 3x13', pts == 62, pts)
        at(2026, 12, 27, 20)
        J('Social.onWin(W())')
        check('pazar aynı etkinlik', J('T.u.save.social.regatta.pts') == 75)
        J("open('quests')")
        click('Regata')
        shot('regata')
        check('8 basamak', pg.locator('.so-step').count() == 8)
        pg.locator('.so-claim:not([disabled])').first.click()
        check('basamak ödülü', J('T.u.coins') >= 10)
        J('Social.back()')
        before = J('T.u.coins + T.u.boosts * 1000')
        at(2026, 12, 28)
        J('Social.homeButtons()')
        check('pazartesi: alınmayan ödüller verilir, etkinlik kapanır', J('T.u.coins + T.u.boosts * 1000') > before and not J('T.u.save.social.regatta'))

        # ---- ay değişimi ----
        check('defter sayfaları', J('T.u.save.social.book.n') == 7, J('T.u.save.social.book.n'))
        before = J('T.u.coins')
        at(2027, 1, 2)
        J('Social.homeButtons()')
        check('yeni ayda defter sıfırlanır, bekleyenler eklenir', J('T.u.save.social.book.n') == 0 and J('T.u.coins') > before)
        J('for (var i = 0; i < 40; i++) Social.onWin(W({hard: 1}))')
        check('defter 30 ile sınırlı', J('T.u.save.social.book.n') == 30)
        J("open('quests')")
        click('Defter')
        shot('defter')
        click('Hepsini al')
        check('30 ödül alındı', J('Object.keys(T.u.save.social.book.claimed).length') == 30)
        J('Social.back()')

        # ---- koleksiyon ----
        J("open('album')")
        check('40 eser 8 takım', pg.locator('.so-item').count() == 40 and pg.locator('.so-set').count() == 8 and J('Social._data.CARDS.length') == 40)
        shot('koleksiyon')
        check('yatay taşma yok', overflow() <= 0, overflow())
        J('Social.back()')
        J('for (var i = 0; i < 40; i++) T.u.save.social.cards[i] = 1')
        J("open('album')")
        shot('koleksiyon_dolu')
        c = J('T.u.coins')
        click('Takım ödülü')
        check('takım ödülü bir kez', J('T.u.coins') == c + 60 and pg.locator('.so button', has_text='Takım ödülü').count() == 7)
        pg.locator('.so-item').nth(12).click()
        shot('eser')
        check('geri tuşu önce pencereyi kapatır', J('Social.back()') is True and pg.locator('.so').count() == 1 and pg.locator('.so-veil').count() == 0)
        J('Social.back()')

        # ---- bozuk kayıt ----
        J("T.users.x = {save: {social: {daily: {day: 'z'}, regatta: 5, book: 'q', stats: null, cards: []}}, coins: 0, lives: 0, boosts: 0, toasts: []}; use('x')")
        J('Social.onWin({}); Social.onWin(); Social.onTask(); Social.onLose()')
        check('bozuk/eksik kayıtla çökmez', J('Social.homeButtons().length') == 3)

        # ---- Orduya Hazırlık ----
        J("T.users.w = {save: {level: 3, tasks: 22}, coins: 0, lives: 0, boosts: 0, toasts: []}; use('w')")
        g = J('Army.onWin(W())')
        total = sum(g.values())
        check('galibiyet 6-12 malzeme verir', 6 <= total <= 12 and min(g.values()) >= 1, g)
        check('zor bölüm iki kat', J('Object.values(Army.onWin(W({hard: 1}))).reduce((a, b) => a + b)') >= 12)
        J('Army.onLose({level: 3})')
        check('kayıp malzeme vermez', J('Object.values(T.u.save.army.m).reduce((a, b) => a + b)') <= 36)
        check('5. bölümden önce kilitli', J('Army.homeButton().locked') is True)
        J('Army.homeButton().open()')
        check('kilit sayfası', 'henüz kapalı' in pg.locator('.so').inner_text())
        check('geri tuşu (Army)', J('Army.back()') is True and pg.locator('.so').count() == 0 and J('Army.back()') is False)
        J("T.u.save.level = 12; for (var k in T.u.save.army.m) T.u.save.army.m[k] = 8")
        J("T.said = []; window.Dialog = {play: function (l, done) { T.said.push(l); done(); }}; Army.homeButton().open(); Social.back(); Army.homeButton().open(); Social.back()")
        said = J('T.said')
        check('yeni sevkiyat konuşması bir kez: Muaz getirir, Salih onaylar', len(said) == 1 and [x['who'] for x in said[0]] == ['muaz', 'salih'], said)
        J('delete window.Dialog')
        J('Army.homeButton().open()')
        check('Dialog yoksa düz konuşma', 'Er Muaz' in pg.locator('.so').inner_text())
        check('eksik malzemede düğme kapalı', pg.locator('.ar-item .so-btn[disabled]').count() >= 1)
        J("for (var k in T.u.save.army.m) T.u.save.army.m[k] = 200; Social.back(); Army.homeButton().open()")
        shot('atolye')
        check('üretilebilir rozet', J('Army.homeButton().badge') == '3')
        before = J('JSON.stringify(T.u.save.army.m)')
        pg.locator('.ar-item .so-btn').first.click()
        pg.click('.ar-anvil')
        click('Vazgeç')
        check('yarıda bırakınca malzeme harcanmaz', J('JSON.stringify(T.u.save.army.m)') == before)
        for n in range(3):
            pg.locator('.ar-item .so-btn').first.click()
            for i in range(3):
                pg.click('.ar-anvil')
                if n == 0 and i == 1:
                    shot('dovme')
            pg.wait_for_timeout(650)
        shot('sevkiyat')
        check('sevkiyat tamamlanır', J('T.u.save.army.done') == 1 and J('T.u.coins') == 50 and J('T.u.boosts') == 1 and pg.locator('.so-card .ar-road').count() == 1, J('[T.u.save.army, T.u.coins, T.u.boosts]'))
        click('Devam')
        check('sıradaki sevkiyat', 'Sevkiyat 2' in pg.locator('.so').inner_text())
        check('44px (atölye)', not small_targets(), small_targets())
        J('Social.back()')
        long = J('''(() => { var out = []; window.Dialog = {play: function (l) { out = out.concat(l); }}; for (var d = 1; d < 30; d++) { T.u.save.army.done = d; T.u.save.army.ranked = 7; T.u.save.army.told = 0; Army.homeButton().open(); Social.back(); } delete window.Dialog; T.u.save.army.done = 1;
          return {n: out.length, bad: out.filter(x => x.text.length > 90 || !/^(salih|muaz)$/.test(x.who) || !/^(idle|happy|worry|smile|grin|laugh|wink|surprised|shocked|scared|sad|shy|angry|stern|think|doubt|proud|sleepy|relief|talk|explain|ooh|aside|eyeroll|smirk|dream|cringe)$/.test(x.mood) || x.text.includes('{')).map(x => x.text)}; })()''')
        check('konuşma satırları biçimi ve uzunluğu', long['n'] >= 58 and not long['bad'], long)
        r = J('''(() => { var D = Army._data; return {orders: D.ORDERS.length, items: Object.keys(D.ITEMS).length,
          bad: D.ORDERS.filter(o => o[1].split(' ').some(k => !D.ITEMS[k]) || o[1].split(' ').length < 3 || o[1].split(' ').length > 4).length,
          ranks: [0, 2, 5, 8, 12, 16, 20, 25, 99].map(n => D.RANKS[D.rankIndex(n)][0]), far: D.order(60).name}; })()''')
        check('25 sevkiyat, 12 parça, 8 rütbe', r['orders'] == 25 and r['items'] == 12 and not r['bad'] and r['ranks'][-2] == 'Paşa' and r['far'].endswith(' 3'), r)
        J("for (var k in T.u.save.army.m) T.u.save.army.m[k] = 999; T.u.save.army.done = 1; T.u.save.army.made = {}; for (var i = 0; i < 3; i++) Army._data.make(i)")
        check('rütbe atlama', J('T.u.save.army.done') == 2 and J('Army._data.RANKS[Army._data.rankIndex(2)][0]') == 'Onbaşı')
        terfi = J('''(() => { var D = Army._data, a = T.u.save.army, o = []; for (var d = 0; d < 30; d++) { a.done = d; var n = Army.crewName('muaz'); if (o.indexOf(n) < 0) o.push(n); }
          var u = ['Er', 'Onbaşı', 'Çavuş', 'Teğmen', 'Yüzbaşı', 'Binbaşı', 'Albay', 'Paşa', 'Müşir']; var ust = D.RANKS.every(c => u.indexOf(c[2]) > u.indexOf(c[0]));
          a.done = 2; delete a.ranked; delete a.orbed; var c = T.u.coins; var eski = D.claim(); var z = [eski.coins, eski.orbs, T.u.coins - c, D.claim()];
          a.done = 5; var yeni = D.claim(); return [o, ust, z, yeni.coins, yeni.orbs, Army.pending()]; })()''')
        check('Muaz erden paşaya yükselir, Salih hep üstü kalır, ödül bir kez verilir', terfi == [['Er Muaz', 'Onbaşı Muaz', 'Çavuş Muaz', 'Teğmen Muaz', 'Yüzbaşı Muaz', 'Binbaşı Muaz', 'Albay Muaz', 'Paşa Muaz'], True, [100, 0, 100, None], 150, 1, False], terfi)
        J("T.users.y = {save: {army: {m: 'x', done: -3, made: 7}}, coins: 0, lives: 0, boosts: 0, toasts: []}; use('y'); Army.onWin(); Army.onWin({stats: null})")
        check('atölye bozuk kayıtla çökmez', J('Army.homeButton().key') == 'army')

        # ---- süzgeç ----
        bad = ['siktir git', 'SİKTİR', 'SIKTIR', 's i k t i r', 's.i.k.t.i.r', 'siiiktir', 'amk', 'AMINA KOYAYIM', 'orospu çocuğu', '0r0spu', 'piç', 'Piçlik', 'göt herif', 'yarrak', 'şerefsiz', 'ibne', 'gerizekalı', 'fuck you', 'FUCKING', 'SHIT', 'b1tch', 'Ananı sikeyim']
        good = ['Sık sık oynarım', 'SIK SIK', 'SIKINTI YOK', 'sıkıntı yok', 'götür beni', 'Götürdüm', 'sikke buldum', 'amin', 'Amca selam', 'Aminoasit', 'ambar', 'piknik', 'Şişli', 'kasım ayı', 'basit bölüm', 'dikkat et', 'Malum', 'klasik', 'assassin', 'Scunthorpe', 'yarar var', 'pijama', 'Müzik', 'iyi akşamlar', 'Bölüm 45 çok zor', 'Mersin Sivas']
        miss = [s for s in bad if not J('s => Social._club.filter.profane(s)', s)]
        fp = [s for s in good if J('s => Social._club.filter.profane(s)', s)]
        check('küfür süzgeci yakalar', not miss, miss)
        check('yanlış alarm yok', not fp, fp)
        blocked = ['www.ornek.com', 'http://x.co', 'bana yaz ornek . com', 't.me/abc', '@kullanici_adi', '0532 123 45 67', '+90 (532) 123-4567', '5321234567']
        ok = ['Bölüm 120 geçtim', '1500 altın topladım', 'Saat 21.30 da', 'tamam.sonra bakarım']
        m2 = [s for s in blocked if not J("s => Social._club.filter.problem(s, 1, 200)", s)]
        f2 = [s for s in ok if J("s => Social._club.filter.problem(s, 1, 200)", s)]
        check('bağlantı ve telefon engellenir', not m2 and not f2, (m2, f2))

        # ---- Bölük: yapılandırma yok ----
        J("(() => { var v; Object.defineProperty(window, 'BK_FB', {get: () => v, set: () => { v = null; }}); })()")
        at(2026, 12, 24)
        J("use('n')")
        check('açılmadan Firebase yüklenmez', not any('/fb/' in u for u in loaded), loaded)
        J("open('club')")
        pg.wait_for_timeout(300)
        check('yapılandırma yoksa "yakında" sayfası', 'Bölükler yakında' in pg.locator('.so').inner_text())
        check('SDK yüklenmez', any(u.endswith('fb/config.js') for u in loaded) and not any('firebase-' in u for u in loaded))
        shot('yakinda')
        J('Social.back()')

        # ---- Bölük: iki oyuncu ----
        XSS = '<img src=x onerror=window.pwned=1>'
        J("use('u1', true); open('club')")
        pg.wait_for_timeout(100)
        check('önce kurallar', 'Topluluk kuralları' in pg.locator('.so').inner_text() and J('Object.keys(T.store).length') == 0)
        shot('kurallar')
        click('Kabul ediyorum')
        pg.fill('.so-input', 'siktir')
        click('Devam')
        check('küfürlü takma ad reddedilir', J('Object.keys(T.store).length') == 0)
        pg.fill('.so-input', '<b>Ali</b>')
        pg.locator('.so-pick').nth(2).click()
        shot('profil')
        click('Devam')
        check('profil oluşur', J("T.store['profiles/u1'].name") == '<b>Ali</b>')
        J('T.u.save.level = 25'); click('Kur')
        check('25 bölüm kazanmadan bölük kurulamaz', '24 / 25' in pg.locator('.so').inner_text() and pg.locator('.so-input').count() == 0)
        shot('kurkilit')
        click('Bölüklere bak')
        check('kilitten bölük listesine geçilir', pg.locator('.so-input').count() == 1)
        J('T.u.save.level = 26'); click('Kur')
        pg.fill('.so-input >> nth=0', 'Sahil Bölüğü')
        pg.fill('.so-input >> nth=1', XSS)
        click('Herkese açık')
        shot('kur')
        click('Bölüğü kur')
        cid = J("T.store['profiles/u1'].clubId")
        check('bölük kurulur, sohbet açılır', cid and J('c => T.store["clubs/" + c].count', cid) == 1 and pg.locator('.so-compose').count() == 1)

        def say(text, wait=4000):
            J('t => { T.now += t }', wait)
            pg.fill('.so-compose input', text)
            pg.press('.so-compose input', 'Enter')
            pg.wait_for_timeout(80)

        def texts():
            return J("Object.keys(T.store).filter(k => k.includes('/msgs/')).map(k => T.store[k].text)")

        say(XSS)
        say('çok <script>window.pwned=1</script>')
        say('selam', 500)
        check('3 sn hız sınırı', 'selam' not in texts(), texts())
        say('siktir')
        check('küfürlü mesaj gitmez', 'siktir' not in texts())
        J("use('u2', true); open('club')")
        pg.wait_for_timeout(100)
        click('Kabul ediyorum')
        pg.fill('.so-input', 'Veli')
        click('Devam')
        check('XSS açıklama düz metin', XSS in pg.locator('.so').inner_text())
        shot('bul')
        click('İste')
        check('onaylı bölüğe istek', J('c => T.store["clubs/" + c + "/requests/u2"].ok', cid) is False)
        J("use('u1', true); open('club')")
        pg.wait_for_timeout(120)
        click('Üyeler')
        click('Onayla')
        J("use('u2', true); open('club')")
        pg.wait_for_timeout(120)
        click('İste')
        pg.wait_for_timeout(100)
        check('onaydan sonra katılır', J("T.store['profiles/u2'].clubId") == cid and J('c => T.store["clubs/" + c].count', cid) == 2)
        check('XSS mesaj düz metin olarak görünür', XSS in pg.locator('.so-chat').inner_text())
        say('Selam komutanım, bu akşam herkes hazır mı?')
        J('T.now += 4000')
        pg.click('.so-life')
        pg.wait_for_timeout(80)
        check('can isteği', any('/msgs/' in k for k in J('Object.keys(T.store)')) and J("Object.values(T.store).filter(d => d.type == 'life').length") == 1)
        pg.click('.so-life')
        check('4 saatte bir istek', J("Object.values(T.store).filter(d => d.type == 'life').length") == 1)
        J('Social.onWin(W()); Social.onTask({index: 4})')
        pg.wait_for_timeout(150)
        check('galibiyet bölüğe yazılır', J('c => T.store["clubs/" + c].score', cid) == 1 and J("T.store['profiles/u2'].wins") == 1)
        J('T.now += 4000')
        J('Social.onWin(W())')
        pg.wait_for_timeout(100)
        check('mekân armağanı mesajı', J("Object.values(T.store).filter(d => d.type == 'gift').length") == 1, J('T.u.save.social.club.gifts'))
        J("use('u1', true); open('club')")
        pg.wait_for_timeout(150)
        click('Can gönder')
        check('can bağışı +2 altın', J('T.u.coins') == 2 and J("Object.values(T.store).filter(d => d.type == 'life')[0].donors") == ['u1'])
        c = J('T.u.coins')
        click('Armağanı al')
        check('armağan +10 altın', J('T.u.coins') == c + 10, J('T.u.coins'))
        say('Hoş geldin Veli, sandık için bu hafta elli galibiyet yeter.')
        shot('sohbet')
        check('44px dokunma alanları (sohbet)', not small_targets(), small_targets())
        # klavye
        pg.focus('.so-compose input')
        pg.set_viewport_size({'width': 390, 'height': 480})
        pg.wait_for_timeout(500)
        r = J("(() => { var r = document.querySelector('.so-compose input').getBoundingClientRect(); return [r.bottom, innerHeight] })()")
        check('klavye açıkken yazı kutusu görünür', r[0] <= r[1], r)
        shot('klavye')
        pg.set_viewport_size({'width': 390, 'height': 844})
        J('document.activeElement.blur()')
        pg.wait_for_timeout(300)
        J("use('u2', true); open('club')")
        pg.wait_for_timeout(150)
        check('isteyen canı alır', J('T.u.lives') == 1, J('T.u.lives'))
        pg.locator('.so-who', has_text='<b>Ali</b>').first.click()
        click('Mesajı şikâyet et')
        check('şikâyet yazılır', J("Object.keys(T.store).filter(k => k.startsWith('reports/')).length") == 1)
        pg.locator('.so-who', has_text='<b>Ali</b>').first.click()
        click('Oyuncuyu engelle')
        check('engellenenin mesajları gizlenir', pg.locator('.so-who', has_text='<b>Ali</b>').count() == 0)
        J("T.store['clubs/' + T.store['profiles/u2'].clubId].score = 50")
        click('Ödüller')
        pg.wait_for_timeout(100)
        shot('hedef')
        c = J('T.u.coins')
        hazir = pg.locator('.so-row.ready .so-btn').count()
        pg.locator('.so-row.ready .so-btn').first.click()
        pg.locator('.so-row.ready .so-btn').first.click()
        check('iki haftalık sandık birer kez', hazir == 2 and J('T.u.coins') == c + 80 and pg.locator('.so-row.ready').count() == 0, (hazir, J('T.u.coins') - c))
        click('İstihkakı al')
        check('günlük istihkak bir kez', J('T.u.coins') == c + 95 and pg.locator('.so button', has_text='İstihkakı al').count() == 0, J('T.u.coins') - c)
        # geçen haftanın ligi: başka bölük önde
        J("(() => { var w = T.store['clubs/' + T.store['profiles/u2'].clubId].week; T.store['clubs/zz'] = {name: 'Öncü', emblem: 1, count: 1, open: true, week: w, score: 90, rank: w * 100000 + 90, prank: 0, xp: 90}; T.now += 7 * 86400000; })()")
        J("Social.back(); open('club')")
        pg.wait_for_timeout(120)
        click('Ödüller')
        pg.wait_for_timeout(120)
        check('lig ödülü: ikinci', 'geçen hafta 2. olduk' in pg.locator('.so').inner_text(), pg.locator('.so-body').inner_text()[:200])
        shot('lig')
        c = J('T.u.coins')
        click('Lig ödülünü al')
        check('lig ödülü bir kez', J('T.u.coins') == c + 200 and pg.locator('.so button', has_text='Lig ödülünü al').count() == 0)
        J("delete T.store['clubs/zz']; T.now -= 7 * 86400000")
        J("Social.back(); open('club')")
        pg.wait_for_timeout(120)

        # Meydan ve dostluk
        click('Sohbet')
        click('Meydan')
        say('Meydandan herkese selam')
        check('Meydan mesajı', J("Object.values(T.store).filter(d => d.text == 'Meydandan herkese selam').length") == 1 and J("Object.keys(T.store).some(k => k.startsWith('square/'))"))
        for kotu in ['ara beni 0532 123 45 67', 'ali.veli@gmail.com', 'yaz ali gmail', 'beş yüz otuz iki yüz yirmi üç kırk beş']:
            say(kotu)
        check('numara ve e-posta gitmez, ceza yazılmaz', J("Object.keys(T.store).filter(k => k.startsWith('square/')).length") == 1 and not J("T.store['profiles/u2'].strikes"))
        say('0532')
        say('123')
        check('parça parça numara gitmez', J("Object.values(T.store).filter(d => d.text == '123').length") == 0)
        say('lan salak')
        check('ilk ihlal uyarı', J("T.store['profiles/u2'].strikes") == 1 and 'ilk ihlaliniz' in pg.locator('.so').inner_text())
        shot('ihlal')
        click('Anladım')
        say('iyi günler')
        check('uyarıdan sonra yazabilir', J("Object.values(T.store).filter(d => d.text == 'iyi günler').length") == 1)
        say('orospu')
        click('Anladım')
        say('susturuldum mu')
        check('ikinci ihlal 10 dakika susturur', J("T.store['profiles/u2'].strikes") == 2 and J("Object.values(T.store).filter(d => d.text == 'susturuldum mu').length") == 0)
        say('on dakika geçti', 601000)
        check('ceza bitince yazar', J("Object.values(T.store).filter(d => d.text == 'on dakika geçti').length") == 1)
        J("use('u3', true); open('club')")
        pg.wait_for_timeout(100)
        click('Kabul ediyorum')
        pg.fill('.so-input', 'Zeynep')
        click('Devam')
        click('Meydan')
        pg.wait_for_timeout(80)
        shot('meydan')
        pg.locator('.so-who', has_text='Veli').first.click()
        click('Dost olarak ekle')
        pg.wait_for_timeout(80)
        check('dostluk isteği', J("T.store['friends/u2_u3'].ok") is False)
        J("use('u2', true); open('club')")
        pg.wait_for_timeout(100)
        click('Dostlar')
        pg.wait_for_timeout(80)
        click('Kabul et')
        pg.wait_for_timeout(80)
        click('Can gönder')
        pg.wait_for_timeout(80)
        shot('dostlar')
        check('44px (dostlar)', not small_targets(), small_targets())
        J("use('u3', true); open('club')")
        pg.wait_for_timeout(100)
        click('Dostlar')
        pg.wait_for_timeout(80)
        click('Canı al')
        pg.wait_for_timeout(60)
        check('dosttan bir can, bir kez', J('T.u.lives') == 1 and pg.locator('.so button', has_text='Canı al').count() == 0, J('T.u.lives'))
        kod = J("T.store['profiles/u1'].code")
        J('T.now += 11000')
        pg.fill('.so-code input', kod.lower())
        click('Ekle')
        pg.wait_for_timeout(100)
        check('kodla dost ekleme', J("!!T.store['friends/u1_u3']"), kod)
        J("T.store['square/f'] = {uid: 'u1', name: 'Ali', emblem: 1, type: 'text', text: 'gizlenecek mesaj', at: T.now, flags: ['a', 'b', 'c']}")
        click('Meydan')
        pg.wait_for_timeout(60)
        check('üç şikâyet alan mesaj gizli', 'gizlenecek mesaj' not in pg.locator('.so').inner_text() and 'iyi günler' in pg.locator('.so').inner_text())
        J("delete T.store['square/f']; T.store['square/eski'] = {uid: 'q', name: 'Q', emblem: 1, type: 'text', text: 'eski', at: T.now - 5 * 86400000}; T.now += 3700000; Social.back(); open('club')")
        pg.wait_for_timeout(80)
        click('Meydan')
        pg.wait_for_timeout(80)
        check('Meydan eski mesajı temizler', not J("T.store['square/eski']"))
        J("use('u2', true); open('club')")
        pg.wait_for_timeout(120)
        click('Sıra')
        pg.wait_for_timeout(100)
        shot('siralama')
        J("use('u1', true); open('club')")
        pg.wait_for_timeout(150)
        click('Üyeler')
        shot('uyeler')
        pg.locator('.so-tap', has_text='Veli').click()
        click('Çavuş yap')
        check('çavuş yapılır', J('c => T.store["clubs/" + c + "/members/u2"].role', cid) == 'elder')
        click('Bölükten ayrıl')
        click('Ayrıl', 1) if pg.locator('.so button:visible', has_text='Ayrıl').count() > 1 else click('Ayrıl')
        pg.wait_for_timeout(150)
        check('komutan ayrılınca görev devredilir', J('c => T.store["clubs/" + c].ownerId', cid) == 'u2' and J('c => T.store["clubs/" + c].count', cid) == 1)
        J("use('u2', true); open('club')")
        pg.wait_for_timeout(150)
        click('Üyeler')
        click('Profil')
        click('Hesabımı ve verilerimi sil')
        click('Sil', 1) if pg.locator('.so button:visible', has_text='Sil').count() > 1 else click('Sil')
        pg.wait_for_timeout(200)
        left = J("Object.keys(T.store).filter(k => k == 'profiles/u2' || k.includes('/members/u2') || (k.startsWith('clubs/') && k.split('/').length == 2))")
        left += J("Object.keys(T.store).filter(k => k.startsWith('friends/u2') || (k.startsWith('square/') && T.store[k].uid == 'u2'))")
        check('hesap ve veriler silinir', not left and J('T.deleted') == 'u2', left)
        check('XSS çalışmadı', not J('window.pwned') and J("document.querySelectorAll('.so img[src=x]').length") == 0)

        # ---- küçük ekran ----
        pg.set_viewport_size({'width': 360, 'height': 640})
        at(2026, 12, 26)
        J("use('s', true); open('quests')")
        shot('s_gorevler')
        o1 = overflow()
        J("Social.back(); T.u.save.army.m = {demir: 40, ahsap: 9, pirinc: 33, deri: 25}; Army.homeButton().open()")
        shot('s_atolye')
        o1 = max(o1, overflow())
        J("Social.back(); open('album')")
        shot('s_koleksiyon')
        o2 = overflow()
        J("Social.back(); open('club')")
        pg.wait_for_timeout(100)
        click('Kabul ediyorum')
        pg.fill('.so-input', 'Ahmet Kaya')
        shot('s_profil')
        click('Devam')
        J('T.u.save.level = 26'); click('Kur')
        shot('s_kur')
        J("document.getElementById('toast').textContent = '+20 altın · +1 Sıra temizleyici · Yeni eser: Pirinç Mikroskop'; document.getElementById('toast').classList.add('on')")
        t = J("(() => { var r = document.getElementById('toast').getBoundingClientRect(); return [r.left, r.right, innerWidth] })()")
        check('uzun bildirim ekrana sığar', t[0] >= 0 and t[1] <= t[2], t)
        check('360x640 yatay taşma yok', max(o1, o2, overflow()) <= 0, (o1, o2, overflow()))
        check('360x640 ana düğme ekranda', J("document.querySelector('.so-foot .so-btn').getBoundingClientRect().bottom <= innerHeight"))
        check('sayfa hatası yok', not errors, errors)
        br.close()
    print('%d/%d' % (sum(results), len(results)))
    sys.exit(0 if all(results) else 1)


if __name__ == '__main__':
    main()
