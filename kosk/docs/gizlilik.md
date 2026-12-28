# İstanbul Boğazı - Gizlilik Politikası (TASLAK)

Geliştirici: Svi App Developer · İletişim: iletisim@sviapp.com · Son güncelleme: [yayın tarihi]

## Kısaca
Oyun internet olmadan oynanır. Bölüm aralarında, 10 dakikada en fazla bir kez Google AdMob geçiş reklamı gösterilebilir. Satın alma yoktur. İnternet varsa oyun günde bir kez isimsiz bir **giriş kaydı** gönderir. **Bölük** (çevrim içi) özelliğini açıp topluluk kurallarını kabul ederseniz aşağıdaki diğer veriler de sunucuya gönderilir.

## Telefonunuzda kalan veriler
Oyun ilerlemesi, altın, görevler, koleksiyon, atölye malzemeleri ve sevkiyatlar, etkinlik ilerlemesi, engellediğiniz oyuncuların listesi ve ayarlar cihazınızda saklanır. Telefonunuzda Google yedeklemesi açıksa oyun kaydı kendi Google hesabınızın yedeğine de alınır; böylece yeni telefonda veya yeniden kurulumda geri gelir. Bu yedeğe geliştirici erişemez.

## Reklam
Reklamları Google AdMob sunar. AdMob reklam kimliği, IP adresi, cihaz bilgisi ve reklam etkileşimi gibi verileri işleyebilir: https://policies.google.com/technologies/partner-sites . Reklam kimliğini telefonunuzun Google > Reklamlar ayarından silebilirsiniz. Avrupa Birliği ve İngiltere'de reklamlar başlamadan önce Google'ın izin penceresi açılır; seçiminizi sonradan oyunda Ayarlar > Reklam izinleri ile değiştirebilirsiniz.

## Giriş kaydı (bütün oyuncular)
Kaç kişinin ne sıklıkta oynadığını görmek için sunucuda şunlar tutulur: Firebase'in verdiği rastgele kullanıcı kimliği, ilk ve son giriş zamanı, son 30 günde oynanan günler, toplam gün sayısı ve bulunulan bölüm. Ad, e-posta, telefon, reklam kimliği ya da konum alınmaz. Kaydı yalnızca geliştirici görür; reklam için kullanılmaz. Bölük profili açarsanız bu kayıt takma adınızla birlikte görülebilir.

## Bölük kullanırsanız sunucuda saklananlar
Sunucu: Google Firebase (Authentication ve Cloud Firestore). Bölge: eur3 (Avrupa).

| Veri | İçerik | Kim görebilir |
|---|---|---|
| Adsız hesap | Firebase'in verdiği rastgele kullanıcı kimliği, oluşturma ve son giriş zamanı. E-posta, telefon, ad istenmez. | Geliştirici |
| Profil | Takma ad, seçilen amblem, bölük kimliği, haftalık ve toplam galibiyet sayısı, son galibiyet / mesaj / can isteği / şikâyet zamanı ve son mesaj / şikâyet kimliği (kötüye kullanımı sınırlamak için) | Bölük özelliğini kullanan oyuncular |
| Dost kodu, ihlaller | Rastgele 6 karakterlik dost kodu; son görülme zamanı; argo/küfür ihlali sayısı, zamanı ve yazma yasağının bitişi | Sohbet özelliğini kullanan oyuncular |
| Meydan | Herkese açık mesaj metni, takma ad, amblem, zaman, şikâyet işaretleri. 3 günden eski mesajlar silinir. | Sohbet özelliğini kullanan bütün oyuncular |
| Dostluk | İki oyuncunun kimliği, istek ve onay durumu, günlük can armağanı | Yalnızca o iki oyuncu |
| Bölük | Ad, açıklama, amblem, katılım türü, komutanın kimliği, üye sayısı, haftalık puan, son çıkarılan üyenin kimliği, oluşturma zamanı | Bölük özelliğini kullanan oyuncular |
| Üyelik | Takma ad, amblem, görev (Bölük Komutanı, Çavuş, Er), haftalık galibiyet, katılma ve son galibiyet zamanı, sandık alınan hafta | O bölüğün üyeleri |
| Katılma isteği | Takma ad, amblem, onay durumu, zaman | İsteyen, komutan ve çavuşlar |
| Çıkarılan üye kaydı | Kimlik, çıkaran kişinin kimliği, zaman | İlgili oyuncu, komutan ve çavuşlar |
| Sohbet | Mesaj metni, can isteği ve yardım edenlerin kimlikleri, armağan bildirimi, takma ad, amblem, zaman | O bölüğün üyeleri |
| Şikâyet | Şikâyet eden ve edilen kimlik, bölük ve mesaj kimliği, şikâyet edilen metin, zaman | Yalnızca geliştirici |

Google, hizmeti sunarken IP adresi gibi teknik bilgileri kendi koşullarına göre işler: https://firebase.google.com/support/privacy
Veriler Google'ın yurt dışındaki sunucularında işlenebilir.

## Amaç
Oyuncu sayısı ve oynama sıklığını ölçme, Bölük, sohbet, can yardımlaşması, sıralama ve topluluk güvenliği. Bölük verileri satılmaz, reklam için kullanılmaz.

## Güvenlik ve sohbet
Mesajlar uçtan uca şifreli değildir; bağlantı sırasında HTTPS ile korunur. Geliştirici, şikâyetleri incelemek için mesajlara erişebilir. Argo, küfür, bağlantı, e-posta ve telefon numarası süzgeci vardır; kesin değildir. Argo ve küfürde uyarı, sonra 10 dakika, 1 saat, 1 gün ve 7 gün yazma yasağı uygulanır. Mesajı veya oyuncuyu şikâyet edebilir, oyuncuyu engelleyebilirsiniz.

## Silme
Bölük > Üyeler veya Bölük bul > Profil > "Hesabımı ve verilerimi sil" ile: profiliniz, üyeliğiniz, katılma istekleriniz, bulunduğunuz bölükteki ve Meydan’daki mesajlarınız, dostluklarınız, giriş kaydınız ve adsız hesabınız silinir. Oynamaya devam ederseniz ertesi gün yeni bir isimsiz giriş kaydı açılır. Şunlar kalabilir ve istek üzerine silinir:
- daha önce ayrıldığınız bölüklerdeki eski mesajlar,
- hakkınızda veya sizin yaptığınız şikâyet kayıtları,
- çıkarılmış üye kayıtları ve can yardımlarındaki kimliğiniz,
- tamamen kapanan bölüklerin artık kimsenin okuyamadığı mesajları.

Uygulamaya erişemiyorsanız takma adınızı ve bölük adınızı iletisim@sviapp.com adresine yazın.

## Saklama süresi
Hesabınızı silene kadar. Mesajlar ve şikâyetler için otomatik silme süresi henüz tanımlanmadı. [Yayından önce karar verilmeli.]

## Çocuklar
Oyun yetişkinlere yöneliktir. Bölük özelliği 13 yaşından küçükler için değildir.

## Haklarınız (KVKK md. 11 / GDPR)
Verilerinize erişme, düzeltme, silme ve itiraz için iletisim@sviapp.com adresine yazabilirsiniz.
