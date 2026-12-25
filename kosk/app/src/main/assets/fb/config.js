/* İstanbul Boğazı için AYRI bir Firebase projesinin web ayarları buraya yazılır (başka uygulamanınki kullanılmaz).
   null kaldıkça Bölük ekranı "Kulüpler yakında" der ve hiçbir ağ bağlantısı kurulmaz.
   Kurulum: Authentication > Anonymous açılır; kosk/firestore.rules ve firestore.indexes.json yayınlanır.
   Örnek: window.BK_FB={apiKey:'...',authDomain:'...',projectId:'...',appId:'...'}; */
window.BK_FB=null;
