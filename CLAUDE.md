# Candy Word — devir notu

Svi App Developer'ın kelime oyunu (Word of Wonders tarzı harf çarkı + bulmaca). Android WebView uygulaması.

## Yapı
- Oyunun tamamı `app/src/main/assets/index.html` içinde; uygulama bu sayfayı tam ekran açan bir WebView.
- Klan sistemi Firebase Firestore (anonim oturum) kullanır: ayarlar `app/src/main/assets/fb/config.js`, kurallar `firestore.rules`.
- APK, GitHub Actions'taki "APK derle" iş akışıyla (`.github/workflows/build-apk.yml`) derlenir; imza anahtarı repoda değil: GitHub secret'ları `CANDYWORD_KEYSTORE_B64` (p12'nin base64'ü) ve `CANDYWORD_KEYSTORE_PASSWORD`; iş akışı derlemede `keystore/upload.p12` oluşturup sonra siler. Alias: candyword.

## Son işlemler
- 2026-12-24: İmza secret'ları hâlâ eklenmediği için `build-apk.yml` duruyor. `deneme-apk.yml` eklendi: `royal-tasarim` dalına push gelince `com.candyword.game.deneme` kimlikli deneme APK'sı `deneme-N` ön sürümü olarak çıkar. Kullanıcı ilk tasarımı çocuksu buldu; yetişkinlere uygun tarz önerildi, onay bekleniyor.
- 2026-12-24: `royal-tasarim` dalında yeni görünüm (1. aşama): Blender ile çizilen 3D taşlar, Prenses Lila karakteri, arka planlar (`assets/img/`, üreten kod `art/`), yeni ana menü ve oyun ekranı. Oyun kuralları ve kayıtlar değişmedi. Bulmaca, klan ve lobi ekranları ile yeni özellikler sırada; kullanıcı onayı bekleniyor.
- 2026-12-07: Otomatik test eklendi (`tool/test_oyun.py`, Playwright, 7 kontrol, dış istekler engelli; Gemini'nin görevi, PR #2). `build-apk.yml` artık derlemeden önce testi çalıştırıyor; test kalırsa APK üretilmez.
- 2026-12-07: Gemini işçi düzeni kuruldu: `AGENTS.md`, `GEMINI.md`, `docs/ARCHITECTURE.md` eklendi. Claude mimar; işler `gemini-task` etiketli issue olarak (İngilizce) açılır, Gemini/Jules `gemini/` ile başlayan dalda PR açar, Claude inceler, kullanıcı birleştirir. Mimari değişince `docs/ARCHITECTURE.md` de güncellenir.
- 2026-12-07: Açık repoda duran eski imza anahtarı (candyword.p12, şifresi build.gradle'da açıktı) kaldırıldı; yeni anahtar üretildi ve GitHub secret'larına taşındı. Eski anahtar artık kullanılmıyor (git geçmişinde açık kaldığı için).
- 2026-11-30: Klan sistemi (Firebase), sabit imza ve https üzerinden yükleme eklendi.

## Bekleyen işler
- Kullanıcı iki secret'ı GitHub'a ekleyince derlemeyi elle çalıştır (Actions > APK derle > Run workflow) ve APK'yı kontrol et.
- Eski imzayla kurulmuş APK güncellenmez: telefonda bir kez silip yeni APK kurulmalı.
- Firebase `config.js` dolu mu, klan ekranı çalışıyor mu kontrol et.
- Mağaza (Play / App Store) yayını henüz yapılmadı.

## Çalışma kuralları
- Geliştirici adı her yerde tam olarak "Svi App Developer" yazılır.
- Son kaydedilen sürümdeki hiçbir özellik, kullanıcı söylemeden kaldırılmaz.
- Başka uygulamaların Firebase / giriş ayarlarına dokunulmaz.
- Kullanıcıya yalnızca APK dosyası gönderilir (zip/rar yok).
- Her çalışmadan sonra bu dosya güncellenip pushlanır.
