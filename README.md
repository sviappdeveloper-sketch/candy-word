# Candy Word – Android projesi

Oyunun tamamı `app/src/main/assets/index.html` içinde. Uygulama bu sayfayı tam ekran açan bir WebView'dir. İnternet gerekmez, yazı tipleri ve sesler dosyanın içindedir. Online düello bu sürümde yoktur.

## APK'yı almanın iki yolu

**A) Android Studio ile**
1. Klasörü Android Studio'da aç (File → Open).
2. Gradle eşitlemesi bitince: Build → Build App Bundle(s) / APK(s) → Build APK(s) (imza için `keystore/upload.p12` ve `CANDYWORD_KEYSTORE_PASSWORD` ortam değişkeni gerekir).
3. APK: `app/build/outputs/apk/`.

**B) GitHub ile (bilgisayara bir şey kurmadan)**
1. Bu klasörü yeni bir GitHub deposuna yükle.
2. Actions sekmesinde "APK derle" kendiliğinden çalışır.
3. Bitince çalıştırmanın sayfasındaki **CandyWord-apk** dosyasını indir, zipten çıkar, telefona at ve kur
   (telefonda "bilinmeyen kaynaklardan yükleme" izni istenir).

Oyunu güncellemek için yalnızca `index.html` dosyasını değiştirmen yeterli.

## Klanlar (Firebase)

Klan sistemi Firebase Firestore kullanır. Açmak için:

1. Firebase projesinde bir **Web uygulaması** ekle ve `firebaseConfig` değerlerini `app/src/main/assets/fb/config.js` dosyasına yaz:
   `window.CW_FB={apiKey:"…",authDomain:"…",projectId:"…",appId:"…"};`
2. Authentication → **Anonim** oturum açmayı etkinleştir.
3. Firestore Database oluştur ve `firestore.rules` dosyasındaki kuralları yayınla.

`config.js` boşken klan ekranı "Klan sunucusu henüz kurulmadı" der, oyunun geri kalanı çalışır.

## İmza

APK'lar `keystore/candyword.p12` ile imzalanır, böylece yeni sürüm eskisinin üstüne kurulur. Play Store'a yüklemeden önce gizli tutulan ayrı bir anahtara geçilmeli.
