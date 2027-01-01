# İstanbul Boğazı - App Store

- Metinler ve inceleme notu: `metadata.json`. Ekran görüntüleri (6.9", 1320x2868): `ekran-goruntuleri/`.
- Yazmak için `tetik.txt` dosyasını değiştirip `bogaz-kosku` dalına gönder (`kosk-asc.yml`). İlk satır `evet` ise Apple incelemesine de gönderir.
- Derleme: `kosk/ios/tetik.txt` değişince `kosk-ios.yml` TestFlight'a yükler.

## App Privacy formu (App Store Connect > Uygulama Gizliliği, API ile doldurulamaz)
Veri toplanıyor mu: **Evet**.
- **Tanımlayıcılar > Kullanıcı Kimliği** (Firebase adsız kimlik, yalnız Bölük/Meydan kullananlar): Uygulama İşlevselliği. Kimliğe bağlı: Hayır. İzleme: Hayır.
- **Tanımlayıcılar > Aygıt Kimliği** (AdMob): Üçüncü Taraf Reklamcılık. Kimliğe bağlı: Hayır. İzleme: Hayır.
- **Kullanıcı İçeriği > Diğer Kullanıcı İçeriği** (takma ad, sohbet mesajları): Uygulama İşlevselliği. Kimliğe bağlı: Hayır. İzleme: Hayır.
- **Kullanım Verileri > Ürün Etkileşimi** (AdMob reklam etkileşimi): Üçüncü Taraf Reklamcılık. Kimliğe bağlı: Hayır. İzleme: Hayır.
- **Tanılama > Kilitlenme Verileri** (AdMob SDK): Üçüncü Taraf Reklamcılık. Kimliğe bağlı: Hayır. İzleme: Hayır.
- **Konum > Kaba Konum** (AdMob, IP'den): Üçüncü Taraf Reklamcılık. Kimliğe bağlı: Hayır. İzleme: Hayır.
Sonra **Yayımla**.
