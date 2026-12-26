#!/usr/bin/env python3
"""İstanbul Boğazı arayüz testi (Playwright). Kullanım: python3 tool/test_ui.py [--fuzz]
Fuzz parça parça: BK_FROM=1 BK_TO=50 python3 tool/test_ui.py --fuzz"""
import os, sys, shutil
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = 'file://' + ROOT + '/app/src/main/assets/index.html'
results = []


def check(name, cond, info=''):
    results.append(bool(cond))
    print(('GEÇTİ ' if cond else 'KALDI ') + name + ('' if cond else '  ' + str(info)))


def idle(pg):
    pg.wait_for_function('!Board.isBusy()', timeout=60000)
    pg.wait_for_timeout(60)


def swipe_hint(pg):
    a, b, shape = pg.evaluate('(()=>{var h=UI.game.hint();return [Board.clientOf(h.a),Board.clientOf(h.b),h.shape]})()')
    pg.mouse.move(*a)
    pg.mouse.down()
    if shape != 'tap':
        pg.mouse.move(*b, steps=4)
    pg.mouse.up()


def skip_scenes(pg):
    pg.wait_for_selector('#dlgSkip', state='visible', timeout=20000)
    for _ in range(6):
        if not pg.is_visible('#dlg'):
            break
        pg.click('#dlgSkip')
        pg.wait_for_timeout(200)


def sus(pg):
    """Ana ekranda kendiliğinden başlayan muhabbeti kapatır."""
    pg.evaluate('Dialog.reset()')


def synced(pg):
    return pg.evaluate('[Board.errors, Board.mismatches()]')


