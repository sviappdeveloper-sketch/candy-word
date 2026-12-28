import UIKit
import GoogleMobileAds
import UserMessagingPlatform

// Geçiş reklamı: 10 dakikada en fazla 1 (Android'deki Reklam.java ile aynı kural).
// Sayfa yalnızca bölüm bitip ana ekrana dönülürken çağırır. İlk açılışta ilk 10 dakika reklam yok.
final class Reklam: NSObject, FullScreenContentDelegate {
  static let aralik: TimeInterval = 10 * 60
  private weak var host: UIViewController?
  private let izinDegisti: (Bool) -> Void
  private var hazir: InterstitialAd?
  private var yukleniyor = false
  private var basladi = false
  private let birim: String = (Bundle.main.object(forInfoDictionaryKey: "ReklamBirimi") as? String) ?? ""

  init(host: UIViewController, izinDegisti: @escaping (Bool) -> Void) {
    self.host = host
    self.izinDegisti = izinDegisti
    super.init()
    if UserDefaults.standard.double(forKey: "reklamSon") == 0 { isaretle() }
    // Reklam izni (AB/İngiltere için Google UMP): gerekiyorsa pencere açılır, sonra reklamlar başlar
    ConsentInformation.shared.requestConsentInfoUpdate(with: RequestParameters()) { [weak self] _ in
      guard let self = self, let h = self.host else { return }
      ConsentForm.loadAndPresentIfRequired(from: h) { [weak self] _ in
        self?.bildir()
        self?.baslat()
      }
      self.bildir()
    }
    if ConsentInformation.shared.canRequestAds { baslat() }
  }

  private func bildir() {
    izinDegisti(ConsentInformation.shared.privacyOptionsRequirementStatus == .required)
  }

  private func baslat() {
    guard ConsentInformation.shared.canRequestAds, !basladi else { return }
    basladi = true
    MobileAds.shared.start { [weak self] _ in self?.yukle() }
  }

  func secenekleriAc() {
    guard let h = host else { return }
    ConsentForm.presentPrivacyOptionsForm(from: h) { [weak self] _ in self?.baslat() }
  }

  private func isaretle() { UserDefaults.standard.set(Date().timeIntervalSince1970, forKey: "reklamSon") }

  private func yukle() {
    guard hazir == nil, !yukleniyor, basladi, !birim.isEmpty else { return }
    yukleniyor = true
    InterstitialAd.load(with: birim, request: Request()) { [weak self] ad, _ in
      self?.yukleniyor = false
      self?.hazir = ad
    }
  }

  func goster() {
    let gecen = Date().timeIntervalSince1970 - UserDefaults.standard.double(forKey: "reklamSon")
    if gecen < 0 { isaretle(); return }   // saat geri alınırsa sayaç yeniden başlar
    if gecen < Self.aralik { return }
    guard let ad = hazir, let h = host else { yukle(); return }
    hazir = nil
    ad.fullScreenContentDelegate = self
    ad.present(from: h)
  }

  func adWillPresentFullScreenContent(_ ad: FullScreenPresentingAd) { isaretle() }
  func adDidDismissFullScreenContent(_ ad: FullScreenPresentingAd) { yukle() }
  func ad(_ ad: FullScreenPresentingAd, didFailToPresentFullScreenContentWithError error: Error) { yukle() }
}
