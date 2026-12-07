# Candy Word — devir notu

Svi App Developer'ın kelime oyunu (Word of Wonders tarzı harf çarkı + bulmaca). Android WebView uygulaması.

## Yapı
- Oyunun tamamı `app/src/main/assets/index.html` içinde; uygulama bu sayfayı tam ekran açan bir WebView.
- Klan sistemi Firebase Firestore (anonim oturum) kullanır: ayarlar `app/src/main/assets/fb/config.js`, kurallar `firestore.rules`.
- APK, GitHub Actions'taki "APK derle" iş akışıyla (`.github/workflows/build-apk.yml`) derlenir; imza `keystore/candyword.p12`.

## Son işlemler
- 2026-11-30: Klan sistemi (Firebase), sabit imza ve https üzerinden yükleme eklendi.

## Bekleyen işler
- Firebase `config.js` dolu mu, klan ekranı çalışıyor mu kontrol et.
- Mağaza (Play / App Store) yayını henüz yapılmadı.

## Çalışma kuralları
- Geliştirici adı her yerde tam olarak "Svi App Developer" yazılır.
- Son kaydedilen sürümdeki hiçbir özellik, kullanıcı söylemeden kaldırılmaz.
- Başka uygulamaların Firebase / giriş ayarlarına dokunulmaz.
- Kullanıcıya yalnızca APK dosyası gönderilir (zip/rar yok).
- Her çalışmadan sonra bu dosya güncellenip pushlanır.
