#!/usr/bin/env python3
"""Bölük ekranını gerçek Firebase'e bağlayıp iki oyuncuyla dener; sonunda hesapları oyunun kendi düğmesiyle siler (GitHub Actions)."""
import functools, http.server, os, sys, threading
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright
import test_social as ts

ROOT = os.path.join(ts.ROOT, 'app/src/main/assets')
OUT = sys.argv[1] if len(sys.argv) > 1 else '.'


class H(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path != '/deneme.html':
            return super().do_GET()
        b = ts.PAGE.replace(ts.ASSETS, '/').encode()
        self.send_response(200); self.send_header('Content-Type', 'text/html; charset=utf-8'); self.end_headers(); self.wfile.write(b)

    def log_message(self, *a):
        pass


srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(H, directory=ROOT))
threading.Thread(target=srv.serve_forever, daemon=True).start()
with sync_playwright() as p:
    br = p.chromium.launch(channel='chrome')
    pages = []

    def click(pg, text):
        # klavye açıkken sekmeler gizlidir
        pg.evaluate('document.activeElement && document.activeElement.blur()'); pg.wait_for_timeout(350)
        pg.locator('.so button:visible', has_text=text).first.click(timeout=15000)

    def say(pg, text):
        pg.wait_for_timeout(3500)
        pg.fill('.so-compose input', text); pg.press('.so-compose input', 'Enter')

    def sees(pg, text):
        try:
            pg.locator('.so', has_text=text).first.wait_for(timeout=15000); return True
        except Exception:
            return False

    try:
        for name in ('Deneme Bir', 'Deneme İki'):
            pg = br.new_context(viewport={'width': 390, 'height': 844}, timezone_id='Europe/Istanbul').new_page()
            pg.on('console', lambda m, n=name: m.type == 'error' and print(n, m.text[:300]))
            pg.goto('http://127.0.0.1:%d/deneme.html' % srv.server_port)
            pg.evaluate("Object.defineProperty(T, 'now', {get: () => Date.now(), set() {}}); use('x', false); open('club')")
            click(pg, 'Kabul ediyorum')
            pg.fill('.so-input', name); click(pg, 'Devam')
            ts.check('gerçek profil ' + name, sees(pg, 'Meydan')); pages.append(pg)
            pg.evaluate('Social.visit()'); ts.check('günlük giriş kaydı ' + name, pg.evaluate('T.u.save.social.club.vDay > 20000'))
        a, b = pages
        click(a, 'Kur'); a.fill('.so-input >> nth=0', 'Deneme Bölüğü'); click(a, 'Herkese açık'); click(a, 'Bölüğü kur')
        a.locator('.so-compose').wait_for(timeout=15000)
        ts.check('gerçek bölük kuruldu', True)
        say(a, 'Bölük deneme mesajı'); ts.check('bölük mesajı', sees(a, 'Bölük deneme mesajı'))
        click(a, 'Meydan'); click(b, 'Meydan')
        say(a, 'Otomatik selam'); ts.check('mesaj karşı telefona canlı düşer', sees(b, 'Otomatik selam'))
        say(b, 'Aleyküm selam'); ts.check('cevap canlı döner', sees(a, 'Aleyküm selam'))
        b.screenshot(path=os.path.join(OUT, 'canli.png'))
        say(b, 'ara beni 0532 123 45 67'); b.wait_for_timeout(1500); ts.check('numara gitmez', '0532' not in a.locator('.so').first.inner_text())
        for t in ('Üyeler', 'Dostlar', 'Ödüller', 'Sıra'):
            click(a, t); a.wait_for_timeout(1500)
        ts.check('sekmeler hatasız', 'kurulamadı' not in a.inner_text('body') and 'yapılamadı' not in a.inner_text('body'), a.inner_text('body')[:300])
    except Exception as e:
        ts.check('akış', False, e)
        for i, pg in enumerate(pages): pg.screenshot(path=os.path.join(OUT, 'hata%d.png' % i))
    for i, pg in enumerate(pages):
        try:
            pg.evaluate('document.activeElement && document.activeElement.blur()'); pg.wait_for_timeout(400)
            for t in ('Üyeler', 'Bölükler', 'Dostlar'):
                if pg.locator('.so button:visible', has_text=t).count():
                    click(pg, t); pg.wait_for_timeout(1500)
                    if pg.locator('.so button:visible', has_text='Profil').count(): break
            click(pg, 'Profil'); click(pg, 'Hesabımı ve verilerimi sil')
            pg.get_by_role('button', name='Sil', exact=True).click(timeout=8000)
            pg.wait_for_function("document.getElementById('toast').textContent.includes('silindi')", timeout=20000)
            ts.check('hesap ve veriler silindi %d' % (i + 1), True)
        except Exception as e:
            ts.check('hesap silme %d' % (i + 1), False, e); pg.screenshot(path=os.path.join(OUT, 'sil%d.png' % i))
print('%d/%d' % (sum(ts.results), len(ts.results)))
sys.exit(0 if all(ts.results) else 1)
