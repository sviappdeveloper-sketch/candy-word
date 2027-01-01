#!/usr/bin/env python3
"""İstanbul Boğazı: App Store Connect işlemleri (B. Sayfası'ndaki araçtan uyarlandı, tarayıcı gerektirmez).

Yaptıkları (her çalıştırmada baştan, güvenle tekrar edilebilir):
 1. Uygulama kaydını paket kimliğinden (com.sviapp.bogazkosku) bulur.
 2. Uygulama bilgileri: ad, alt başlık, gizlilik adresi (tr), kategori (Oyun > Bulmaca / Gündelik).
 3. Sürüm (Config.xcconfig'teki MARKETING_VERSION) yoksa açar; telif satırını yazar.
 4. Sürüm metinleri: açıklama, anahtar kelimeler, tanıtım metni, destek ve pazarlama adresi.
 5. iPhone ekran görüntüleri (6.9"): app-store/ekran-goruntuleri/*.png yüklenir (eskiler silinir).
 6. Yaş derecelendirmesi: metadata.json ageRating (reklam, sohbet ve kullanıcı içeriği var).
 7. İçerik hakları ve inceleme iletişim bilgileri + inceleme notu.
 8. Bu sürüme ait en son işlenmiş derlemeyi bekler ve sürüme bağlar.
 9. GONDER=evet ise sürümü Apple incelemesine gönderir.
Sonunda elle yapılması gerekenleri (App Privacy formu, fiyat vb.) listeler.

Ortam: ASC_KEY_ID, ASC_ISSUER_ID, ASC_KEY_P8, (isteğe bağlı) GONDER, ASC_TEL
Metinler: kosk/app-store/metadata.json
"""
import glob
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

import jwt

BUNDLE = "com.sviapp.bogazkosku"
API = "https://api.appstoreconnect.apple.com/v1"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
META = json.load(open(os.path.join(ROOT, "app-store", "metadata.json"), encoding="utf-8"))
LOC = META["locale"]
GONDER = os.environ.get("GONDER", "").lower() in ("1", "evet", "yes", "true")

eksikler = []


def token():
    now = int(time.time())
    return jwt.encode(
        {"iss": os.environ["ASC_ISSUER_ID"], "iat": now, "exp": now + 1000, "aud": "appstoreconnect-v1"},
        os.environ["ASC_KEY_P8"],
        algorithm="ES256",
        headers={"kid": os.environ["ASC_KEY_ID"], "typ": "JWT"},
    )


def call(method, path, body=None, quiet=False):
    url = path if path.startswith("http") else API + path
    req = urllib.request.Request(
        url,
        method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Authorization": "Bearer " + token(), "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req) as r:
            raw = r.read()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        msg = e.read().decode(errors="replace")
        if not quiet:
            print(f"HATA {method} {path} -> {e.code} {msg[:3000]}")
        e.body = msg
        raise


def adim(baslik, fn):
    """Bir adım hata verirse yazdırıp devam eder (diğer adımlar yine yapılsın)."""
    print(f"\n== {baslik}")
    try:
        return fn()
    except Exception as e:  # noqa: BLE001
        print(f"   !! {baslik} tamamlanamadı: {e}")
        eksikler.append(f"{baslik}: otomatik yapılamadı (yukarıdaki HATA satırına bak)")
        return None


# Anahtar kimliği: .p8 içeriği hangi anahtara aitse onu bul (L3CL694D36 ya da 9PJ9V3965R)
for _kid in [k for i, k in enumerate([os.environ.get("ASC_KEY_ID", ""), "L3CL694D36", "9PJ9V3965R"]) if k]:
    os.environ["ASC_KEY_ID"] = _kid
    try:
        call("GET", "/apps?limit=1", quiet=True)
        print("Anahtar kimliği:", _kid)
        break
    except urllib.error.HTTPError as e:
        if e.code != 401:
            raise
else:
    print("HATA: ASC_KEY_P8 hiçbir bilinen anahtar kimliğiyle çalışmadı"); sys.exit(1)