def main():
    with sync_playwright() as p:
        kw = {'args': ['--use-gl=swiftshader', '--allow-file-access-from-files']}
        chrome = shutil.which('google-chrome')
        if chrome:
            kw['executable_path'] = chrome
        br = p.chromium.launch(**kw)
        pg = br.new_page(viewport={'width': 390, 'height': 844})
        errs, bad = [], []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.route('http*://**/*', lambda r: r.abort())
        if '--fuzz' in sys.argv:
            # fuzz'da animasyon saati hızlandırılır: her kare 48 ms ilerler
            pg.add_init_script('(()=>{var T=0;window.requestAnimationFrame=f=>setTimeout(()=>f(T+=48),2)})()')
        pg.goto(URL)
        pg.wait_for_function('window.UI && UI.ready')
        check('açılış, sayfa hatası yok', not errs, errs)
        check('ilk açılışta tanışma sahnesi', pg.is_visible('#dlg'))
        for who in ('salih', 'muaz'):
            pg.evaluate("w => { UI.save; Dialog.reset(); Dialog.play([{who: w, mood: 'idle', text: 'Deneme'}], null, {clear: true}); }", who)
            check(who + ' konuşurken yazı kutusu görünür', pg.is_visible('#dlgPanel') and pg.is_visible('#dlgText') and pg.is_visible('#dlgName'))
        yuz = pg.evaluate("""async () => {
          const D = DIALOGS, L = [].concat(D.intro, ...Object.values(D.elements), ...D.places, ...D.bossPre, ...D.bossPost, ...D.lose, ...D.chat, ...D.again, ...D.loseAgain, ...D.bossPreAgain, ...D.bossPostAgain, ...Object.values(D.yeni).flat());
          const bad = L.filter(l => !/^[SM]:[a-z]+\\|/.test(l) || D.moods.indexOf(l.slice(2, l.indexOf('|'))) < 0);
          const used = w => new Set(L.filter(l => l[0] === w).map(l => l.slice(2, l.indexOf('|')))).size;
          const miss = [];
          for (const w of ['salih', 'muaz']) for (const m0 of D.moods) await new Promise(r => { const m = (D.alias[w] || {})[m0] || m0, i = new Image(); i.onload = r; i.onerror = () => { miss.push(w + '_' + m); r(); }; i.src = 'img/' + w + '_' + m + '.webp'; });
          return { bad, miss, n: D.moods.length, tm: D.taskMoods.length === D.tasks.length && D.taskMoods.every(m => D.moods.indexOf(m) >= 0), s: used('S'), m: used('M') }; }""")
        check('her replikte geçerli yüz var, görseller tam', not yuz['bad'] and not yuz['miss'] and yuz['tm'] and yuz['n'] >= 24, yuz)
        check('iki karakter de en az 20 yüz kullanıyor', yuz['s'] >= 20 and yuz['m'] >= 20, yuz)
        gizem = pg.evaluate("""async () => {
          const bad = [], miss = new Set(), all = [].concat(...Object.values(STORY.finds).map(f => f.lines), ...STORY.truths.map(g => g.lines), ...STORY.relics.map(g => g.lines), ...STORY.talks);
          all.forEach(l => { const m = /^[SM]:([a-z]+)\\|(.+)$/.exec(l); if (!m || DIALOGS.moods.indexOf(m[1]) < 0 || m[2].length > 90) bad.push(l); });
          const L = [...STORY.arts.map(x => 's_' + x), 'muaz_tut', 'muaz_tut2', 'muaz_tut3', 'salih_head', 'muaz_head', ...'idle smile happy grin laugh proud wink worry think doubt scared sad relief aside dream explain'.split(' ').map(x => 'salih_on_' + x)];
          for (const n of L) await new Promise(r => { const i = new Image(); i.onload = r; i.onerror = () => { miss.add(n); r(); }; i.src = 'img/' + n + '.webp'; });
          const arts = STORY.arts;
          return { bad, miss: [...miss], finds: Object.keys(STORY.finds).length, talks: STORY.talks.length, artOk: Object.values(STORY.finds).every(f => arts.indexOf(f.art) >= 0) }; }""")
        check('gizem: replikler, buluntular ve el görselleri tam', not gizem['bad'] and not gizem['miss'] and gizem['artOk'] and gizem['finds'] >= 30 and gizem['talks'] == 42, gizem)
        sinir = pg.evaluate("""() => { const r = []; for (let k = 0; k < 5; k++) { Dialog.reset(); document.querySelector('.salih').click(); r.push(document.getElementById('dlgMore').textContent === 'Tamam'); } Dialog.reset(); return r; }""")
        check('sohbet iki muhabbetten sonra tek cümleye iner', sinir == [False, False, True, True, True], sinir)
        saka = pg.evaluate("""() => { const D = DIALOGS, U = UI.save, eski = JSON.stringify([U.duy, U.talk, U.homeTold]), al = () => { let x = null; const p = Dialog.play; Dialog.play = l => { x = l && JSON.stringify(l); }; document.querySelector('.salih').click(); Dialog.play = p; return x; };
          Dialog.reset(); U.duy = {}; const n = D.yeni.chat.length + D.chat.length + D.again.length, r = [], w = []; let son;
          for (let i = 0; i < n; i++) { U.talk = {t: U.tasks, n: 0, told: 1}; r.push(al()); }
          const yeniOnce = r.slice(0, D.yeni.chat.length).every(x => D.yeni.chat.some(c => JSON.stringify(c) === x));
          U.homeTold = -1; const m = STORY.wait.length + STORY.waitYeni.length + 1; for (let i = 0; i < m; i++) w.push(al());
          son = [al(), al()]; document.getElementById('toast').className = '';
          const e = JSON.parse(eski); U.duy = e[0]; U.talk = e[1]; U.homeTold = e[2];
          const tek = new Set([].concat(D.yeni.chat, D.chat, D.again, D.yeni.lose, D.lose, D.loseAgain, D.bossPre, D.yeni.bossPre, D.bossPreAgain, D.bossPost, D.yeni.bossPost, D.bossPostAgain).map(x => JSON.stringify(x))).size;
          return { n, tek, farkli: new Set(r).size === n && !r.includes(null), yeniOnce, w: new Set(w).size === m && !w.includes(null), son }; }""")
        check('hiçbir sohbet ve söz ikinci kez gelmez, bitince susarlar', saka['farkli'] and saka['yeniOnce'] and saka['w'] and saka['son'] == [None, None] and saka['n'] >= 190, saka)
        sir = pg.evaluate("""() => { const U = UI.save, e = [U.level, U.sir, U.seen.intro, U.usta, U.iz], r = []; U.seen.intro = 1; U.iz = 60; const git = (l, u) => { Dialog.reset(); U.level = l; U.usta = u || 0; UI.goHome(); const t = (document.querySelector('#dlgArt .ribbon') || {}).textContent || ''; r.push(Dialog.active && t.startsWith('Sır') ? t : ''); Dialog.reset(); };
          U.sir = 0; git(50); git(51); git(52); git(101); git(201); git(201); git(201); git(201, 50);
          const son = STORY.truths.length; U.sir = son; git(201, 5000); [U.level, U.sir, U.seen.intro, U.usta, U.iz] = e; U.talk = null; UI.goHome(true);
          return { r, son, eyup: STORY.truths.every(t => t.src.includes('TDV') && t.lines.length === 8) }; }""")
        check('her 50 bölümde bir sır, hepsi kaynaklı', sir['r'] == ['', 'Sır 1', '', 'Sır 2', 'Sır 3', 'Sır 4', '', 'Sır 5', ''] and sir['eyup'] and sir['son'] == 10, sir)
        check('ana ekranda konuşma balonu yok', pg.evaluate("!document.querySelector('.speech')"))
        oto = pg.evaluate("""() => { UI.save.talk = null; UI.goHome(); const p = document.getElementById('dlgPanel').getBoundingClientRect(), b = document.getElementById('playBtn'), r = b.getBoundingClientRect();
          const o = { on: Dialog.active, kapali: b.disabled, ust: p.top <= r.top && p.bottom >= r.bottom && p.left <= r.left && p.right >= r.right };
          Dialog.play(['S:idle|İkinci konuşma'], null, { clear: true }); document.getElementById('dlgSkip').click(); o.son = !Dialog.active && !b.disabled; UI.save.talk = null; return o; }""")
        check('muhabbet hemen başlar, Oyna düğmesini kaplar; Geç hepsini kapatır', oto == {'on': True, 'kapali': True, 'ust': True, 'son': True}, oto)
        pg.evaluate("Dialog.reset(); Dialog.play('intro', null, {clear: true})")
        pg.click('#dlgSkip')

        muzik = pg.evaluate("""() => { const r = {}, T = UI.scene; Dialog.reset(); r.ev = T(); Dialog.play(['S:idle|Selam'], null, {}); r.konus = T(); Dialog.reset(); Dialog.play(['S:idle|Selam'], null, {ciddi: true}); r.tarih = T(); Dialog.reset();
          Social.homeButtons().filter(b => b.key === 'quests')[0].open(); r.gorev = T(); Social.back(); r.adimlar = Object.values(Sfx.songs).every(s => s.mel.length === 64 && s.mel.every(n => n < 13)); return r; }""")
        check('her alanın müziği ayrı', muzik['ev'] == '' and muzik['konus'].startswith('sohbet') and muzik['tarih'] == 'tarih' and muzik['gorev'] == 'gezi' and muzik['adimlar'], muzik)

        # 1. bölümü gerçek fare kaydırmalarıyla kazan (ipucu hamleleriyle kazanılan bir tohum seçilir)
        seed = pg.evaluate('''(()=>{for(var s=1;s<300;s++){var g=Core.create(LEVELS[0],s,{});
            for(var i=0;i<40&&g.state==="play";i++){var h=g.hint(); h.shape==="tap"?g.tap(h.a):g.swap(h.a,h.b);}
            if(g.state==="won")return s;} return 0})()''')
        check('1. bölüm kazanılabilir', seed)
        pg.evaluate('UI.setSeed(%d)' % seed)
        pg.click('#playBtn')
        pg.click('#startBtn')
        idle(pg)
        for _ in range(40):
            if pg.evaluate('UI.game.state') != 'play':
                break
            swipe_hint(pg)
            idle(pg)
            e = synced(pg)
            # kazanınca motor bitiş gösterisini önceden hesaplar; o durumda yalnızca kayıtlı hatalara bakılır
            if pg.evaluate('UI.game.state') != 'play':
                e[1] = []
            if e[0] or e[1]:
                bad.append(e)
        check('1. bölüm kaydırmayla kazanıldı', pg.evaluate('UI.game.state') == 'won', pg.evaluate('UI.game.state'))
        pg.wait_for_selector('#winOk', timeout=90000)
        check('kazanınca yıldız, altın ve sonraki bölüm', pg.evaluate('UI.save.stars>=1 && UI.save.level===2 && UI.save.coins>=340'))
        pg.click('#winOk')
        pg.wait_for_timeout(300)
        sus(pg)

        # onarım görevi
        pg.click('#side_tasks')
        pg.click('#sheetBody [data-t="0"]')
        pg.click('#card [data-a="yes"]')
        skip_scenes(pg)
        check('onarım görevi alındı', pg.evaluate('UI.save.tasks===1'))

        # bölüm kaybetme
        pg.evaluate('UI.setSeed(5)')
        pg.click('#playBtn')
        pg.click('#startBtn')
        idle(pg)
        pg.evaluate('UI.game.moves=1')
        swipe_hint(pg)
        pg.wait_for_selector('#giveUp', timeout=60000)
        pg.click('#giveUp')
        pg.wait_for_selector('#homeBtn')
        pg.click('#homeBtn')
        sus(pg)
        check('kaybedince bir can gider', pg.evaluate('UI.save.lives===4 && UI.screen==="home"'))

        # +5 hamle
        pg.click('#playBtn')
        pg.click('#startBtn')
        idle(pg)
        pg.evaluate('UI.game.moves=1')
        swipe_hint(pg)
        pg.wait_for_selector('#moreBtn', timeout=60000)
        pg.click('#moreBtn')
        idle(pg)
        check('+5 hamle satın alma', pg.evaluate('UI.game.moves===5 && UI.game.state==="play"'))
        pg.evaluate('UI.goHome(true)')

        KAYIT = 'JSON.stringify(Object.assign({}, UI.save, { talk: 0, chat: 0, duy: 0, homeTold: 0 }))'
        before = pg.evaluate(KAYIT)
        pg.reload()
        pg.wait_for_function('window.UI && UI.ready')
        check('yeniden açınca kayıt duruyor', pg.evaluate(KAYIT) == before)
        sus(pg)

        # geri tuşu
        check('ana ekran: ilk geri çıkarmaz, ikinci çıkarır', pg.evaluate('[gameBack(),gameBack()]') == ['ok', 'exit'])
        pg.click('#side_set')
        check('geri: pencereyi kapatır', pg.evaluate('gameBack()') == 'ok' and not pg.is_visible('#card'))
        pg.click('#side_map')
        check('geri: haritadan ana ekrana', pg.evaluate('gameBack()+UI.screen') == 'okhome')
        pg.click('#playBtn')
        pg.click('#startBtn')
        idle(pg)
        swipe_hint(pg)
        idle(pg)
        check('geri: oyunda çıkış onayı', pg.evaluate('gameBack()') == 'ok' and pg.is_visible('#card') and pg.evaluate('UI.screen') == 'game')
        pg.evaluate('gameBack()')
        check('geri: onayı kapatır, oyun sürer', not pg.is_visible('#card') and pg.evaluate('UI.screen') == 'game')

        v2(pg, bad)

        if '--fuzz' in sys.argv:
            fuzz(pg, bad)
        check('tahta çizimi motorla aynı', not bad, bad[:5])
        check('hiç sayfa hatası yok', not errs, errs[:5])
        br.close()
    print('%d/%d' % (sum(results), len(results)))
    sys.exit(0 if all(results) else 1)


