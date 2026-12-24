#!/usr/bin/env python3
"""Boğaz Köşkü arayüz testi (Playwright). Kullanım: python3 tool/test_ui.py [--fuzz]"""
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
        pg.goto(URL)
        pg.wait_for_function('window.UI && UI.ready')
        check('açılış, sayfa hatası yok', not errs, errs)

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

        # onarım görevi
        pg.click('#side_tasks')
        pg.click('#sheetBody [data-t="0"]')
        pg.click('#card [data-a="yes"]')
        pg.wait_for_selector('#cineOk', timeout=20000)
        pg.click('#cineOk')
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
        pg.evaluate('UI.goHome()')

        before = pg.evaluate('JSON.stringify(UI.save)')
        pg.reload()
        pg.wait_for_function('window.UI && UI.ready')
        check('yeniden açınca kayıt duruyor', pg.evaluate('JSON.stringify(UI.save)') == before)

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

        if '--fuzz' in sys.argv:
            fuzz(pg, bad)
        check('tahta çizimi motorla aynı', not bad, bad[:5])
        check('hiç sayfa hatası yok', not errs, errs[:5])
        br.close()
    print('%d/%d' % (sum(results), len(results)))
    sys.exit(0 if all(results) else 1)


def fuzz(pg, bad):
    """20 bölümün her birinde özel taş birleşimleri, güçlendiriciler ve bitiş gösterisi; her eylemden sonra eşitlik denetimi."""
    pairs = [('orb', 'orb'), ('orb', 'bomb'), ('orb', 'arrowH'), ('orb', 'prop'), ('bomb', 'bomb'), ('bomb', 'arrowV'),
             ('arrowH', 'arrowV'), ('prop', 'prop'), ('prop', 'bomb'), ('orb', 'gem')]

    def settle(n, tag):
        idle(pg)
        e = pg.evaluate('[Board.errors.splice(0), UI.game.state==="play" ? Board.mismatches() : []]')
        if e[0] or e[1]:
            bad.append([n, tag, e])

    for n in range(int(os.environ.get('BK_FROM', '1')), 21):
        pg.evaluate("""(n)=>{UI.goHome(); ["hammer","glove","rowblast","shuffle"].forEach(k=>UI.save.inv[k]=99);
            UI.save.streak=n%4; UI.startLevel(n, n*77)}""", n)
        idle(pg)
        # iki farklı özel taş çiftini tahtaya yerleştirip birleştir
        for k in (n, n + 5):
            a, b = pairs[k % len(pairs)]
            ok = pg.evaluate("""([a,b])=>{var g=UI.game; if(g.state!=="play") return false; g.moves=Math.max(g.moves,9);
              var free=(r,c)=>{var x=g.cells[r]&&g.cells[r][c]; return x&&x.piece&&!x.block&&!x.ivy};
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
        print('  bölüm', n, 'tamam', len(bad), flush=True)


main()