# ---------------------------------------------------------------- 1) uygulama
apps = call("GET", f"/apps?filter[bundleId]={BUNDLE}")["data"]
if not apps:
    print(f"App Store Connect'te {BUNDLE} paket kimlikli uygulama kaydı yok.")
    print("App Store Connect > Uygulamalar > + > Yeni Uygulama: Platform iOS, Ad 'İstanbul Boğazı',")
    print(f"Birincil dil Türkçe, Paket kimliği {BUNDLE}, SKU bogazkosku. Sonra bu işlemi yeniden çalıştır.")
    sys.exit(1)
app = apps[0]
APP_ID = app["id"]
print("Uygulama:", app["attributes"]["name"], APP_ID, "birincil dil:", app["attributes"].get("primaryLocale"))


# ---------------------------------------------------------------- 2) uygulama bilgileri
def uygulama_bilgileri():
    infos = call("GET", f"/apps/{APP_ID}/appInfos")["data"]
    # düzenlenebilir olan (yayında olmayan) appInfo
    info = next((i for i in infos if i["attributes"].get("appStoreState") != "READY_FOR_SALE"
                 and i["attributes"].get("state") != "READY_FOR_DISTRIBUTION"), infos[0])
    iid = info["id"]
    rel = {k: {"data": {"type": "appCategories", "id": META[k]}} for k in
           ("primaryCategory", "primarySubcategoryOne", "primarySubcategoryTwo") if META.get(k)}
    try:
        call("PATCH", f"/appInfos/{iid}", {"data": {"type": "appInfos", "id": iid, "relationships": rel}})
        print("   kategori: Oyun > Bulmaca, Gündelik")
    except urllib.error.HTTPError:
        eksikler.append("Kategori ayarlanamadı: Uygulama Bilgileri > Kategori = Oyunlar (Bulmaca)")
    locs = call("GET", f"/appInfos/{iid}/appInfoLocalizations")["data"]
    attrs = {"name": META["name"], "subtitle": META["subtitle"], "privacyPolicyUrl": META["privacyPolicyUrl"]}
    l = next((x for x in locs if x["attributes"]["locale"] == LOC), None)
    if l:
        try:
            call("PATCH", f"/appInfoLocalizations/{l['id']}", {"data": {"type": "appInfoLocalizations", "id": l["id"], "attributes": attrs}})
        except urllib.error.HTTPError:
            # ad başka uygulamada kullanılıyor olabilir: adı değiştirmeden tekrar dene
            attrs.pop("name")
            call("PATCH", f"/appInfoLocalizations/{l['id']}", {"data": {"type": "appInfoLocalizations", "id": l["id"], "attributes": attrs}})
            eksikler.append(f"Uygulama adı '{META['name']}' yazılamadı (alınmış olabilir); mevcut ad korundu.")
    else:
        call("POST", "/appInfoLocalizations", {"data": {"type": "appInfoLocalizations", "attributes": {"locale": LOC, **attrs},
              "relationships": {"appInfo": {"data": {"type": "appInfos", "id": iid}}}}})
    print("   ad / alt başlık / gizlilik adresi yazıldı")
    return iid


INFO_ID = adim("Uygulama bilgileri", uygulama_bilgileri)

# ---------------------------------------------------------------- 3) sürüm
cfg = open(os.path.join(ROOT, "ios", "Config.xcconfig"), encoding="utf-8").read()
VER = re.search(r"^MARKETING_VERSION\s*=\s*(\S+)", cfg, re.M).group(1)
# İncelemede bekleyen eski bir gönderim varsa geri çekilir (yeni derleme onun yerine gönderilecek)
def bekleyeni_geri_cek():
    acik = call("GET", f"/reviewSubmissions?filter[app]={APP_ID}&filter[platform]=IOS"
                       f"&filter[state]=WAITING_FOR_REVIEW,IN_REVIEW&limit=5")["data"]
    if not acik:
        print("   incelemede bekleyen gönderim yok")
        return
    for sub in acik:
        print("   geri çekiliyor:", sub["attributes"].get("state"))
        call("PATCH", f"/reviewSubmissions/{sub['id']}", {"data": {"type": "reviewSubmissions", "id": sub["id"],
             "attributes": {"canceled": True}}})
    for _ in range(30):   # sürüm düzenlenebilir hâle gelene kadar bekle (en fazla ~5 dk)
        s = call("GET", f"/apps/{APP_ID}/appStoreVersions?filter[platform]=IOS"
                        f"&filter[appStoreState]=WAITING_FOR_REVIEW,IN_REVIEW&limit=5")["data"]
        if not s:
            print("   eski gönderim geri çekildi")
            return
        time.sleep(10)
    print("   uyarı: eski gönderim hâlâ geri çekiliyor")