def fresh_load(pg, save):
    pg.evaluate('(s)=>localStorage.setItem("bk1", JSON.stringify(s))', save)
    pg.reload()
    pg.wait_for_function('window.UI && UI.ready')


def seen_all(pg):
    pg.evaluate("""Dialog.reset(); UI.save.seen.intro=1; ["safe","web","key","glass","turn","cabinet","clock","belt","oyster","chandelier","candle","veil","flood","portal","piano","samovar","carpet","mosaic","cat","tower"]
        .forEach(e=>UI.save.seen["n"+e]=1); [1,2,3,4,5].forEach(k=>UI.save.seen["t"+k]=1)""")


def v2(pg, bad):
    """Eski kayıt, harita, on'un katı bölümler, mekân değişimi ve bölüm eklenmesi."""
    total = pg.evaluate('LEVELS.length')
    old = {'v': 1, 'level': 21, 'stars': 9, 'coins': 700, 'lives': 4, 'lifeAt': 0, 'tasks': 4, 'streak': 1,
           'inv': {'hammer': 1, 'glove': 1, 'rowblast': 1, 'shuffle': 1, 'arrow': 1, 'bomb': 1, 'orb': 1},
           'chests': {'5': 1}, 'daily': {'last': '', 'i': 0}, 'set': {'music': True, 'sfx': True, 'vib': True}, 'seen': {}}
    fresh_load(pg, old)
    pg.click('#dlgSkip')
    sus(pg)
    check('eski kayıt taşındı', pg.evaluate('UI.save.level===21 && UI.save.coins===700 && UI.save.tasks===4 && UI.save.usta===0'))
    check('eski kayıt 21. bölümden sürer', '21' in pg.inner_text('#playBtn'))

    # mekân değişimi
    pg.click('#side_tasks')
    pg.click('#sheetBody [data-t="4"]')
    pg.click('#card [data-a="yes"]')
    skip_scenes(pg)
    pg.wait_for_selector('#roomOk', timeout=20000)
    pg.click('#roomOk')
    pg.wait_for_timeout(400)
    check('mekân tamamlanınca yeni mekân açılır', 'Koğuş' in pg.inner_text('#roomChip'), pg.inner_text('#roomChip'))
    pg.click('#roomChip')
    pg.click('#galPrev')
    check('galeri: tamamlanan mekân', pg.inner_text('#galName') == 'Karargâh Salonu')
    check('geri: galeriyi kapatır', pg.evaluate('gameBack()') == 'ok' and not pg.is_visible('#gallery'))

    # harita
    pg.evaluate('UI.save.level=57; UI.goHome(true)')
    pg.click('#side_map')
    pg.wait_for_timeout(300)
    box = pg.query_selector('.node[data-n="57"]')
    vis = box and box.bounding_box()
    check('harita 57. bölümde açılır', vis and 0 < vis['y'] < 844, vis)
    check('haritada yalnızca görünen düğümler', pg.evaluate('document.querySelectorAll(".node").length') < 30)
    pg.evaluate('document.getElementById("mapScroll").scrollTop=0')
    pg.wait_for_timeout(300)
    check('harita son bölüme kayar', pg.query_selector('.node[data-n="%d"]' % total) is not None)
    pg.evaluate('UI.goHome(true)')

    # tahtadaki gizemli eşya: iki temizlemede çıkar, deftere girer
    ilk = pg.evaluate("[UI.save.level, UI.save.usta, UI.save.iz, UI.save.sir]")
    pg.evaluate("UI.save.seen.niz = 1; UI.save.level = 6; UI.save.usta = 0; UI.save.iz = 0; UI.save.sir = 0; UI.startLevel(6, 7)")
    pg.wait_for_timeout(600); erken = pg.evaluate("Board.relic()")
    pg.evaluate("UI.goHome(true); Dialog.reset(); UI.save.level = 7; UI.startLevel(7, 7)")
    pg.wait_for_timeout(2200)
    once = pg.evaluate("Board.relic()")
    pg.evaluate("""async () => { while (Dialog.active) Dialog.close(); let s = 0; while (Board.relic() && s++ < 60) { const q = Board.relic(); const p = [q.r, q.c]; if (!UI.over) Board.act(() => UI.game.booster('hammer', p)); await new Promise(r => setTimeout(r, 900)); } }""")
    pg.wait_for_timeout(500)
    check('ilk iz 6 bölüm kazanılınca çıkar, deftere girer', not erken and once and pg.evaluate("UI.save.iz") == 1, [erken, once, pg.evaluate("UI.save.iz")])
    yol = pg.evaluate("""() => { const U = UI.save, r = [], sir = []; U.sir = 0; U.iz = 0; U.usta = 0; const set = Board.setRelic, git = Dialog.play; let a; Board.setRelic = x => { a = x; };
      for (let l = 1; l <= 200; l++) { U.level = l; UI.startLevel(l, 3); if (a) { r.push(l); U.iz++; } Dialog.reset(); UI.goHome(true); U.level = l + 1; const o = U.sir; UI.goHome(); if (U.sir > o) sir.push(l); Dialog.reset(); }
      /* iz bulunmazsa sır açılmaz, iz sonraki bölümde yine çıkar */
      U.level = 51; U.sir = 0; U.iz = 5; UI.goHome(); const kapali = U.sir === 0; Dialog.reset(); UI.startLevel(51, 3); const yine = !!a; Dialog.reset(); Board.setRelic = set; UI.goHome(true); return { r, sir, kapali, yine }; }""")
    check('bir sırra ulaşmak 50 bölüm ve 6 iz ister', yol['sir'] == [50, 100, 150, 200] and len(yol['r']) == 24 and yol['r'][:6] == [7, 15, 23, 31, 39, 47] and yol['kapali'] and yol['yine'], yol)
    pg.evaluate("e => { [UI.save.level, UI.save.usta, UI.save.iz, UI.save.sir] = e; UI.save.talk = null; Dialog.reset(); }", ilk)
    pg.evaluate("UI.goHome(true)")

    # Google yedeğinden dönen kayıt ve reklam çağrısı (yerel köprü taklidi)
    c2 = pg.context.browser.new_context(viewport={'width': 390, 'height': 844}); p2 = c2.new_page(); p2.route('http*://**/*', lambda r: r.abort())
    p2.add_init_script("""(() => { let d = JSON.stringify(Object.assign({}, { v: 1, level: 37, tasks: 9, coins: 777, stars: 3, seen: { intro: 1 }, inv: {} })); window.Yerel = { n: 0, yaz: t => { d = t; }, oku: () => d, reklam: () => { window.Yerel.n++; }, get d() { return d; } }; })()""")
    p2.goto(pg.url); p2.wait_for_function('window.UI && UI.ready')
    check('yedekten dönen kayıt yüklenir', p2.evaluate('[UI.save.level, UI.save.tasks, UI.save.coins]') == [37, 9, 777])
    p2.evaluate('UI.startLevel(1, 5)'); p2.wait_for_timeout(300); p2.evaluate('UI.goHome(true)')
    once2 = p2.evaluate('Yerel.n')
    check('bölüm bitmeden çıkınca reklam istenmez, kayıt köprüye yazılır', once2 == 0 and p2.evaluate('JSON.parse(Yerel.d).level') == 37, once2)
    c2.close()

    # sosyal ve ordu kancaları, sahne oynatıcı
    check('ana ekranda Silahhane ve sosyal düğmeler', pg.evaluate('document.querySelectorAll("#sideL button").length===5 && !!document.querySelector("#soc_sir") && !!document.querySelector("#soc_army.main")'))
    pg.evaluate('UI.save.level=57')
    pg.click('#soc_quests')
    check('sosyal panel açılır, geri kapatır', pg.is_visible('.so') and pg.evaluate('gameBack()') == 'ok')
    pg.evaluate('UI.goHome(true)')
    pg.click('#soc_army')
    pg.wait_for_timeout(500)
    opened = pg.is_visible('.so')
    pg.evaluate('while(Dialog.active) Dialog.close()')
    check('Silahhane açılır, geri kapatır', opened and pg.evaluate('gameBack()') == 'ok' and not pg.is_visible('.so'))
    pg.click('#homeSalih', force=True) if False else pg.evaluate('document.querySelector(".salih").click()')
    check('sohbet açılır ve kaydedilir', pg.is_visible('#dlg') and pg.evaluate("UI.save.talk.told === 1 && UI.save.talk.n === 1"))
    for _ in range(8):
        if pg.is_visible('#dlg'):
            pg.mouse.click(195, 760)
            pg.wait_for_timeout(180)
    check('sohbet dokunarak biter', not pg.is_visible('#dlg'))

    # on'un katları
    for n in range(10, total + 1, 10):
        pg.evaluate('UI.goHome(true); UI.save.level=%d; UI.save.lives=5' % n)
        seen_all(pg)
        pg.evaluate('UI.startLevel(%d, %d)' % (n, n * 13))
        idle(pg)
        pg.evaluate('Dialog.reset()')
        for i in range(6):
            if pg.evaluate('UI.game.state') != 'play':
                break
            pg.evaluate('(()=>{var g=UI.game; g.moves=Math.max(g.moves,9); var h=g.hint(); Board.act(()=>h.shape==="tap"?g.tap(h.a):g.swap(h.a,h.b))})()')
            idle(pg)
            e = pg.evaluate('[Board.errors.splice(0), UI.game.state==="play" ? Board.mismatches() : []]')
            if e[0] or e[1]:
                bad.append([n, i, e])
        check('bölüm %d oynanıyor, tahta eşit' % n, not [b for b in bad if b[0] == n], [b for b in bad if b[0] == n][:2])

    # son bölümü bitir, bölüm ekle: kaldığı yerden sürer
    pg.evaluate('UI.goHome(true); UI.save.level=LEVELS.length+1; UI.goHome(true)')
    check('bütün bölümler bitince Usta Turu', 'Usta' in pg.inner_text('#playBtn') and pg.inner_text('#soon') != '')
    seen_all(pg)
    pg.evaluate('UI.setSeed(3)')
    pg.click('#playBtn')
    pg.click('#startBtn')
    idle(pg)
    pg.evaluate('UI.game.goals.forEach(g=>g.left=0); Board.act(()=>{var h=UI.game.hint(); return h.shape==="tap"?UI.game.tap(h.a):UI.game.swap(h.a,h.b)})')
    pg.wait_for_selector('#winOk', timeout=120000)
    check('Usta Turu level değiştirmez', pg.evaluate('UI.save.level===LEVELS.length+1 && UI.save.usta===1'))
    pg.evaluate('LEVELS.push(LEVELS[0]); UI.goHome(true)')
    check('bölüm eklenince sıradakinden sürer', pg.inner_text('#playBtn') == 'Oyna · Bölüm %d' % (total + 1), pg.inner_text('#playBtn'))
    pg.reload()
    pg.wait_for_function('window.UI && UI.ready')


