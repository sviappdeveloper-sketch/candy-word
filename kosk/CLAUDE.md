# Boğaz Kışlası - devir notu
Yetişkinlere yönelik eşleştirme + kışla onarma + orduya hazırlık oyunu (Svi App Developer). Candy Word'den bağımsız; `bogaz-kosku` dalında, `kosk/` klasöründe (eski adı Boğaz Köşkü). Kimlik `com.sviapp.bogazkosku`; deneme APK'sı `.deneme` ekli.
- Sözleşme: `CONTRACT.md` (sonraki sürüm başlıkları öncekileri geçersiz kılar: V7 > V6 > ... ). Core/V3 notları da orada.
- Kod: `js/core.js` kurallar, `js/levels.js` 200 bölüm, `js/board.js` çizim, `js/ui.js` ekranlar, `js/dialogs.js` konuşmalar, `js/events.js` görev/koleksiyon/etkinlik, `js/army.js` Orduya Hazırlık, `js/club.js` Bölük (Firebase). Görseller `art/*.py` ile Blender'da üretilir.
- Yeni bölüm: `node tool/makelevels.js --from=201 --to=400` (açıklaması dosyanın başında). Hedef: zamanla 400, 800, 1000 bölüm.
- Testler: `node tool/test_core.js`, `python3 tool/test_ui.py`, `python3 tool/test_social.py`. `tool/test_rules.js` Firestore emülatörü ister, henüz ÇALIŞTIRILMADI.
- APK: `kosk/app` değişip dala push gelince `kosk-apk.yml` derler, `kosk-N` ön sürümüne koyar. Deneme imzası Actions önbelleğinde (`kosk-deneme-anahtari-v2`); 7 gün kullanılmazsa silinebilir, o zaman eski deneme telefondan kaldırılmalı.
## Kullanıcı kararları
- Çocuksu tasarım yok. Karakterler: Yüzbaşı Salih ve emrindeki Teğmen Muaz; kısa saçlı, tıraşlı, kurgusal yetişkinler. Gerçek kişilerin yüzü kullanılmaz.
- Kışla ve çevresi onarılır (10 yer, 41 görev); silah ve teçhizat hazırlanıp orduya gönderilir. Kan, düşman, gerçek birlik/ülke adı yok.
- 2026-12-25: Salih ve Muaz görselleri yenilendi (kurgusal yetişkinler, metinden üretildi; Canva "Portrait Poster 18x24 in", DAHeuPXMfag). `art/characters.py` çizimleri artık kullanılmıyor; arka plan kesme `art/portre_kes.py`. `muaz_worry`, `muaz_idle` yüzünden türetildi.
- Dikkat: `.salih` sınıfı ana ekran figürünündür ve konuşma sırasında gizlenir; konuşma kutusu `by-salih` / `by-muaz` kullanır.
- 2026-12-25: Her karakterin 27 yüzü var (`img/{salih,muaz}_<ad>.webp`; adlar `dialogs.js` MOODS). Satır biçimi artık `S:laugh|metin`. Yeni yüzler `art/yuz_ifadeleri/` ile, LivePortrait ONNX modeliyle (facefusion-assets GitHub sürümü models-3.0.0, işlemcide çalışır, ücretsiz) sakin portreden üretilir: `ifade.py` ayarlar, `uret.py` üretim, `birlestir.py` gövdeye birleştirme. Modelde `source`/`target` adları ters: `source` = yeni ifade. Oyun içi yuvarlak resim ve sonuç pencereleri `ui.js` FACES ile yüzleri sırayla değiştirir.
- 2026-12-25: "Yedi Lale" gizemi: `js/story.js` (31 buluntu, 42 gizem sohbeti). Onarımdan sonra buluntu kartı çıkar, `Sırlar` düğmesi Sır Defteri'ni açar. Yeni onarım eklenince buraya da buluntu/sohbet yaz; ton: gizem + latife, ipuçları birbirine bağlı. Açık uçlar: yedinci lale, saat üçteki imza, kırk yıl önce yazılmış adlar.
- 2026-12-25: Hikâyenin sonu gerçek tarihe bağlanır (kullanıcı isteği): `STORY.truths`, 1453 kuşatmasından kaynaklı üç kayıt. Son onarımdan sonra On İki Denizci ve ardından Eyüp Sultan (TDV İslâm Ansiklopedisi) oynar; lağımcılar ondan sonraki ilk dokunuşta; hepsi Sır Defteri > Gerçek Tarih'te. Buraya yalnızca kaynağı doğrulanmış olgu yazılır.
- Tahtadaki gizemli eşyalar (`STORY.relics`, 4 takım × 6): 4. bölümden itibaren çift bölümlerde bir hücre parlar, iki temizlemede eşya çıkar. Yalnızca `board.js` çizim katmanında (`setRelic`), motoru ve bölüm dengesini etkilemez.
- Sohbet sınırı (kullanıcı isteği): onarım başına 1 gizem + 1 latife, kazanılan bölüm 1 hak daha verir; sonra Salih alttaki kutuda tek cümle söyler; ana ekranda balon YOK, kullanıcı istemedi (`chatter`, `TALKS`).
- Eldeki eşyalar: `img/<kim>_e_<ad>.webp` katmanı, `img/s_<ad>.webp` kart. Üretim `art/yuz_ifadeleri/`: `esya.py` (Blender), `el.py` (LaMa ile el boşaltma), `ele.py` (ele yerleştirme). Salih'in şaşılığı `ifade.py` içindeki `ea`/`eb` ile düzeltildi; Salih'e yeni yüz üretirken koru.
## Bekleyen
- Bölük için ayrı Firebase projesi: Anonim giriş + Firestore, `firestore.rules` ve indeksler yayınlanacak, `fb/config.js` doldurulacak. Başka uygulamanın projesi kullanılmaz.
- `docs/gizlilik.md` taslağı yayınlanacak; mağaza imzası oluşturulacak.
- 400 bölümle: Revir, Bando Odası, köprü, değirmen, köy çarşısı.