adim("İncelemedeki eski gönderimi geri çek", bekleyeni_geri_cek)

DUZENLENEBILIR = "PREPARE_FOR_SUBMISSION,DEVELOPER_REJECTED,REJECTED,METADATA_REJECTED,INVALID_BINARY"
surumler = call("GET", f"/apps/{APP_ID}/appStoreVersions?filter[platform]=IOS&filter[appStoreState]={DUZENLENEBILIR}&limit=5")["data"]
if surumler:
    surum = surumler[0]
    if surum["attributes"]["versionString"] != VER:
        try:
            call("PATCH", f"/appStoreVersions/{surum['id']}", {"data": {"type": "appStoreVersions", "id": surum["id"],
                  "attributes": {"versionString": VER}}})
            print(f"Sürüm numarası {VER} olarak güncellendi")
        except urllib.error.HTTPError:
            VER = surum["attributes"]["versionString"]
else:
    surum = call("POST", "/appStoreVersions", {"data": {"type": "appStoreVersions",
                 "attributes": {"platform": "IOS", "versionString": VER},
                 "relationships": {"app": {"data": {"type": "apps", "id": APP_ID}}}}})["data"]
    print("Yeni sürüm açıldı:", VER)
SID = surum["id"]
print("Sürüm:", VER, surum["attributes"].get("appStoreState", ""))
adim("Telif", lambda: call("PATCH", f"/appStoreVersions/{SID}", {"data": {"type": "appStoreVersions", "id": SID,
     "attributes": {"copyright": META["copyright"]}}}))


# ---------------------------------------------------------------- 4) sürüm metinleri
def surum_metinleri():
    locs = call("GET", f"/appStoreVersions/{SID}/appStoreVersionLocalizations")["data"]
    attrs = {k: META[k] for k in ("description", "keywords", "promotionalText", "supportUrl", "marketingUrl")}
    # "Bu sürümdeki yenilikler" yalnızca güncellemelerde istenir/kabul edilir
    if META.get("whatsNew") and VER != "1.0.0":
        attrs["whatsNew"] = META["whatsNew"]
    l = next((x for x in locs if x["attributes"]["locale"] == LOC), None)
    if l:
        try:
            call("PATCH", f"/appStoreVersionLocalizations/{l['id']}", {"data": {"type": "appStoreVersionLocalizations", "id": l["id"], "attributes": attrs}}, quiet=True)
        except urllib.error.HTTPError as e:
            if "whatsNew" not in getattr(e, "body", "") or "whatsNew" not in attrs:
                print("HATA", e.code, getattr(e, "body", "")[:1500]); raise
            attrs.pop("whatsNew")   # ilk sürümde "yenilikler" alanı düzenlenemez
            call("PATCH", f"/appStoreVersionLocalizations/{l['id']}", {"data": {"type": "appStoreVersionLocalizations", "id": l["id"], "attributes": attrs}})
    else:
        l = call("POST", "/appStoreVersionLocalizations", {"data": {"type": "appStoreVersionLocalizations",
                 "attributes": {"locale": LOC, **attrs},
                 "relationships": {"appStoreVersion": {"data": {"type": "appStoreVersions", "id": SID}}}}})["data"]
    print("   açıklama, anahtar kelimeler, tanıtım metni, destek adresi yazıldı")
    return l["id"]


VLOC = adim("Sürüm metinleri", surum_metinleri)


