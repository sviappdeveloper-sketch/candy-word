# Boğaz Köşkü - devir notu
Yetişkinlere yönelik, Candy Word'den bağımsız eşleştirme + yalı onarma oyunu (Svi App Developer). `bogaz-kosku` dalında, `kosk/` klasöründe; kimlik `com.sviapp.bogazkosku`.
- Kurallar ve sözleşme: `CONTRACT.md`. Motor `js/core.js`, leveller `js/levels.js`, çizim `js/board.js`, ekranlar `js/ui.js`, ses `js/sfx.js`. Görseller `art/*.py` ile Blender'da üretilir.
- Testler: `node tool/test_core.js`, `python3 tool/test_ui.py`. Zorluk: `node tool/sim.js`.
- APK: `kosk/app` değişip dala push gelince `kosk-apk.yml` derler, `kosk-N` ön sürümüne koyar.
- 2026-12-24: İlk oynanabilir sürüm: 20 level, 1 oda (5 onarım). Çocuksu tasarım istenmiyor.
- Sırada: yeni odalar ve leveller, mağaza imzası.
- Deneme APK kimliği `com.sviapp.bogazkosku.deneme`; imzası Actions önbelleğinde (`kosk-deneme-anahtari-v2`). Önbellek 7 gün kullanılmazsa silinebilir, o zaman yeni deneme için eskisi telefondan kaldırılmalı. `kosk-1` ve `kosk-2` farklı imzalıydı.
