"""İmzalı AAB'yi Google Play'de kapalı test (Alpha) kanalına yükler.

GitHub Actions çağırır (kosk-play.yml). Anahtar dosyası yok: GitHub, Google'a
Workload Identity ile bağlanır ve play-yukleme@oyun-kutusu-953d6 hizmet hesabının
kısa süreli erişim belirtecini PLAY_TOKEN olarak verir.

Kullanım: python3 tool/play_yukle.py <aab yolu> <sürüm kodu> [sürüm notu dosyası]
Sürüm notu: kosk/play/surum-notu.txt (tr-TR).
Aynı sürüm kodu daha önce yüklendiyse hata vermez, atlar.
"""
import json
import os
import sys
import urllib.error
import urllib.request

PAKET = "com.sviapp.bogazkosku"
KANAL = "alpha"
# İlk sürüm taslak (draft) olarak gider; mağaza kaydı bitince Play Console'dan incelemeye gönderilir.
DURUM = os.environ.get("PLAY_DURUM", "draft")
API = f"https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{PAKET}"
UPL = f"https://androidpublisher.googleapis.com/upload/androidpublisher/v3/applications/{PAKET}"
TOKEN = os.environ["PLAY_TOKEN"]


def istek(yontem, url, govde=None, tur="application/json"):
    veri = None
    if govde is not None:
        veri = govde if isinstance(govde, bytes) else json.dumps(govde).encode()
    r = urllib.request.Request(url, data=veri, method=yontem,
                               headers={"Authorization": f"Bearer {TOKEN}", "Content-Type": tur})
    try:
        with urllib.request.urlopen(r, timeout=600) as y:
            b = y.read()
            return json.loads(b) if b else {}
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"{yontem} {url.split(PAKET)[-1]} -> {e.code}: {e.read().decode()[:800]}") from None


def main():
    aab, kod = sys.argv[1], int(sys.argv[2])
    notu = open(sys.argv[3] if len(sys.argv) > 3 else "kosk/play/surum-notu.txt", encoding="utf-8").read().strip()[:500]

    edit = istek("POST", f"{API}/edits", {})["id"]
    print("Düzenleme açıldı:", edit)

    mevcut = istek("GET", f"{API}/edits/{edit}/bundles").get("bundles", [])
    if any(int(b["versionCode"]) == kod for b in mevcut):
        print(f"Sürüm kodu {kod} zaten Play'de; yükleme atlandı.")
        istek("DELETE", f"{API}/edits/{edit}")
        return

    with open(aab, "rb") as f:
        b = istek("POST", f"{UPL}/edits/{edit}/bundles?uploadType=media", f.read(), "application/octet-stream")
    print("Paket yüklendi, sürüm kodu:", b["versionCode"])

    istek("PUT", f"{API}/edits/{edit}/tracks/{KANAL}", {
        "track": KANAL,
        "releases": [{"versionCodes": [str(kod)], "status": DURUM,
                      "releaseNotes": [{"language": "tr-TR", "text": notu}]}],
    })
    print("Kapalı test (Alpha) kanalına eklendi.")

    if DURUM == "draft":
        istek("POST", f"{API}/edits/{edit}:commit?changesNotSentForReview=true")
        print("Taslak sürüm kaydedildi (incelemeye gönderilmedi).")
        return
    try:
        istek("POST", f"{API}/edits/{edit}:commit")
        print("Gönderildi: Google incelemesine girdi.")
    except RuntimeError as e:
        if "changesNotSentForReview" not in str(e):
            raise
        istek("POST", f"{API}/edits/{edit}:commit?changesNotSentForReview=true")
        print("Kaydedildi ama incelemeye GÖNDERİLMEDİ: Play Console > Yayın özeti'nden 'İncelemeye gönder' gerekiyor.")


if __name__ == "__main__":
    main()