# ---------------------------------------------------------------- 5) ekran görüntüleri
def ekran_goruntuleri():
    for tip, dosyalar in META["screenshots"].items():
        sets = call("GET", f"/appStoreVersionLocalizations/{VLOC}/appScreenshotSets")["data"]
        s = next((x for x in sets if x["attributes"]["screenshotDisplayType"] == tip), None)
        if not s:
            s = call("POST", "/appScreenshotSets", {"data": {"type": "appScreenshotSets",
                     "attributes": {"screenshotDisplayType": tip},
                     "relationships": {"appStoreVersionLocalization": {"data": {"type": "appStoreVersionLocalizations", "id": VLOC}}}}})["data"]
        mevcut = call("GET", f"/appScreenshotSets/{s['id']}/appScreenshots")["data"]
        istenen = [hashlib.md5(open(os.path.join(ROOT, y), "rb").read()).hexdigest() for y in dosyalar]
        if [m["attributes"].get("sourceFileChecksum") for m in mevcut] == istenen:
            print("   ekran görüntüleri zaten aynı, yeniden yüklenmedi:", tip)
            continue
        for eski in mevcut:
            call("DELETE", f"/appScreenshots/{eski['id']}")
        for yol in dosyalar:
            veri = open(os.path.join(ROOT, yol), "rb").read()
            ad = os.path.basename(yol)
            r = call("POST", "/appScreenshots", {"data": {"type": "appScreenshots",
                     "attributes": {"fileName": ad, "fileSize": len(veri)},
                     "relationships": {"appScreenshotSet": {"data": {"type": "appScreenshotSets", "id": s["id"]}}}}})["data"]
            for op in r["attributes"]["uploadOperations"]:
                parca = veri[op["offset"]:op["offset"] + op["length"]]
                h = {x["name"]: x["value"] for x in op.get("requestHeaders", [])}
                urllib.request.urlopen(urllib.request.Request(op["url"], data=parca, method=op["method"], headers=h)).read()
            call("PATCH", f"/appScreenshots/{r['id']}", {"data": {"type": "appScreenshots", "id": r["id"],
                 "attributes": {"uploaded": True, "sourceFileChecksum": hashlib.md5(veri).hexdigest()}}})
            print("   yüklendi:", ad)


if VLOC:
    adim("Ekran görüntüleri", ekran_goruntuleri)


# ---------------------------------------------------------------- 6) yaş derecelendirmesi
YENI_SORULAR = dict(META["ageRating"])


def yas():
    d = call("GET", f"/appInfos/{INFO_ID}/ageRatingDeclaration")["data"]
    temel = {k: "NONE" for k in (
        "alcoholTobaccoOrDrugUseOrReferences", "contests", "gamblingSimulated", "horrorOrFearThemes",
        "matureOrSuggestiveThemes", "medicalOrTreatmentInformation", "profanityOrCrudeHumor",
        "sexualContentGraphicAndNudity", "sexualContentOrNudity", "violenceCartoonOrFantasy",
        "violenceRealistic", "violenceRealisticProlongedGraphicOrSadistic")}
    temel.update({"gambling": False, "unrestrictedWebAccess": False})
    # 2025'te eklenen sorular Apple'da zorunlu: hepsi tek istekte gönderilir.
    # API'nin tanımadığı bir alan olursa o alan çıkarılıp yeniden denenir.
    tum = dict(temel)
    tum.update(YENI_SORULAR)
    for _ in range(len(YENI_SORULAR) + 1):
        try:
            call("PATCH", f"/ageRatingDeclarations/{d['id']}", {"data": {"type": "ageRatingDeclarations", "id": d["id"], "attributes": tum}}, quiet=True)
            break
        except urllib.error.HTTPError as e:
            body = getattr(e, "body", "")
            adlar = re.findall(r"'([A-Za-z]+)'", body)
            if "REQUIRED" in body and adlar:
                for k in adlar:
                    tum[k] = "NONE" if k.endswith(("References", "Themes", "Weapons", "Humor", "Nudity", "Realistic",
                                                   "Fantasy", "Information", "Simulated", "Contests", "Sadistic")) else False
                continue
            fazla = [k for k in adlar if k in tum and k in YENI_SORULAR]
            if fazla:
                for k in fazla:
                    tum.pop(k)
                continue
            print(f"HATA yaş derecelendirmesi -> {e.code} {body[:600]}")
            raise
    print("   yaş derecelendirmesi kaydedildi:", ", ".join(f"{k}={v}" for k, v in tum.items() if k in YENI_SORULAR))


