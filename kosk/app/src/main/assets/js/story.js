/* İstanbul Boğazı - Yedi Lale gizemi (yalnızca veri). Global: STORY
   finds[görev no] = onarımdan sonra çıkan buluntu: { art: eşya, title, note, lines }  (oda bitiren görevlerde buluntu yok, oranın DIALOGS.places sahnesi var)
   talks[biten görev sayısı] = o noktada Salih'e dokununca açılan gizem sohbeti. Satır biçimi dialogs.js ile aynı.
   Eşya adları: img/s_<ad>.webp (kart), img/salih_e_<ad>.webp ya da img/muaz_e_<ad>.webp (elde). */
(function (root) {
'use strict';
var f = {}, t = [];
t[0] = ['S:mystery|Bu kışla bir gecede boşalmış. Çaylar bardakta, saat üçe on kala kalmış.', 'M:scared|Hayalet olmasın komutanım?', 'S:smirk|Hayalet menteşe sökmez Muaz.', 'M:shy|O bendim.'];

/* 1. Karargâh Salonu */
f[0] = { art: 'kutu', title: 'Laleli Kutu', note: 'Kapağının altında ince bir yazı: “Yedi lale bir kapı açar.”', lines: [
  'M:surprised|Komutanım, döşemenin altından bir kutu çıktı! Üstünde iki lale var.', 'S:think|Kilitli. Anahtarı da yanında değil tabii.', 'M:shy|Salladım, içinde bir şey tıkırdıyor. Belki hazine, belki eski bir leblebi.', 'S:smirk|Leblebiyse sana zimmetliyorum.'] };
t[1] = ['S:mystery|Yedi lale bir kapı açar... Hangi kapı?', 'M:explain|Buradaki kapıların yarısı zaten elimde kaldı komutanım. Menteşesiyle.', 'S:stern|Kalan yarısına dokunma. Aradığımız, henüz görmediğimiz bir kapı.'];
f[1] = { art: 'mektup', title: 'Perdedeki Mektup', note: '“Perdeyi açan ışığı bulur. Işığı bulan beni de bulur. — E.”', lines: [
  'M:shocked|Perdenin astarına bir mektup dikilmiş komutanım!', 'S:explain|Dikişler düzgün. Aceleyle değil, özenle saklanmış.', 'M:doubt|İmza yalnızca “E.” Ekrem mi, Emine mi, Enginar mı?', 'S:eyeroll|Enginar mektup yazmaz Muaz.'] };
t[2] = ['M:think|Komutanım, E harfiyle başlayan herkesi yazdım. Liste dört sayfa.', 'S:doubt|En başta neden “Ekmek” var?', 'M:shy|Acıkmıştım.', 'S:mystery|“Işığı bulan beni bulur” demiş. Demek sıradaki iz ışığın yanında.'];
f[2] = { art: 'mum', title: 'Sıcak Mum', note: 'Yıllardır kapalı salonda bulundu. Fitili hâlâ ılık.', lines: [
  'S:stern|Avizenin üstünde bir mum buldum. Muaz, sen mi yaktın?', 'M:scared|Ben oraya yetişemem ki komutanım. Merdiven de bende değildi.', 'S:think|Fitili ılık. Yani dün gece burada biri vardı.', 'M:cringe|Biri mi? Bu gece kapıyı içeriden, dışarıdan, bir de yandan kilitlerim.'] };
t[3] = ['M:mystery|Dün gece nöbette ayak sesi duydum. Tık... tık... tık...', 'S:doubt|Peşinden gittin mi?', 'M:shy|Gittim, kendi çizmemmiş. Ama ben durdum, ses durmadı.', 'S:stern|İşte bunu baştan söyleyecektin.'];
f[3] = { art: 'anahtar', title: 'Kurumlu Anahtar', note: 'Ucundaki kâğıtta: “Kapımı arama. Hazır olunca o seni bulur.”', lines: [
  'M:grin|Şöminenin tuğlası oynadı, arkasından anahtar düştü! Tam kafama.', 'S:worry|Bir şey oldu mu?', 'M:proud|Anahtara mı? Yok, sapasağlam.', 'S:think|Laleli kutunun kilidine uymuyor. Demek bizi başka bir kilit bekliyor.'] };
t[4] = ['M:explain|Anahtarı her kilitte denedim: kiler, dolap, sandık... kedinin tasması.', 'S:cringe|Kedinin tasmasında kilit mi var?', 'M:sad|Yokmuş. Kedi bunu tırnağıyla anlattı.'];
t[5] = ['S:mystery|Boş zarf, ılık mum, yedi lale. Üçü birbirini tanıyor gibi.', 'M:dream|Belki mektup görünmez mürekkeple yazılmıştır.', 'S:doubt|Zarfı neden limonlu çaya batırdın Muaz?', 'M:shy|Bilim için komutanım. Bir de susamıştım.'];

/* 2. Koğuş */
f[5] = { art: 'kumsaati', title: 'On Dakikalık Kum', note: 'Tabanında bir yazı: “Saat susunca beni çevir.”', lines: [
  'M:doubt|Pervazda kum saati var. Bir saattir bakıyorum, kum hiç akmıyor.', 'S:eyeroll|Yan yatırmışsın Muaz.', 'M:laugh|Ha! Şimdi aktı.', 'S:think|Dur, altında yazı var. İşte bu şaka değil.'] };
t[6] = ['S:explain|Kuledeki saat üçe on kala durmuş. Bu kum saati de tam on dakikalık.', 'M:shocked|Yani biri son on dakikayı saklamış!', 'S:dream|Güzel dedin. Not al bunu.', 'M:sleepy|Alırdım ama kumu izlerken uyuyakalmışım.'];
f[6] = { art: 'defter', title: 'Nöbet Defteri', note: 'Yıllardır her gece aynı kayıt: “03.00, nöbet tamam.” Son satır dün geceye ait.', lines: [
  'M:scared|Nöbet defterini buldum. Her gece saat üçte imza atılmış.', 'S:explain|Eski kayıt işte. Titiz bir askermiş.', 'M:shocked|Son imza dün gece.', 'S:shocked|...Muaz, kapıyı kapat.'] };
t[7] = ['M:doubt|İmzayı inceledim komutanım. Bir lale çizimi, yanında da çay lekesi.', 'S:stern|Çay lekesi senin olabilir mi?', 'M:proud|Olamaz. Bu leke açık çaydan. Ben öyle çay demlemem.', 'S:laugh|İlk kez bir delil seni akladı.'];
f[7] = { art: 'durbun', title: 'Borudaki Dürbün', note: 'Gövdesine kazınmış: “Kuleye değil, kulenin gölgesine bak.”', lines: [
  'M:cringe|Soba niye tütüyormuş, anladık: borunun içinde dürbün varmış!', 'S:surprised|Camı tertemiz. Biri bunu yakın zamanda silmiş.', 'M:smirk|Baktım, karşı kıyıdaki simitçiyi gördüm. Simitçi de bana baktı.', 'S:explain|Asıl yazıya bak: kulenin gölgesini izleyecekmişiz.'] };
t[8] = ['S:think|Gölgeyi izledim. Öğleden sonra üçte avlunun ortasına düşüyor.', 'M:explain|Ben de izledim. Bana düştü, çünkü önünde duruyordum.', 'S:eyeroll|Her iz üçü gösteriyor: gölge üçte, imza üçte...', 'M:shy|Dün yediğim börek de üçtü komutanım.'];
t[9] = ['M:dream|Çocuk çizimindeki kulenin yanında küçük bir kız var. Elinde lale.', 'S:think|Kışlada bir çocuk... Demek “E.” asker olmayabilir.', 'M:surprised|Kızın yanında kedi de var! Aynı bizimki. Aynı somurtkanlık.', 'S:smirk|O somurtkanlık soydan geçiyor demek.'];

/* 3. Yemekhane */
f[9] = { art: 'mektup', title: 'Tersten Yazılmış Tarif', note: 'Aynada okunuyor: “Üç ölçü sabır, bir ölçü cesaret. Kazanın altına bak.”', lines: [
  'M:think|Çininin arkasından yemek tarifi çıktı ama tek kelime anlamadım.', 'S:explain|Çünkü ters yazılmış. Aynaya tut.', 'M:surprised|“Üç ölçü sabır, bir ölçü cesaret, kazanın altına bak.” Tuzu yazmamış!', 'S:laugh|Bu yemek değil Muaz, bu bir davet.'] };
t[10] = ['M:sad|Tarifi yine de denedim komutanım. Sabır çabuk bitti.', 'S:doubt|Tencerede ne var peki?', 'M:proud|Cesaret. Tadına bakacak birini arıyorum.', 'S:aside|Kedi nerede? Az önce buradaydı.'];
f[10] = { art: 'simit', title: 'Taze Simit', note: 'Kilitli mutfakta, kazanın altında. Hâlâ sıcak. Peçetesinde küçük bir lale.', lines: [
  'M:shocked|Kazanın altında simit var komutanım. Hem de sıcacık!', 'S:stern|Mutfak dün akşamdan beri kilitliydi. Anahtar da bende.', 'M:think|Bu bir delil. Dikkatle incelenmeli.', 'S:angry|Muaz. Delili yeme.'] };
t[11] = ['S:stern|Muaz, delil nerede?', 'M:shy|İnceleme sırasında... eksildi komutanım.', 'S:eyeroll|Bari bir şey öğrendin mi?', 'M:explain|Susamı bol. Bizim simitçinin değil, eski limandaki fırının.', 'S:surprised|Bak bu işe yarar. Misafirimiz liman tarafından geliyor.'];
f[11] = { art: 'foto', title: 'Eski Fotoğraf', note: 'Altı asker, bir kule, bir kedi. Arkasında: “Yedinci kişi resmi çekendi.”', lines: [
  'M:grin|Masanın gizli gözünden fotoğraf çıktı. Altı asker, bir de bizim kedi!', 'S:think|Bu resim kırk yıllık Muaz. Kedi bizimki olamaz.', 'M:doubt|Gösterdim. Kendini tanıdı, kuyruğunu dikti.', 'S:mystery|Arkasını çevir: “Yedinci kişi resmi çekendi.” Yedi lale, yedi kişi...'] };
t[12] = ['M:think|Belki her biri bir lale saklamıştır komutanım. Yedinciyi de resmi çeken.', 'S:surprised|Muaz, bu gerçekten iyi bir fikir.', 'M:laugh|Kedinindi aslında. Ben çevirdim.'];
t[13] = ['S:explain|“Yarın kazan kurulmayacak.” Aşçı, gideceklerini bir gün önceden biliyormuş.', 'M:worry|Altında başka kalemle bir satır daha var: “Ben kaldım.”', 'S:stern|Kim kalmış?', 'M:scared|Yazmıyor. Yanına bir kaşık çizmiş, o kadar.'];

/* 4. Talim Avlusu */
f[13] = { art: 'lale', title: 'Birinci Lale', note: 'Pirinçten, avuç içi kadar. Arkasında “1/7” yazıyor.', lines: [
  'M:shocked|Taşın altında bir şey parlıyor komutanım. Bir lale! Pirinçten!', 'S:happy|Yedide bir! Kulenin gölgesi tam buraya düşüyordu.', 'M:proud|Yani ilk laleyi ben buldum.', 'S:smirk|Taşı ayağına düşürdün, altından çıktı.', 'M:sad|Her buluşun bir bedeli var komutanım.'] };
t[14] = ['S:think|Lale, kutunun kapağındaki yuvaya oturdu. Yedi yuva var, altısı boş.', 'M:grin|Kaldı beş!', 'S:eyeroll|Altı Muaz.', 'M:shy|Moral olsun diye indirimli söyledim.'];
f[14] = { art: 'sise', title: 'Kemerdeki Şişe', note: '“Bunu okuyorsan kemer yıkılmamış. Ustaya selam, sana merak düşer. — E.”', lines: [
  'M:surprised|Kilit taşının içinden şişe çıktı. Kemere şişe konur mu?', 'S:laugh|Mesaj konacaksa konur. Dinle: “Bunu okuyorsan kemer yıkılmamış.”', 'M:worry|Ya yıkılsaydı?', 'S:smirk|O zaman okuyan da olmazdı. Şakacı biriymiş bu E.'] };
t[15] = ['M:explain|Ben de bir şişeye mektup koyup denize attım: “Kimsin?” yazdım.', 'S:worry|Hangi şişeye?', 'M:shy|Sizin şerbet şişesine. Biraz da şerbet bıraktım, ayıp olmasın.', 'S:dream|Bakalım denizden cevap gelecek mi.'];
f[15] = { art: 'sancak', title: 'İçi İşlemeli Flama', note: 'Astarına iplikle bir yol işlenmiş: çınar, harita odası, deniz.', lines: [
  'M:cringe|Parkur ipine bir bez dolanmıştı. Çektim, ben de dolandım.', 'S:surprised|Bez değil bu, flama. Astarına bir yol işlenmiş.', 'M:think|Çınar, harita odası, sonra deniz. Nakıştan harita!', 'S:proud|Birisi sırrını kâğıda değil, ipliğe emanet etmiş.'] };
t[16] = ['M:explain|Nakışı inceledim komutanım. Sol elle işlenmiş.', 'S:surprised|Nereden anladın?', 'M:proud|Annem solaktır. Onun ilmekleri de böyle ters bakar.', 'S:happy|Aferin. Öyleyse solak birini arıyoruz.', 'M:aside|Kedi de sol patiyle vuruyor. Yalnızca söylüyorum.'];
t[17] = ['S:think|Çınardaki tarih fotoğraftakiyle aynı. Altında da çizikler var.', 'M:surprised|Her yıl bir çizik! En sonuncusu bu yılın, daha taze.', 'S:stern|Saydın mı?', 'M:shy|Otuz sekizde kedi koluma yattı. Baştan alıyorum.'];

/* 5. Harita Odası */
f[17] = { art: 'ferman', title: 'Mühürlü Ferman', note: '“Lalelerin altısı kapıyı açar, yedincisi kapatır. Sonuncuyu sona bırakın.”', lines: [
  'M:grin|Paftaların arasında kurdeleli bir rulo! Doğum gününüz müydü komutanım?', 'S:mystery|Mühürlü ferman: “Altısı kapıyı açar, yedincisi kapatır.”', 'M:worry|Yedincisi neyi kapatıyor?', 'S:think|Yazı orada kesiliyor. Kâğıt bile çekinmiş gibi.'] };
t[18] = ['M:think|Belki yedincisi çok konuşanın ağzını kapatıyordur.', 'S:smirk|Öyleyse önce onu bulalım.', 'M:sad|Kendi kaleme gol attım galiba.'];
f[18] = { art: 'pusula', title: 'İnatçı Pusula', note: 'Kuzeyi göstermiyor. Ne yana dönerseniz dönün, saat kulesini gösteriyor.', lines: [
  'M:doubt|Bu pusula bozuk komutanım. Kuzey diye hep kuleyi gösteriyor.', 'S:explain|Belki bozuk değildir. Belki bize kuzeyden önemli bir şey gösteriyordur.', 'M:laugh|Ben bir keresinde kuzeyi bulamamıştım.', 'S:eyeroll|Biliyorum. Seni üç gün güneyde aradık.'] };
t[19] = ['S:think|Kulenin altında büyük bir demir kütlesi olmalı. İğneyi o çekiyor.', 'M:scared|Ya da kule bizi çağırıyor.', 'S:smirk|İkisi de olabilir. Ama demirden korkmak daha kolay.'];
f[19] = { art: 'mektup', title: 'Gece Telgrafı', note: '“ÇAY İÇİN TEŞEKKÜRLER. BİRAZ KOYUYDU.” Gönderildiği yer: bu binanın içi.', lines: [
  'M:shocked|Telgraf geldi! “Çay için teşekkürler. Biraz koyuydu.”', 'S:laugh|Sonunda bana hak veren biri çıktı.', 'M:scared|Komutanım... hat yalnızca kışlanın içinde çalışıyor.', 'S:shocked|Yani bunu yazan, içeride.'] };
t[20] = ['M:explain|Cevap yazdım: “Açık çay isteyenler dilekçe versin.”', 'S:doubt|Karşılık geldi mi?', 'M:shocked|Geldi: “Dilekçem çaydanlığın altında.” Baktım, gerçekten oradaydı!', 'S:laugh|Kim olduğunu bilmiyorum ama sevmeye başladım.'];
t[21] = ['S:explain|Garnizon limana taşınmış. Ama biri geceleri buraya dönüyor.', 'M:think|Kapılar kilitli, pencereler sağlam. Duvardan mı geçiyor?', 'S:think|Duvardan değil. Belki altından.', 'M:scared|Ben artık halının kenarından yürüyeceğim komutanım.'];

/* 6. Demirhane */
f[21] = { art: 'cark', title: 'Kayıp Çark', note: 'On sekiz dişli. Kule saatinin eksik parçası, ocağın küllerine gömülmüş.', lines: [
  'M:surprised|Küllerin içinden çark çıktı! On sekiz dişi var, hepsi sağlam.', 'S:explain|Kule saatinin çarkı bu. Saat bozulmamış Muaz, biri bilerek susturmuş.', 'M:worry|İnsan saati niye susturur?', 'S:think|Belki o anın geçmesini istememiştir.'] };
t[22] = ['M:dream|Çarkı yastığımın altına koydum komutanım. Güvende olsun.', 'S:doubt|Uyuyabildin mi?', 'M:sleepy|Uyudum ama saat başı uyandım.', 'S:laugh|Demek ki çalışıyor.'];
f[22] = { art: 'tokmak', title: 'H.A. Tokmağı', note: 'Sapında “H.A.” harfleri var. Yakın zamanda yağlanmış.', lines: [
  'S:think|Örsün yanında bir tokmak vardı. Sapı yeni yağlanmış.', 'M:shocked|Gece gelen misafir tamirat mı yapıyor komutanım?', 'S:explain|Kırık kapı bu sabah sağlamdı. Seni tebrik edecektim.', 'M:shy|Ben de sizi edecektim. Utandım, söyleyemedim.'] };
t[23] = ['M:explain|Misafire not bıraktım: “Merdiven de gıcırdıyor.”', 'S:doubt|Misafire iş mi verdin?', 'M:grin|Sabah merdiven susmuştu komutanım!', 'S:smirk|Yarın da çatıyı yazarsın.'];
f[23] = { art: 'defter', title: 'Usta Defteri', note: 'Son sayfada bir kapı çizimi. Kolu yok, kilidi yok; altı lale yuvası var.', lines: [
  'M:think|Ustanın defterinde bir kapı çizimi var. Ne kolu var ne kilidi.', 'S:surprised|Altı lale yuvası var. Fermandaki kapı bu!', 'M:doubt|Peki nerede bu kapı?', 'S:explain|Kenarında tek bir not: “Zamanın altında.”'] };
t[24] = ['S:think|“Zamanın altında...” Kum saatinin altı mı, kulenin altı mı?', 'M:explain|Duvar saatinin altına baktım. Toz vardı. Biraz da ben vardım.', 'S:laugh|Kuleye varınca yanına fener al.'];
t[25] = ['M:surprised|H.A., Halil Ağabey demek. Tokmak da onun!', 'S:think|Ama sapındaki el izi küçük. Halil Komutan iri yarıymış.', 'M:think|Küçük elli, solak, çayı açık içen biri...', 'S:smirk|Seni eledik işte. Üçünden de.'];

/* 7. Ahır */
f[25] = { art: 'lale', title: 'İkinci Lale', note: 'Kırlangıç yuvasının dibinde, kirişe çakılı. Arkasında “2/7”.', lines: [
  'M:proud|İkinci lale kirişteymiş! Kırlangıçlar dibine yuva yapmış.', 'S:worry|Yuvayı bozmadın değil mi?', 'M:smile|Bozar mıyım? Laleyi aldım, yerine düğme bıraktım. Takas ettik.', 'S:happy|Dürüst ticaret. Aferin.'] };
t[26] = ['M:sad|Komutanım, düğmem eksik diye teftişte kalır mıyım?', 'S:smirk|Gerekçeni yaz: “Kırlangıca borç.”', 'M:laugh|O da makbuzu omzuma bıraktı. Neyse, yıkadım.'];
f[26] = { art: 'gemi', title: 'Elif’in Gemisi', note: 'Gövdesinde “ELİF”. Altında küçücük bir yazı: “Dönünce birlikte yüzdürürüz.”', lines: [
  'M:surprised|Samanların içinde oyuncak gemi! Üstünde “ELİF” yazıyor!', 'S:shocked|E. harfi... Muaz, E. bir çocukmuş.', 'M:dream|Altında da var: “Dönünce birlikte yüzdürürüz.”', 'S:sad|Birine söz verilmiş. Kırk yıllık bir söz.'] };
t[27] = ['M:think|Elif o zaman çocuksa, şimdi...', 'S:explain|Kocaman kadındır. Belki sözü hâlâ hatırlıyordur.', 'M:shy|Gemiyi leğende denedim. Gemi yüzdü, ben battım.', 'S:smile|Kurula ve iyi sakla. Sahibi gelecek.'];
f[27] = { art: 'fener', title: 'Heybedeki Fener', note: 'Yağı dolu, camı silinmiş. Kulpunda kurumuş deniz tuzu var.', lines: [
  'M:explain|Heybeden fener çıktı. Yağı dolu, camı tertemiz.', 'S:think|Kulpunda tuz var. Bunu taşıyan deniz kenarından geliyor.', 'M:shocked|Gece avluda gördüğüm ışık buymuş! Yıldız kaydı sanıp dilek tutmuştum.', 'S:doubt|Ne diledin?', 'M:shy|Gece kimse gelmesin diye.'] };
t[28] = ['S:explain|Dün gece feneri yerine bıraktık. Almaya gelen oldu mu?', 'M:proud|Sabaha kadar gözümü kırpmadım komutanım!', 'S:doubt|Üstündeki battaniye kimin peki?', 'M:shocked|...Benim değil. Biri üstümü örtmüş!', 'S:laugh|Misafirimiz senden iyi nöbet tutuyor.'];
t[29] = ['S:think|Komutan kuleye bir mektup bırakmış. Zarfı bizde, kendisi orada.', 'M:grin|Zarf önden gelmiş, mektup yavaş yürüyor!', 'S:explain|Az kaldı. Önce tophane, sonra kule.', 'M:dream|Şapkam da kuledeyse bu dosya kapanır.'];

/* 8. Tophane */
f[29] = { art: 'can', title: 'Dilsiz Çan', note: 'Dökülmüş ama hiç çalınmamış. İçinde: “Beni eve dönen çalsın.”', lines: [
  'M:surprised|Fırının içinde bir çan var! Hiç çalınmamış.', 'S:explain|İçini oku: “Beni eve dönen çalsın.”', 'M:grin|Ben her akşam koğuşa dönüyorum komutanım. Çalayım mı?', 'S:stern|Elini çek Muaz.'] };
t[30] = ['M:shy|Çana yanlışlıkla dirseğim değdi. Kısacık bir “tın” dedi.', 'S:worry|Sonra?', 'M:shocked|Denizden cevap geldi komutanım. Bir “tın” daha.', 'S:shocked|...Demek bu çanın bir eşi var.'];
f[30] = { art: 'lale', title: 'İkiz Laleler', note: 'Aynı kalıptan çıkmış iki kardeş: “3/7” ve “4/7”.', lines: [
  'M:grin|Kalıbı açtım, iki lale birden çıktı! Çift sarılı yumurta gibi.', 'S:happy|Üç ve dört. Yarıyı geçtik.', 'M:think|Kalıbın kumunda ayak izi de var. Küçük. Yanında pati izi.', 'S:surprised|Kedi misafiri tanıyor. Bize de söylemiyor!'] };
t[31] = ['M:stern|Kediyi sorguya çektim komutanım.', 'S:doubt|Konuştu mu?', 'M:sad|Önce sustu, sonra esnedi, sonra dosyanın üstüne yattı.', 'S:smirk|Tecrübeli. Ağzından laf alamazsın.'];
f[31] = { art: 'mektup', title: 'Namludaki Mektup', note: '“Toplar sussun, saat konuşsun. Kapı, siz hazır olunca görünür. — Halil”', lines: [
  'M:shocked|Topun namlusundan mektup çıktı komutanım!', 'S:mystery|Halil Komutan’ın yazısı: “Toplar sussun, saat konuşsun.”', 'M:smile|Topu posta kutusu yapmışlar. Gideni de hızlı olur.', 'S:laugh|Cevabı öyle gönderme Muaz.'] };
t[32] = ['S:mystery|Bu mektup boş zarfa tam uyuyor. Ama ikinci sayfası eksik.', 'M:think|Eksik sayfa kulede olmasın?', 'S:happy|Giderek iyi bir dedektif oluyorsun.', 'M:grin|Bıyık bırakayım mı komutanım?', 'S:stern|Hayır.'];
t[33] = ['M:dream|Toplar, çan, saat... Hepsi ses bekliyor komutanım.', 'S:explain|Saat sustuğu gün herkes gitmiş. Ses verirsek belki duyarlar.', 'M:shy|Ben bir türkü söyleyeyim mi?', 'S:relief|Önce saati deneyelim.'];

/* 9. Nizamiye ve Saat Kulesi */
f[33] = { art: 'cicek', title: 'Eşikteki Laleler', note: 'Kapı açıldığı sabah eşikteydi. Kartında: “Geç kaldınız ama hoş geldiniz.”', lines: [
  'M:smirk|Kapıda çiçek var komutanım. Size mi geldi? Kimden?', 'S:shy|Kartında “Geç kaldınız ama hoş geldiniz” yazıyor.', 'M:grin|Kızardınız komutanım!', 'S:stern|Rüzgârdan. Çiçekler taze Muaz; bırakan uzaklaşmış olamaz.'] };
t[34] = ['M:proud|Hemen koştum! Sahile kadar gittim.', 'S:surprised|Gördün mü?', 'M:think|Bir kayık uzaklaşıyordu. İçinde bir hanım vardı. Bana el salladı.', 'S:shocked|Sen ne yaptın?', 'M:shy|Ben de salladım. Ayıp olmasın diye.'];
f[34] = { art: 'lale', title: 'Beşinci Lale', note: 'Bahçe toprağına, gerçek bir lale soğanı gibi dikilmiş: “5/7”.', lines: [
  'M:laugh|Sardunya dikiyordum, topraktan pirinç lale çıktı!', 'S:happy|Beş etti. Birisi anahtarı bahçeye ekmiş.', 'M:explain|Suladım, altıncısı çıkmadı komutanım.', 'S:smile|O kadar kolay olsa adına sır demezlerdi.'] };
t[35] = ['S:explain|Beşinci lale oturunca kutunun içinde bir şey dönmeye başladı.', 'M:dream|Duydum. Kulağımı dayadım, ninni çalıyordu.', 'S:surprised|Ninni mi?', 'M:sleepy|Yarısında uyumuşum. Sonunu siz dinleyin komutanım.'];
f[35] = { art: 'sise', title: 'Denizden Gelen Cevap', note: '“Kim olduğumu sormuşsun. Saat çalınca kapıya bak. Şerbet güzeldi.”', lines: [
  'M:shocked|Komutanım! Denize attığım şişe geri geldi, içinde cevap var!', 'S:explain|“Saat çalınca kapıya bak. Şerbet güzeldi.”', 'M:happy|Şerbeti beğenmiş!', 'S:smirk|Benim şerbetimi Muaz. Benim.'] };
t[36] = ['M:worry|Saat çalınca kapıya bakacakmışız. Hangi kapıya?', 'S:explain|Ustanın çizdiğine. “Zamanın altında” dediği, kulenin dibi olmalı.', 'M:proud|Hazırım komutanım. Dizlerim de hazır olursa çıkarız.'];
t[37] = ['M:think|Kapıya kulağımı dayadım. Arkasından çay kokusu geliyor.', 'S:doubt|Kulağınla koku mu aldın?', 'M:shy|Burnum da kapıdaydı komutanım.', 'S:think|Açık çay mı, koyu mu?', 'M:shocked|...Açık!'];

/* 10. Liman */
f[37] = { art: 'foto2', title: 'İkinci Fotoğraf', note: 'Halil Komutan, küçük bir kız ve bir kedi. Arkasında: “Torunum Elif, yedinci nöbetçi.”', lines: [
  'M:surprised|Rıhtımın altından bir fotoğraf daha! Halil Komutan ve küçük bir kız.', 'S:mystery|“Torunum Elif, yedinci nöbetçi.” İlk resmi çeken de oymuş!', 'M:happy|Kucağındaki kedi de bizimki!', 'S:eyeroll|Dedesinin dedesidir Muaz.'] };
t[38] = ['M:dream|Demek mumu yakan, kapıyı onaran, üstümü örten hep Elif Hanım.', 'S:happy|Dedesine söz vermiş. Kışla yalnız kalmasın diye.', 'M:cringe|Ben de onu hayalet sanıp tavaya sarılmıştım.', 'S:laugh|Tava da korkmuştur.'];
f[38] = { art: 'kutu', title: 'Adımıza Gelen Sandık', note: 'Etiketi: “Salih ile Muaz’a.” Tarihi: kırk yıl önce.', lines: [
  'M:shocked|Bu sandıkta bizim adımız yazıyor! Tarih de kırk yıl öncesi!', 'S:shocked|Kırk yıl önce biz yoktuk Muaz.', 'M:grin|İçinden altıncı lale çıktı. Bir de şapkam!', 'S:think|Şapkanı at yemişti... Bunu kim, nasıl koydu?'] };
t[39] = ['M:scared|Kırk yıl önce adımızı nereden biliyorlardı komutanım?', 'S:think|Bilmiyorum. İlk kez verecek bir cevabım yok.', 'M:worry|Siz öyle deyince ben daha çok korkuyorum.', 'S:smile|Gel, çay koy. Bu sefer koyu olsun.'];
f[39] = { art: 'defter', title: 'Seyir Defteri', note: 'Son satır: “Yedinci laleyi yanımda götürüyorum. Kapı açık kalsın.”', lines: [
  'M:explain|Yelkenlinin defterinde Halil Komutan’ın son satırı var.', 'S:dream|“Yedinci laleyi yanımda götürüyorum. Kapı açık kalsın.”', 'M:surprised|Yedincisi kapatıyordu ya! Kimse kapatamasın diye almış!', 'S:proud|Kışla bir gün yeniden dolsun istemiş.'] };
t[40] = ['M:happy|Altı lale tamam. Kapıyı açalım mı?', 'S:explain|Önce deniz fenerini yakalım. Elif Hanım’ın yolu aydınlık olsun.', 'M:shy|Ben de çayı açık demleyeyim. Misafire ayıp olmasın.'];
t[41] = ['S:think|Elif Hanım hep gece yarısı dönermiş. Saat üçte kimseyi görmemiş.', 'M:mystery|Dün gece bekledim komutanım. Kalem kendi kendine oynadı.', 'S:doubt|Kendi kendine mi?', 'M:shy|Ucunda bir pati vardı ama karanlıktı, yemin edemem.', 'S:smirk|Dosya kapanmadı Muaz. Yedinci lale hâlâ dışarıda bir yerde.'];

/* ESKİ takımlar: artık çıkmaz, yalnızca önceden bulanların defterinde görünür. Sırayla bulunur, altısı bir takım; takım bitince lines sahnesi oynar */
var rel = [
  { name: 'Nöbetçinin Cebi', items: [
    ['pusula', 'Cep Pusulası', 'İbresi yalnızca saat üçte oynuyor.'], ['anahtar', 'Minik Anahtar', 'Üstünde “bu değil” yazıyor. Yardımı dokundu mu, emin değiliz.'], ['mum', 'Yarım Mum', 'Üflenmemiş, kendiliğinden sönmüş. Hem de nazikçe.'],
    ['mektup', 'Islanmış Not', 'Mürekkebi dağılmış. Okunan tek kelime: “kedi”.'], ['cark', 'Küçük Çark', 'Hiçbir saate uymuyor. Muaz’ınkinde denendi, artık o da çalışmıyor.'], ['defter', 'Cep Defteri', 'İçinde tek bir liste var: çay, şeker, sır.']], lines: [
    'M:think|Altı parça da aynı cepten düşmüş. Sahibi hep saat üçte geziyormuş.', 'S:think|Pusula, mum, anahtar... Bu adam nöbet tutmuyor, bir şey arıyormuş.', 'M:explain|Listesinde “çay, şeker, sır” yazıyor. İkisi bizde var.', 'S:smirk|Üçüncüsü de sende durmaz zaten.'] },
  { name: 'Denizden Gelenler', items: [
    ['sise', 'Yosunlu Şişe', 'İçinde mektup yok. Başka bir şişenin yeri çizilmiş.'], ['gemi', 'Yorgun Kayık', 'Onlarca kez yamanmış. Son yama daha ıslak.'], ['can', 'Sis Çanı', 'Kendi kendine çalmıyor. Muaz öyle diyor, biz de inanıyoruz.'],
    ['durbun', 'Tek Gözlü Dürbün', 'Ters tutunca geçmiş görünüyormuş. Muaz henüz düz tutmayı denemedi.'], ['foto', 'Solmuş Resim', 'Altı kişi denize bakıyor. Biri de tam bize.'], ['fener', 'Tuzlu Fener', 'Camında parmak izleri var. Tam altı tane, aynı elden.']], lines: [
    'M:scared|Altı parmaklı el, ıslak yama, resimden bize bakan biri...', 'S:explain|Altıncı iz, eldivenin dikişi olabilir Muaz.', 'M:relief|Oh, içim rahatladı komutanım.', 'S:doubt|Yalnız resimdeki kimsenin elinde eldiven yok.'] },
  { name: 'Sofradan Kalanlar', items: [
    ['simit', 'Taş Simit', 'Kırk yıllık. Muaz yine de bir ısırık almış.'], ['kumsaati', 'Çay Saati', 'Demlenme süresini ölçüyor. Muaz’ın çayı için yedi kez çevirmek gerek.'], ['kutu', 'Baharat Kutusu', 'Kapağında “açma” yazıyor. İçinden not çıktı: “Dedim sana.”'],
    ['tokmak', 'Mutfak Tokmağı', 'Sapında yedi çentik var. Altısı eski, biri dün atılmış.'], ['cicek', 'Uyanan Laleler', 'Kurumuşlardı. Suya konunca kokuları geri geldi.'], ['defter', 'Yarım Tarif', 'Son malzeme yırtılmış. Kalan harfler: “...le”.']], lines: [
    'M:think|Tarifin son malzemesi “...le” diye bitiyor. Lale mi yoksa?', 'S:explain|Yedi çentik, uyanan laleler... Bu tarif yemek için değil, saymak için.', 'M:surprised|Yani aşçı da laleleri biliyormuş!', 'S:smirk|Bilmeyen bir biz kalmışız.'] },
  { name: 'Komutanın Masası', items: [
    ['ferman', 'Boş Ferman', 'Mühür var, yazı yok. Altında küçücük: “Siz doldurun.”'], ['lale', 'Fazladan Lale', 'Arkasında “8/7” yazıyor. Birinin hesabı ya çok kötü ya çok iyi.'], ['sancak', 'Küçük Flama', 'Rüzgârsız odada dalgalanıyor.'],
    ['anahtar', 'Yarım Anahtar', 'Öbür yarısının yeri mektupta yazıyormuş.'], ['foto2', 'Kesik Resim', 'Kesilen yerden yalnızca bir pati görünüyor.'], ['mektup', 'Açılmamış Zarf', 'Üstünde “Muaz açmasın” yazıyor. Zarf kırk yıllık.']], lines: [
    'M:angry|Zarfta “Muaz açmasın” yazıyor! Kırk yıl önceden!', 'S:laugh|Seni iyi tanıyan biri yazmış demek.', 'M:shy|Açtım komutanım. İçinde “Biliyordum” yazıyor.', 'S:shocked|...Bu dosyayı bir süre kimseye anlatmayalım.'] }
];

/* Şimdilik gösterilmeyen tarih sayfaları (kullanıcı: sırlar şimdilik yalnızca Ebu Eyyub el-Ensari ile ilgili). GERÇEK TARİH: buradaki olgular kaynaklıdır, süsleme eklenmez (kurgu yalnızca Elif/Halil çerçevesi ve latifeler).
   İlk iki kayıt: Nicolò Barbaro'nun 1453 kuşatma günlüğü (3 ve 16-25 Mayıs kayıtları), İngilizce çevirisi deremilitari.org/?p=2848; Calegaria = Eğrikapı çevresi. */
var bekleyen = [
  { art: 'defter', title: 'On İki Denizci', note: '3 Mayıs 1453: Kuşatılmış İstanbul’dan yardım aramaya çıkan on iki denizci, kimseyi bulamayınca görevleri için geri döndü.', src: 'Kaynak: Kuşatmayı şehirde yaşayan Nicolò Barbaro’nun günlüğü', lines: [
    'S:explain|Elif Hanım dedesinin son sırrını verdi. Bu seferki masal değil Muaz, gerçek.', 'M:surprised|1453 baharı, İstanbul kuşatma altında. On iki denizci küçük bir gemiye binmiş.', 'S:talk|Türk kıyafetiyle gece yarısı süzülüp Venedik donanmasını aramaya çıkmışlar.', 'M:worry|Ege’ye varmışlar, donanma yok. Biri “Şehir düşmüştür, dönmeyelim” demiş.', 'S:dream|Ötekiler “Bizi imparator gönderdi, dönüp haber vereceğiz” demiş. Ve dönmüşler.', 'M:sad|Kurtulmuşken geri dönmek... Ben yolda en az üç çay molası verirdim.', 'S:proud|Karşı saftan da olsa sözünde durana saygı duyulur. Halil Komutan bunu saklamış.', 'M:dream|Demek kapı bu yüzden açık kalsın istemiş: sözünü tutan dönebilsin diye.'] },
  { art: 'mum', title: 'Yerin Altındaki Sesler', note: 'Mayıs 1453: Osmanlı lağımcıları surların altına tüneller kazdı. 16 Mayıs’ta bulunan tüneli gece duyulan kazma sesi ele verdi.', src: 'Kaynak: Nicolò Barbaro’nun günlüğü, 16-25 Mayıs 1453', lines: [
    'M:mystery|Komutanım, gece yerin altından yine ses geldi. Tık... tık...', 'S:explain|Bunun da gerçeği var. 1453’te Osmanlı lağımcıları surların altına tünel kazıyordu.', 'M:surprised|Karanlıkta, toprağın altında, ellerinde kazmayla mı?', 'S:talk|Evet. Şehirdekiler de gece kazma sesini duyup karşıdan tünel açmış.', 'M:shocked|Yani surun üstünde bir savaş, altında bir savaş daha!', 'S:dream|Barbaro, on gün içinde Eğrikapı çevresinde bulunan yedi tüneli yazmış.', 'M:shy|Bizim sese baktım komutanım. Kediymiş, postalımı kazıyordu.', 'S:laugh|Onun da kendince bir kuşatması var demek.'] }
];

/* SIRLAR (kullanıcı isteği): bir sırra ulaşmak 50 bölüm sürer. Yol boyunca tahtadan 6 iz çıkar (izler: [eşya, ad, not]), sonra sır açılır; hepsi Ebu Eyyub el-Ensari hakkındadır. Olgular TDV İslâm Ansiklopedisi'nden: /ebu-eyyub-el-ensari, /eyup, Eyüp Sultan Külliyesi.
   Bu sahnelerde latife bu zatlara değmez, tasvirleri çizilmez, rivayet olan "rivayet" diye söylenir, olgu eklenmez. Yeni sır sona eklenir. */
var g = [
  { art: 'anahtar', title: 'Kapısı Seçilen Ev', note: 'Hicretten sonra Peygamberimiz Medine’de, devesinin çöktüğü yere en yakın evde yedi ay kaldı. Ev sahibi Ebu Eyyub el-Ensari’ydi.', src: 'Kaynak: TDV İslâm Ansiklopedisi, “Ebû Eyyûb el-Ensârî”', lines: [
    'S:explain|Eski bir defter sayfası buldum Muaz. Bu masal değil, gerçek.', 'S:talk|Peygamberimiz (s.a.v.) hicret edip Medine’ye varmış, devesi bir yerde çökmüş.', 'M:surprised|Oraya en yakın ev kiminmiş komutanım?', 'S:smile|Ebu Eyyub el-Ensari’nin. Peygamberimizi yedi ay evinde ağırlamış.', 'M:dream|Bir kapıya bundan kıymetli misafir gelir mi...', 'S:proud|Bu yüzden ona “Mihmandâr-ı Nebî”, Peygamber’in ev sahibi denmiş.', 'M:think|Peki bizim İstanbul’la ilgisi ne?', 'S:dream|O, sonraki sayfada. Yolu buraya, surların önüne kadar uzanacak.'], izler: [
    ['pusula', 'Yol Pusulası', 'Yön: Medine. Bir hicretin son durağı.'], ['kumsaati', 'Kum Saati', 'Bir misafirlik yedi ay sürmüş.'], ['lale', 'Eşik Lalesi', 'Bir kapının önünde bırakılmış.'], ['mektup', 'Yarım Not', '“Deve orada çöktü...” Gerisi yırtık.'], ['fener', 'Fener', 'Gelen misafir için yakılmış.'], ['anahtar', 'Ev Anahtarı', 'En yakın evin anahtarı. Kimin evi?']] },
  { art: 'durbun', title: 'Son Sefer', note: 'Ebu Eyyub el-Ensari ilerlemiş yaşında İstanbul kuşatmasına katıldı, hastalandı ve burada vefat etti.', src: 'Kaynak: TDV İslâm Ansiklopedisi, “Ebû Eyyûb el-Ensârî”. Vefatı 669 kabul edilir; 670, 672 ve 675 de anılır.', lines: [
    'S:explain|Defterin yeni sayfası geldi Muaz. Bu sefer yer İstanbul.', 'S:talk|Yıl 669 civarı. Müslümanların ilk İstanbul kuşatması.', 'M:surprised|Fetihten yaklaşık sekiz asır önce mi?', 'S:explain|Evet. Ebu Eyyub el-Ensari yaşlıymış ama her yıl bir sefere katılmaya çalışırmış.', 'M:think|Medine nere, İstanbul nere... O yaşta bunca yol.', 'S:sad|Kuşatma sürerken hastalanmış ve burada vefat etmiş.', 'S:dream|Vasiyeti üzerine onu surlara yakın bir yere defnetmişler.', 'M:sad|Medine’de ev sahibiydi, İstanbul’da misafir oldu.'], izler: [
    ['ferman', 'Uzun Yol Haritası', 'Bir ucu Medine, öbür ucu İstanbul surları.'], ['sancak', 'Yıpranmış Sancak', 'Kenarında bir yıl: 669.'], ['mum', 'Sönmüş Mum', 'Yaşlı bir yolcunun çadırından.'], ['defter', 'Sefer Defteri', '“Bu yıl da yola çıktı.” Her yıl aynı satır.'], ['mektup', 'Katlanmış Vasiyet', 'Tek satırı okunuyor: “Surlara yakın...”'], ['durbun', 'Dürbün', 'Bakınca yalnız surlar görünüyor.']] },
  { art: 'lale', title: 'Surların Dibindeki Kabir', note: 'Kabrin asırlarca korunduğu, kıtlıkta şehrin Hristiyanlarının da orada yağmur dilediği rivayet edilir.', src: 'Kaynak: TDV İslâm Ansiklopedisi, “Ebû Eyyûb el-Ensârî”', lines: [
    'M:think|Komutanım, kuşatma kalkınca kabir ne olmuş?', 'S:explain|Sonradan bir bina içine alındığı, uzun zaman korunduğu söylenir.', 'S:talk|Kıtlık olunca şehrin Hristiyanları da oraya gidip yağmur dilermiş. Rivayet böyle.', 'M:surprised|Başka dinden insanlar da mı hürmet etmiş?', 'S:smile|Öyle anlatılır. Herevî adlı bir gezgin de kabri ziyaret ettiğini yazmış.', 'M:doubt|O ne zaman yaşamış?', 'S:explain|1215’te vefat etmiş. Yani fetihten çok önce.', 'M:dream|Demek o surların dibinde hep bir selam bırakan olmuş.'], izler: [
    ['sise', 'Yağmur Şişesi', 'Üstünde “kıtlık yılı” yazıyor.'], ['defter', 'Gezginin Defteri', 'İmza: Herevî. Bir kabri ziyaret etmiş.'], ['fener', 'Eski Fener', 'Asırlarca biri yakmış, biri devralmış.'], ['anahtar', 'Kapı Anahtarı', 'Kabrin çevresine yapılan binadan söz ediliyor.'], ['kumsaati', 'Kum Saati', 'Fetihten çok önceyi gösteriyor.'], ['lale', 'Taş Lale', 'Surların dibinde bulunmuş.']] },
  { art: 'mektup', title: 'Akşemseddin’in Gösterdiği Yer', note: 'Fetihten sonra Akşemseddin’in gösterdiği yere türbe, ardından Eyüp Sultan Camii yapıldı. Semt adını ondan aldı.', src: 'Kaynak: TDV İslâm Ansiklopedisi, “Ebû Eyyûb el-Ensârî”, “Eyüp” ve “Eyüp Sultan Külliyesi”', lines: [
    'S:explain|1453. Şehir fethedilmiş. Fatih’in hocası Akşemseddin de orada.', 'M:think|Kabrin yerini bilen var mıymış komutanım?', 'S:talk|Osmanlı kaynakları, yeri Akşemseddin’in manevi bir keşifle gösterdiğini anlatır.', 'S:smile|Gösterdiği yere hemen bir türbe yapılmış, birkaç yıl içinde de cami.', 'M:surprised|Eyüp Sultan Camii! Koca semtin adı da oradan geliyor.', 'S:explain|Surların dışında kurulan ilk Osmanlı kasabası orası olmuş.', 'S:proud|Padişahlar da kılıç kuşanma törenini o türbenin önünde yaparmış.', 'M:dream|Bir kapı açmış, adına bir şehir kapısını açmış komutanım.'], izler: [
    ['sancak', 'Fetih Sancağı', 'Üstünde tek bir tarih: 1453.'], ['defter', 'Hoca Defteri', 'Kapağında bir ad: Akşemseddin.'], ['pusula', 'Yer İşareti', 'Pusula surların dışını gösteriyor.'], ['tokmak', 'Usta Tokmağı', 'Önce türbe, sonra cami.'], ['ferman', 'Tören Fermanı', 'Bir kılıç kuşanma töreninden söz ediyor.'], ['mektup', 'Semt Mektubu', 'Zarfın üstünde yalnız “Eyüp” yazıyor.']] },
  { art: 'mum', title: 'İlk İnananlardan', note: 'Asıl adı Hâlid b. Zeyd. Hicretten yaklaşık iki yıl önce eşi Ümmü Eyyub ile Müslüman oldu.', src: 'Kaynak: TDV İslâm Ansiklopedisi, “Ebû Eyyûb el-Ensârî”', lines: [
    'S:explain|Defter bizi başa götürüyor Muaz. Hicretten önceki yıllara.', 'M:doubt|Ebu Eyyub’un asıl adı neymiş komutanım?', 'S:talk|Hâlid. Zeyd’in oğlu Hâlid. Medine’nin Hazrec kabilesinden.', 'S:smile|Hicretten iki yıl kadar önce, eşi Ümmü Eyyub’la birlikte Müslüman olmuş.', 'M:happy|Karı koca aynı yola çıkmışlar.', 'S:explain|622’deki İkinci Akabe Biatı’nda da bulunmuş.', 'M:think|Yani misafiri gelmeden çok önce sözünü vermiş.', 'S:proud|Kapı bir günde açılmaz Muaz. Önce gönül hazırlanır.'], izler: [
    ['defter', 'İlk Sayfa', 'Bir ad yazılı: Zeyd’in oğlu Hâlid.'], ['lale', 'İki Lale', 'Karı koca aynı yola çıkmış.'], ['kumsaati', 'Kum Saati', 'Hicretten iki yıl öncesine çevrilmiş.'], ['mektup', 'Söz Mektubu', 'Tarihi 622. Bir biattan söz ediyor.'], ['pusula', 'Medine Pusulası', 'Hazrec kabilesinin yurdunu gösteriyor.'], ['mum', 'İlk Mum', 'Bir evde yakılan ilk ışık.']] },
  { art: 'simit', title: 'Sofrası Açık Ev', note: 'Evi bir öğrenme yeri gibiydi; Medine’ye göç eden yoksullara burada yemek verildi.', src: 'Kaynak: TDV İslâm Ansiklopedisi, “Ebû Eyyûb el-Ensârî”', lines: [
    'M:think|Komutanım, o yedi ayda evde neler olmuş?', 'S:explain|Ev bir okul gibiymiş. Gelen öğrenir, öğrenen anlatırmış.', 'S:talk|Mekke’den göç eden yoksullara orada yemek verilir, hediyeler dağıtılırmış.', 'M:dream|Yani hem okul hem sofra.', 'S:smile|Peygamberimiz onu Mus‘ab bin Umeyr ile kardeş ilan etmiş.', 'M:surprised|Biri Medineli, biri Mekkeli. Yabancıyken kardeş olmuşlar!', 'S:proud|Bir şehri şehir yapan duvar değil, o sofralar Muaz.', 'M:smile|Bu akşam sofraya komşuları da çağıralım mı komutanım?'], izler: [
    ['simit', 'Sıcak Ekmek', 'Yolcular için ayrılmış.'], ['defter', 'Ders Defteri', 'Evin bir odasında okunurmuş.'], ['kutu', 'Hediye Kutusu', 'Dağıtılmak üzere hazırlanmış.'], ['anahtar', 'Açık Kapı Anahtarı', 'Hiç kilitlemek için kullanılmamış.'], ['mektup', 'Kardeşlik Mektubu', 'İki ad: biri Medineli, biri Mekkeli.'], ['mum', 'Sofra Mumu', 'Kalabalık bir sofrayı aydınlatmış.']] },
  { art: 'fener', title: 'Çadırın Nöbetçisi', note: 'Bedir, Uhud ve Hendek’te bulundu; bazı geceler Peygamberimizin çadırının çevresinde nöbet tuttu.', src: 'Kaynak: TDV İslâm Ansiklopedisi, “Ebû Eyyûb el-Ensârî”', lines: [
    'S:explain|Bu sayfa tam bize göre Muaz. Nöbetle ilgili.', 'S:talk|Ebu Eyyub el-Ensari Bedir’de, Uhud’da, Hendek’te bulunmuş.', 'M:surprised|Hepsinde mi komutanım?', 'S:smile|Seferlerde Peygamberimizin yanından ayrılmamış.', 'S:dream|Bazı geceler çadırının çevresinde nöbet tutmuş.', 'M:think|Kimse görmeden, sabaha kadar...', 'S:proud|Nöbetin kıymeti görülmesinde değil, sadakatindedir.', 'M:proud|Bu gece nöbet benim komutanım. Bu sefer hakkıyla.'], izler: [
    ['mum', 'Nöbet Mumu', 'Sabaha kadar yanmış.'], ['sancak', 'Sefer Sancağı', 'Üç ad okunuyor: Bedir, Uhud, Hendek.'], ['durbun', 'Gece Dürbünü', 'Hep aynı çadıra bakmış.'], ['kumsaati', 'Nöbet Saati', 'Kumu hiç yarıda kalmamış.'], ['mektup', 'Sessiz Not', '“Kimse görmedi.” Altında imza yok.'], ['fener', 'Nöbetçi Feneri', 'Bir çadırın çevresinde gezdirilmiş.']] },
  { art: 'defter', title: 'Vahiy Kâtibi', note: 'Vahiy kâtiplerindendi. Çok titiz davrandığı için yalnızca yaklaşık 150 hadis rivayet etti.', src: 'Kaynak: TDV İslâm Ansiklopedisi, “Ebû Eyyûb el-Ensârî”', lines: [
    'M:doubt|Komutanım, o devirde herkes okuma yazma bilir miydi?', 'S:explain|Hayır, bilen azdı. Ebu Eyyub el-Ensari ise vahiy kâtiplerindenmiş.', 'M:surprised|Yani ayetleri yazanlardan biri!', 'S:talk|İnsanlar dinî sorularını ona sorar, o da cevap verirmiş.', 'M:think|Kim bilir ne çok hadis anlatmıştır.', 'S:smile|Yaklaşık yüz elli. Çok titizmiş, ömrü de seferlerde geçmiş.', 'M:shy|Ben duyduğumu hemen anlatırım. Hem de biraz ekleyerek.', 'S:proud|İşte emanet, eklemeden taşıyabilmektir Muaz.'], izler: [
    ['kutu', 'Hokka Kutusu', 'Bilen az, yazan daha az.'], ['mum', 'Kâtip Mumu', 'Yazı yazılan bir odadan.'], ['ferman', 'Mühürlü Yaprak', '“Eklemeden, eksiltmeden.”'], ['mektup', 'Soru Mektubu', 'Bir cevap için ona gönderilmiş.'], ['kumsaati', 'Titiz Sayım', 'Kenarında bir sayı: yaklaşık 150.'], ['defter', 'Kâtip Defteri', 'Bir emanetin sayfaları.']] },
  { art: 'pusula', title: 'Bir Hadis İçin Mısır’a', note: 'Bilmediği tek bir hadisi Ukbe b. Âmir’den doğrudan duymak için Medine’den Mısır’a gitti.', src: 'Kaynak: TDV İslâm Ansiklopedisi, “Ebû Eyyûb el-Ensârî”', lines: [
    'S:explain|Bugünkü sayfa bir yolculuk. Medine’den Mısır’a.', 'M:think|Ticaret için mi komutanım? Sefer için mi?', 'S:smile|Hayır. Tek bir hadis için.', 'M:shocked|Bir söz için onca çöl mü geçilmiş?', 'S:talk|Ukbe bin Âmir’in bildiği bir hadisi kendi ağzından duymak istemiş.', 'M:dream|Birinden sorup geçmemiş. Kaynağına gitmiş.', 'S:proud|Bir sözün doğrusu, zahmetine değer demek ki.', 'M:shy|Ben sözlüğe bile üşeniyordum. Şimdi kalkıp bakacağım.'], izler: [
    ['ferman', 'Çöl Haritası', 'Medine’den Mısır’a tek bir çizgi.'], ['sise', 'Su Şişesi', 'Uzun bir yol için doldurulmuş.'], ['mektup', 'Tek Soruluk Not', 'Bütün yolculuk bu soru için.'], ['fener', 'Yol Feneri', 'Çölde geceleri yanmış.'], ['defter', 'Adres', 'Bir ad yazılı: Ukbe bin Âmir.'], ['pusula', 'Yolcu Pusulası', 'Kolay yolu değil, doğru yolu gösteriyor.']] },
  { art: 'gemi', title: 'Denizi Aşan Yolcu', note: 'Suriye, Filistin ve Mısır seferlerine katıldı; 648-49’daki Kıbrıs seferinde de bulundu.', src: 'Kaynak: TDV İslâm Ansiklopedisi, “Ebû Eyyûb el-Ensârî”', lines: [
    'M:happy|Komutanım, bu sayfada deniz var!', 'S:explain|Kıbrıs seferi, 648-49 yılları. Ebu Eyyub el-Ensari de oradaymış.', 'S:talk|Ondan önce Suriye, Filistin, Mısır... Hepsinde izi var.', 'M:surprised|Haritada parmağımla gittim, yine yoruldum.', 'S:smile|Yaşı ilerledikçe durmamış. Her yıl bir yola çıkmaya gayret etmiş.', 'M:think|Bütün o yolların sonu İstanbul’a çıkmış.', 'S:dream|Şimdi Haliç’in kıyısında yatıyor. Yolculuk orada bitmiş.', 'M:dream|Bir gün gidip selam verelim komutanım.'], izler: [
    ['durbun', 'Eski Dürbün', 'Ufukta bir ada görünüyor.'], ['mektup', 'Tuzlu Mektup', 'Tarihi 648-49. Deniz kokuyor.'], ['ferman', 'Sefer Haritası', 'Suriye, Filistin, Mısır işaretli.'], ['fener', 'Gemi Feneri', 'Kıbrıs yolunda yanmış.'], ['kumsaati', 'Yılların Saati', 'Her yıl bir yolculuk.'], ['gemi', 'Küçük Gemi', 'Burnu Haliç’e dönük.']] }
];

root.STORY = {
  finds: f, talks: t, truths: g, truthsBekleyen: bekleyen, relics: rel,
  /* buluntu eşyaları: img/s_<ad>.webp */
  arts: 'durbun ferman tokmak mum sise sancak cicek mektup defter kutu fener pusula anahtar lale simit gemi cark kumsaati foto foto2 can cay'.split(' '),
  /* sohbet hakkı bitince konuşma balonu; {is} = sıradaki onarım */
  wait: ['Şimdilik bu kadar. Sırada “{is}” var; bakalım altından ne çıkacak.', 'Muaz delilleri sayıyor, sonra devam ederiz. Önce: “{is}”.', 'Bir iz daha lazım. “{is}” bitince konuşalım.', 'Duvarların da kulağı var. Gerisini “{is}” işinden sonra anlatırım.', 'Muaz’ın yeni latifesi varmış. “{is}” bitmeden söyletmem.', 'Çay demleniyor. O koyulaşırken “{is}” biter mi dersiniz?', 'Aynı şeyi iki kere söyletmeyin bana: “{is}” bekliyor.', 'Kedi bile işinin başında. Bizde de sıra “{is}”.', 'Muaz merdivende, hikâyesi uzun. Siz “{is}” işine bakın.', '“{is}” bitsin, bu akşam piyanoyu ben çalacağım.'],
  waitEnd: ['Dosya açık, yedinci lale kayıp. Bir bölüm daha kazanın, Muaz yeni bir şey anlatsın.', 'Muaz hikâye arıyor, eskileri kedi bile ezberledi. Bir bölüm kazanın.', 'Kışla parlıyor, çay koyu, dosya açık. Sıra yeni bir bölümde.', 'Muaz’a söz verdim: siz kazanınca o anlatacak.']
};
if (typeof module !== 'undefined' && module.exports) module.exports = root.STORY;
})(typeof window !== 'undefined' ? window : globalThis);
