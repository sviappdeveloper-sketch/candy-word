#!/usr/bin/env python3
"""Mağaza ekran görüntüleri (1080x1920). Kullanım: python3 tool/magaza_ekran.py CIKIS_KLASORU"""
import os, sys, shutil
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = 'file://' + ROOT + '/app/src/main/assets/index.html'
OUT = sys.argv[1] if len(sys.argv) > 1 else 'magaza'
os.makedirs(OUT, exist_ok=True)

ILERLEME = """() => { const S = UI.save; S.seen.intro = 1; S.level = 34; S.stars = 81; S.coins = 2460; S.tasks = 9;
  S.lives = 5; S.set.music = false; S.set.sfx = false; Dialog.reset(); UI.goHome(true); Dialog.reset(); }"""


def shot(pg, ad, bekle=900):
    pg.wait_for_timeout(bekle)
    pg.screenshot(path=os.path.join(OUT, ad + '.png'))
    print('çekildi', ad)


def tikla_yazi(pg, yazi):
    return pg.evaluate("""t => { const b = [...document.querySelectorAll('button')].find(x => x.offsetParent && x.textContent.includes(t));
      if (b) { b.click(); return true; } return false; }""", yazi)


def main():
    with sync_playwright() as p:
        kw = {'args': ['--use-gl=swiftshader', '--allow-file-access-from-files']}
        br = p.chromium.launch(**kw)
        ctx = br.new_context(viewport={'width': 360, 'height': 640}, device_scale_factor=3, is_mobile=True, has_touch=True)
        pg = ctx.new_page()
        pg.route('http*://**/*', lambda r: r.abort())
        pg.goto(URL)
        pg.wait_for_function('window.UI && UI.ready', timeout=60000)
        pg.wait_for_timeout(1500)
        adimlar = [
            ('1-ana-ekran', lambda: pg.evaluate(ILERLEME)),
            ('2-sohbet', lambda: pg.evaluate("Dialog.reset(); Dialog.play('intro', null, {clear: true})")),
            ('3-bolum', lambda: (pg.evaluate("Dialog.reset(); UI.goHome(true); Dialog.reset(); UI.startLevel(12)"), pg.wait_for_timeout(1500),
                                 pg.evaluate("Dialog.reset(); var s=document.getElementById('startBtn'); if (s) s.click();"))),
            ('4-harita', lambda: (pg.evaluate("UI.goHome(true); Dialog.reset()"), tikla_yazi(pg, 'Harita'))),
            ('5-ordu', lambda: (pg.evaluate("UI.goHome(true); Dialog.reset()"), tikla_yazi(pg, 'Orduya'))),
            ('6-sirlar', lambda: (pg.evaluate("UI.goHome(true); Dialog.reset()"), tikla_yazi(pg, 'Sır'))),
            ('7-onarim', lambda: (pg.evaluate("UI.goHome(true); Dialog.reset()"), tikla_yazi(pg, 'Onarım'))),
        ]
        for ad, is_ in adimlar:
            try:
                is_()
                shot(pg, ad, 1800)
            except Exception as e:
                print('KALDI', ad, e)
        br.close()


main()