if INFO_ID:
    adim("Yaş derecelendirmesi", yas)

# ---------------------------------------------------------------- 7) içerik hakları + inceleme bilgileri
adim("İçerik hakları", lambda: call("PATCH", f"/apps/{APP_ID}", {"data": {"type": "apps", "id": APP_ID,
     "attributes": {"contentRightsDeclaration": META["contentRights"]}}}))


def baska_uygulamadan_tel():
    """Aynı hesaptaki diğer uygulamaların inceleme bilgisindeki telefonu bulur (yalnızca okur)."""
    for a in call("GET", "/apps?limit=50")["data"]:
        if a["id"] == APP_ID:
            continue
        try:
            for v in call("GET", f"/apps/{a['id']}/appStoreVersions?limit=5", quiet=True)["data"]:
                d = call("GET", f"/appStoreVersions/{v['id']}/appStoreReviewDetail", quiet=True).get("data")
                if d and d["attributes"].get("contactPhone"):
                    print("   telefon şu uygulamanın inceleme bilgisinden alındı:", a["attributes"]["name"])
                    return d["attributes"]["contactPhone"]
        except urllib.error.HTTPError:
            continue
    return None


def inceleme():
    rv = dict(META["review"])
    tel = os.environ.get("ASC_TEL") or rv.get("contactPhone") or baska_uygulamadan_tel()
    rv.pop("contactPhone", None)
    if tel:
        rv["contactPhone"] = tel
    try:
        d = call("GET", f"/appStoreVersions/{SID}/appStoreReviewDetail", quiet=True).get("data")
    except urllib.error.HTTPError:
        d = None
    if d:
        if not tel and not d["attributes"].get("contactPhone"):
            eksikler.append("İnceleme iletişim telefonu yok: App Store Connect > sürüm > Uygulama İnceleme Bilgileri > Telefon "
                            "(ya da ASC_TEL gizli değeri, ör. +905xxxxxxxxx)")
        call("PATCH", f"/appStoreReviewDetails/{d['id']}", {"data": {"type": "appStoreReviewDetails", "id": d["id"], "attributes": rv}})
    else:
        if not tel:
            eksikler.append("İnceleme iletişim telefonu yok: ASC_TEL gizli değeri ekle (ör. +905xxxxxxxxx) ya da App Store Connect'te gir")
            return
        call("POST", "/appStoreReviewDetails", {"data": {"type": "appStoreReviewDetails", "attributes": rv,
             "relationships": {"appStoreVersion": {"data": {"type": "appStoreVersions", "id": SID}}}}})
    print("   iletişim ve inceleme notu yazıldı")


adim("İnceleme bilgileri", inceleme)


# ---------------------------------------------------------------- 8) derleme
MIN_BUILD = int(os.environ.get("MIN_BUILD", "0") or 0)   # bundan büyük numaralı derleme beklenir


def derleme():
    deadline = time.time() + int(os.environ.get("BEKLE_DK", "25")) * 60
    while True:
        builds = call("GET", f"/builds?filter[app]={APP_ID}&filter[preReleaseVersion.version]={VER}"
                             f"&filter[preReleaseVersion.platform]=IOS&sort=-uploadedDate&limit=5")["data"]
        if not builds:
            if time.time() > deadline:
                eksikler.append(f"{VER} sürümü için yüklenmiş derleme yok: önce 'İstanbul Boğazı - iOS TestFlight' işlemini çalıştır.")
                return None
            print(f"   {VER} sürümünün derlemesi bekleniyor…")
            time.sleep(60)
            continue
        son = builds[0]
        a = son["attributes"]
        print(f"   derleme {a['version']}: {a['processingState']}")
        if MIN_BUILD and int(a["version"]) <= MIN_BUILD:
            if time.time() > deadline:
                eksikler.append(f"{MIN_BUILD} numaradan yeni derleme gelmedi: biraz sonra yeniden çalıştır.")
                return None
            print(f"   {MIN_BUILD} numaradan yeni derleme bekleniyor…")
            time.sleep(60)
            continue
        if a["processingState"] == "VALID":
            break
        if a["processingState"] in ("INVALID", "FAILED"):
            eksikler.append("Son derleme Apple tarafından reddedildi: App Store Connect > TestFlight'a ve e-postana bak.")
            return None
        if time.time() > deadline:
            eksikler.append("Derleme hâlâ işleniyor: biraz sonra bu işlemi yeniden çalıştır.")
            return None
        time.sleep(60)
    # şifreleme beyanı (Info.plist'te ITSAppUsesNonExemptEncryption=false var; yine de boşsa doldur)
    if a.get("usesNonExemptEncryption") is None:
        try:
            call("PATCH", f"/builds/{son['id']}", {"data": {"type": "builds", "id": son["id"], "attributes": {"usesNonExemptEncryption": False}}}, quiet=True)
        except urllib.error.HTTPError:
            pass
    call("PATCH", f"/appStoreVersions/{SID}/relationships/build", {"data": {"type": "builds", "id": son["id"]}})
    print("   derleme sürüme bağlandı:", a["version"])
    return son["id"]