def fuzz(pg, bad):
    """Her bölümde özel taş birleşimleri, güçlendiriciler ve bitiş gösterisi; her eylemden sonra eşitlik denetimi."""
    pairs = [('orb', 'orb'), ('orb', 'bomb'), ('orb', 'arrowH'), ('orb', 'prop'), ('bomb', 'bomb'), ('bomb', 'arrowV'),
             ('arrowH', 'arrowV'), ('prop', 'prop'), ('prop', 'bomb'), ('orb', 'gem')]

    def settle(n, tag):
        idle(pg)
        e = pg.evaluate('[Board.errors.splice(0), UI.game.state==="play" ? Board.mismatches() : []]')
        if e[0] or e[1]:
            bad.append([n, tag, e])

    seen_all(pg)
    for n in range(int(os.environ.get('BK_FROM', '1')), int(os.environ.get('BK_TO', '0')) + 1 or pg.evaluate('LEVELS.length') + 1):
        pg.evaluate("""(n)=>{UI.goHome(true); ["hammer","glove","rowblast","shuffle"].forEach(k=>UI.save.inv[k]=99);
            UI.save.streak=n%4; UI.startLevel(n, n*77)}""", n)
        idle(pg)
        # iki farklı özel taş çiftini tahtaya yerleştirip birleştir
        for k in (n, n + 5):
            a, b = pairs[k % len(pairs)]
            ok = pg.evaluate("""([a,b])=>{var g=UI.game; if(g.state!=="play") return false; g.moves=Math.max(g.moves,9);
              var free=(r,c)=>{var x=g.cells[r]&&g.cells[r][c]; return x&&x.piece&&!x.block&&!x.ivy&&!x.web&&!x.glass&&!x.veil&&x.piece.kind!=="key"&&x.piece.timer===undefined};
              for(var r=g.rows>>1;r>=0;r--) for(var c=1;c<g.cols-1;c++) if(free(r,c)&&free(r,c+1)){
                [[c,a],[c+1,b]].forEach(([k,t])=>{ if(t!=="gem"){var p=g.cells[r][k].piece; p.kind=t; p.color=-1;} });
                Board.load(g); window.__p=[[r,c],[r,c+1]]; return true;} return false}""", [a, b])
            if not ok:
                continue
            idle(pg)
            pg.evaluate('Board.act(()=>UI.game.swap(__p[0],__p[1]))')
            settle(n, a + '+' + b)
        for i in range(5):
            st = pg.evaluate("""(i)=>{var g=UI.game; if(g.state!=="play") return "end"; g.moves=Math.max(g.moves,9);
              var any=[]; g.cells.forEach((row,r)=>row.forEach((c,k)=>{ if(c&&c.piece) any.push([r,k]) }));
              var p=any[(i*13+5)%any.length];
              if(!g.hint()) return "end";
              Board.act(()=>{ if(i===0) return g.booster("hammer",p); if(i===1) return g.booster("rowblast",p);
                if(i===2) return g.booster("shuffle");
                var h=g.hint(); if(i===3 && h.shape!=="tap") return g.booster("glove",h.a,h.b);
                return h.shape==="tap"?g.tap(h.a):g.swap(h.a,h.b); }); return "ok"}""", i)
            if st == 'end':
                break
            settle(n, i)
        # hedef sayaçları motorla aynı mı
        pg.wait_for_timeout(700)
        hud = pg.evaluate('UI.game.state!=="play" || UI.game.goals.every((g,i)=>{var t=document.querySelector("#goal"+i+" b").textContent; return g.left? +t===g.left : isNaN(+t)})')
        if not hud:
            bad.append([n, 'sayaç'])
        # kazanma ve bitiş gösterisi
        if pg.evaluate('UI.game.state') == 'play':
            pg.evaluate('UI.game.goals.forEach(g=>g.left=0); UI.game.moves=12; Board.act(()=>{var h=UI.game.hint(); return h.shape==="tap"?UI.game.tap(h.a):UI.game.swap(h.a,h.b)})')
        pg.wait_for_selector('#winOk', timeout=120000)
        e = pg.evaluate('[Board.errors.splice(0), Board.mismatches()]')
        if e[0] or e[1]:
            bad.append([n, 'finale', e])
        print('  bölüm', n, 'tamam', len(bad), [b for b in bad if b[0] == n][:3] or '', flush=True)


main()