BUILD = adim("Derleme", derleme)

# ---------------------------------------------------------------- elle yapılacaklar
def fiyat():
    try:
        ps = call("GET", f"/apps/{APP_ID}/appPriceSchedule/manualPrices?limit=1", quiet=True)
        if ps.get("data"):
            print("   fiyat planı zaten var"); return
    except urllib.error.HTTPError:
        pass
    pts = call("GET", f"/apps/{APP_ID}/appPricePoints?filter[territory]=USA&limit=200")["data"]
    sifir = next(x for x in pts if float(x["attributes"]["customerPrice"]) == 0)
    call("POST", "/appPriceSchedules", {"data": {"type": "appPriceSchedules", "relationships": {
        "app": {"data": {"type": "apps", "id": APP_ID}},
        "baseTerritory": {"data": {"type": "territories", "id": "USA"}},
        "manualPrices": {"data": [{"type": "appPrices", "id": "${p0}"}]}}},
        "included": [{"type": "appPrices", "id": "${p0}", "attributes": {"startDate": None},
                      "relationships": {"appPricePoint": {"data": {"type": "appPricePoints", "id": sifir["id"]}}}}]})
    print("   fiyat: Ücretsiz")


def cin_kapat(av_id):
    """Çin anakarası ek belge (güvenlik değerlendirmesi, AIGC beyanı) istediği için kapatılır."""
    url = API.replace("/v1", "/v2") + f"/appAvailabilities/{av_id}/territoryAvailabilities?include=territory&limit=200"
    while url:
        r = call("GET", url)
        for t in r["data"]:
            ter = t["relationships"]["territory"]["data"]["id"]
            if ter == "CHN":
                if t["attributes"].get("available"):
                    call("PATCH", f"/territoryAvailabilities/{t['id']}", {"data": {"type": "territoryAvailabilities",
                         "id": t["id"], "attributes": {"available": False}}})
                print("   Çin anakarası kapalı"); return
        url = r.get("links", {}).get("next")


def ulkeler():
    try:
        av = call("GET", f"/apps/{APP_ID}/appAvailabilityV2", quiet=True)["data"]
        print("   ülke kullanılabilirliği zaten var")
        cin_kapat(av["id"]); return
    except urllib.error.HTTPError:
        pass
    ter, url = [], "/territories?limit=200"
    while url:
        r = call("GET", url); ter += [t["id"] for t in r["data"]]; url = r.get("links", {}).get("next")
    body = {"data": {"type": "appAvailabilities", "attributes": {"availableInNewTerritories": True},
            "relationships": {"app": {"data": {"type": "apps", "id": APP_ID}},
                              "territoryAvailabilities": {"data": [{"type": "territoryAvailabilities", "id": f"${{t{i}}}"} for i in range(len(ter))]}}},
            "included": [{"type": "territoryAvailabilities", "id": f"${{t{i}}}", "attributes": {"available": t != "CHN"},
                          "relationships": {"territory": {"data": {"type": "territories", "id": t}}}} for i, t in enumerate(ter)]}
    call("POST", API.replace("/v1", "/v2") + "/appAvailabilities", body)
    print(f"   {len(ter) - 1} ülkede kullanılabilir (Çin anakarası kapalı)")


adim("Fiyat (ücretsiz)", fiyat)
adim("Ülkeler (tümü)", ulkeler)
print("\n== Kontroller")
eksikler.append("App Privacy (Uygulama Gizliliği) formu API ile doldurulamıyor: yanıtlar kosk/app-store/README.md içinde. "
                "Formu bir kez doldurup 'Yayımla' demen yeterli.")

# ---------------------------------------------------------------- 9) incelemeye gönder
if GONDER:
    def gonder():
        if not BUILD:
            raise RuntimeError("bağlı derleme yok")
        if "VIDEO_LINK" in META["review"].get("notes", ""):
            raise RuntimeError("inceleme notunda ekran kaydı bağlantısı eksik (VIDEO_LINK)")
        # Reddedilmiş (çözülmemiş sorunlu) ya da hazırlanan bir gönderim varsa onu yeniden gönder
        acik = call("GET", f"/reviewSubmissions?filter[app]={APP_ID}&filter[platform]=IOS"
                           f"&filter[state]=UNRESOLVED_ISSUES,READY_FOR_REVIEW&limit=5")["data"]
        if acik:
            sub = acik[0]
            print("   mevcut gönderim:", sub["attributes"].get("state"))
            try:
                call("POST", "/reviewSubmissionItems", {"data": {"type": "reviewSubmissionItems",
                     "relationships": {"reviewSubmission": {"data": {"type": "reviewSubmissions", "id": sub["id"]}},
                                       "appStoreVersion": {"data": {"type": "appStoreVersions", "id": SID}}}}})
            except urllib.error.HTTPError:
                pass   # sürüm zaten bu gönderimde ya da eksik var (yukarıdaki HATA)
        else:
            sub = call("POST", "/reviewSubmissions", {"data": {"type": "reviewSubmissions", "attributes": {"platform": "IOS"},
                       "relationships": {"app": {"data": {"type": "apps", "id": APP_ID}}}}})["data"]
            call("POST", "/reviewSubmissionItems", {"data": {"type": "reviewSubmissionItems",
                 "relationships": {"reviewSubmission": {"data": {"type": "reviewSubmissions", "id": sub["id"]}},
                                   "appStoreVersion": {"data": {"type": "appStoreVersions", "id": SID}}}}})
        # Ekran görüntüleri Apple'da işlenene kadar sürüm "hazır değil" sayılır: bekle
        if VLOC:
            for _ in range(30):
                bekleyen = []
                for st in call("GET", f"/appStoreVersionLocalizations/{VLOC}/appScreenshotSets")["data"]:
                    for sc in call("GET", f"/appScreenshotSets/{st['id']}/appScreenshots")["data"]:
                        durum = ((sc["attributes"].get("assetDeliveryState") or {}).get("state"))
                        if durum != "COMPLETE":
                            bekleyen.append(durum)
                if not bekleyen:
                    break
                print("   ekran görüntüleri işleniyor:", bekleyen)
                time.sleep(30)
        son_hata = None
        for _ in range(10):
            try:
                call("PATCH", f"/reviewSubmissions/{sub['id']}", {"data": {"type": "reviewSubmissions", "id": sub["id"],
                     "attributes": {"submitted": True}}})
                son_hata = None
                break
            except urllib.error.HTTPError as e:
                son_hata = e
                if "not ready" not in getattr(e, "body", ""):
                    raise
                print("   sürüm henüz hazır değil, 60 sn sonra yeniden denenecek")
                time.sleep(60)
        if son_hata:
            raise son_hata
        print("   İNCELEMEYE GÖNDERİLDİ. Sonuç 1–3 gün içinde e-postayla gelir.")
    adim("İncelemeye gönder", gonder)
else:
    print("\n(İncelemeye gönderilmedi. Göndermek için kosk/app-store/tetik.txt ilk satırını 'evet' yap.)")

print("\n== EKSİKLER / ELLE YAPILACAKLAR" if eksikler else "\nEksik yok.")
for e in eksikler:
    print(" -", e)
print("Bitti.")
