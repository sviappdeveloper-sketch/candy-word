import UIKit
import WebKit

// =====================================================================
// İstanbul Boğazı iOS kabuğu (Bulmaca Sayfası düzeni).
// Oyun (Android'deki assets/ klasörü) uygulamanın içinden "bogaz://app/" adresiyle açılır.
// Sayfa Android'deki gibi window.Yerel köprüsünü görür:
//   yaz(json) / oku()  -> kalıcı kayıt: telefonda (UserDefaults) ve iCloud'da (anahtar-değer deposu)
//   reklam()           -> geçiş reklamı (10 dakikada en fazla 1, Reklam.swift)
//   izinVar() / izinAc() -> AB/İngiltere reklam izinleri
//   adresAc(url)       -> https bağlantısını Safari'de açar
// =====================================================================
final class GameViewController: UIViewController {
  static let background = UIColor(red: 0.055, green: 0.106, blue: 0.2, alpha: 1)   // #0E1B33
  static let scheme = "bogaz"

  private var web: WKWebView!
  private var reklam: Reklam!

  override var prefersStatusBarHidden: Bool { true }
  override var prefersHomeIndicatorAutoHidden: Bool { true }
  override var supportedInterfaceOrientations: UIInterfaceOrientationMask { .portrait }

  override func viewDidLoad() {
    super.viewDidLoad()
    view.backgroundColor = Self.background

    let cfg = WKWebViewConfiguration()
    let bundle = Bundle.main
    if let root = bundle.url(forResource: "web", withExtension: nil) ?? bundle.url(forResource: "assets", withExtension: nil) {
      cfg.setURLSchemeHandler(BundleSchemeHandler(root: root), forURLScheme: Self.scheme)
    }
    cfg.allowsInlineMediaPlayback = true
    cfg.mediaTypesRequiringUserActionForPlayback = []
    cfg.userContentController.add(WeakMessageHandler(self), name: "yerel")
    cfg.userContentController.addUserScript(WKUserScript(source: Self.bridgeJS(kayit: Kayit.oku()),
                                                         injectionTime: .atDocumentStart, forMainFrameOnly: true))

    web = WKWebView(frame: view.bounds, configuration: cfg)
    web.autoresizingMask = [.flexibleWidth, .flexibleHeight]
    web.isOpaque = false
    web.backgroundColor = Self.background
    web.scrollView.backgroundColor = Self.background
    web.scrollView.bounces = false
    web.scrollView.isScrollEnabled = false
    web.scrollView.contentInsetAdjustmentBehavior = .never
    web.allowsLinkPreview = false
    web.allowsBackForwardNavigationGestures = false
    web.navigationDelegate = self
    view.addSubview(web)

    reklam = Reklam(host: self) { [weak self] var_ in self?.izinBildir(var_) }

    let nc = NotificationCenter.default
    nc.addObserver(self, selector: #selector(arkaPlan), name: UIApplication.didEnterBackgroundNotification, object: nil)
    nc.addObserver(self, selector: #selector(onPlan), name: UIApplication.willEnterForegroundNotification, object: nil)

    web.load(URLRequest(url: URL(string: "\(Self.scheme)://app/index.html")!))
  }

  @objc private func arkaPlan() { web?.evaluateJavaScript("window.Sfx&&Sfx.pause()", completionHandler: nil) }
  @objc private func onPlan() { web?.evaluateJavaScript("window.Sfx&&Sfx.resume()", completionHandler: nil) }

  // Çentik ve alt çizgi: Android'deki gibi CSS --sat / --sab değişkenlerine yazılır
  override func viewSafeAreaInsetsDidChange() {
    super.viewSafeAreaInsetsDidChange()
    pushInsets()
  }
  private func pushInsets() {
    let i = view.safeAreaInsets
    web?.evaluateJavaScript("document.documentElement.style.setProperty('--sat','\(Int(i.top))px');"
      + "document.documentElement.style.setProperty('--sab','\(Int(i.bottom))px');"
      + "window.dispatchEvent(new Event('resize'));", completionHandler: nil)
  }

  private func izinBildir(_ var_: Bool) {
    web?.evaluateJavaScript("window.__izinVar=\(var_ ? "true" : "false")", completionHandler: nil)
  }

  // Kayıt sayfa açılmadan betiğe gömülür, böylece oku() Android'deki gibi hemen döner
  private static func bridgeJS(kayit: String) -> String {
    let data = (try? JSONSerialization.data(withJSONObject: [kayit], options: [])) ?? Data("[\"\"]".utf8)
    let arr = String(data: data, encoding: .utf8) ?? "[\"\""
    return """
    (function(){
      var k = \(arr)[0];
      function post(o){ try { window.webkit.messageHandlers.yerel.postMessage(o); } catch(e){} }
      window.__izinVar = false;
      window.Yerel = {
        yaz: function(j){ k = String(j); post({cmd:'yaz', json:k}); },
        oku: function(){ return k; },
        reklam: function(){ post({cmd:'reklam'}); },
        izinVar: function(){ return !!window.__izinVar; },
        izinAc: function(){ post({cmd:'izinAc'}); },
        adresAc: function(u){ post({cmd:'adresAc', url:String(u)}); }
      };
      window.KoskiOS = true;
    })();
    """
  }

  fileprivate func handle(_ body: [String: Any]) {
    switch body["cmd"] as? String {
    case "yaz":
      if let j = body["json"] as? String { Kayit.yaz(j) }
    case "reklam":
      reklam.goster()
    case "izinAc":
      reklam.secenekleriAc()
    case "adresAc":
      if let s = body["url"] as? String, s.hasPrefix("https://"), let u = URL(string: s) { UIApplication.shared.open(u) }
    default:
      break
    }
  }
}

// Kalıcı kayıt: telefonda UserDefaults, ayrıca iCloud anahtar-değer deposu (aynı Apple hesabıyla yeni telefona taşınır)
enum Kayit {
  private static let anahtar = "oyun"
  static func yaz(_ json: String) {
    UserDefaults.standard.set(json, forKey: anahtar)
    let ic = NSUbiquitousKeyValueStore.default
    if json.utf8.count < 900_000 {
      ic.set(json, forKey: anahtar)
      ic.synchronize()
    }
  }
  // Telefondaki kayıt varsa o; yoksa (yeni telefon, yeniden kurulum) iCloud'dakini döndürür
  static func oku() -> String {
    let ic = NSUbiquitousKeyValueStore.default
    ic.synchronize()
    if let yerel = UserDefaults.standard.string(forKey: anahtar), !yerel.isEmpty { return yerel }
    return ic.string(forKey: anahtar) ?? ""
  }
}

extension GameViewController: WKNavigationDelegate {
  func webView(_ webView: WKWebView, didFinish navigation: WKNavigation!) { pushInsets() }
  func webView(_ webView: WKWebView, decidePolicyFor action: WKNavigationAction,
               decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
    guard let url = action.request.url else { decisionHandler(.allow); return }
    if url.scheme == Self.scheme || url.scheme == "about" || url.scheme == "blob" || url.scheme == "data" {
      decisionHandler(.allow); return
    }
    // Ana çerçevede dış bağlantı Safari'de açılır; alt çerçeveler (Firebase vb.) serbest
    if action.targetFrame?.isMainFrame ?? true, url.scheme == "https" || url.scheme == "http" {
      UIApplication.shared.open(url)
      decisionHandler(.cancel); return
    }
    decisionHandler(.allow)
  }
  // WebView süreci kapanırsa (bellek) yeniden yükle
  func webViewWebContentProcessDidTerminate(_ webView: WKWebView) { webView.reload() }
}

// WKUserContentController denetleyiciyi güçlü tutar; döngüyü kırmak için zayıf aracı
private final class WeakMessageHandler: NSObject, WKScriptMessageHandler {
  weak var target: GameViewController?
  init(_ t: GameViewController) { target = t }
  func userContentController(_ c: WKUserContentController, didReceive message: WKScriptMessage) {
    if let body = message.body as? [String: Any] { target?.handle(body) }
  }
}

// Uygulama içindeki oyun klasörünü "bogaz://app/..." adresinden sunar
private final class BundleSchemeHandler: NSObject, WKURLSchemeHandler {
  let root: URL
  init(root: URL) { self.root = root.standardizedFileURL }

  func webView(_ webView: WKWebView, start task: WKURLSchemeTask) {
    guard let url = task.request.url else { task.didFailWithError(URLError(.badURL)); return }
    var path = url.path
    if path.isEmpty || path == "/" { path = "/index.html" }
    let file = root.appendingPathComponent(String(path.dropFirst())).standardizedFileURL
    guard file.path.hasPrefix(root.path), let data = try? Data(contentsOf: file) else {
      let r = HTTPURLResponse(url: url, statusCode: 404, httpVersion: "HTTP/1.1", headerFields: ["Content-Type": "text/plain"])!
      task.didReceive(r); task.didReceive(Data()); task.didFinish(); return
    }
    let headers = ["Content-Type": Self.mime(file.pathExtension), "Content-Length": String(data.count),
                   "Cache-Control": "no-cache", "Access-Control-Allow-Origin": "*"]
    let r = HTTPURLResponse(url: url, statusCode: 200, httpVersion: "HTTP/1.1", headerFields: headers)!
    task.didReceive(r); task.didReceive(data); task.didFinish()
  }
  func webView(_ webView: WKWebView, stop task: WKURLSchemeTask) {}

  static func mime(_ ext: String) -> String {
    switch ext.lowercased() {
    case "html", "htm": return "text/html; charset=utf-8"
    case "js", "mjs": return "text/javascript; charset=utf-8"
    case "css": return "text/css; charset=utf-8"
    case "json", "webmanifest": return "application/json"
    case "png": return "image/png"
    case "jpg", "jpeg": return "image/jpeg"
    case "webp": return "image/webp"
    case "svg": return "image/svg+xml"
    case "mp3": return "audio/mpeg"
    case "ogg": return "audio/ogg"
    case "m4a": return "audio/mp4"
    case "wav": return "audio/wav"
    case "woff2": return "font/woff2"
    case "woff": return "font/woff"
    case "ttf": return "font/ttf"
    case "otf": return "font/otf"
    case "txt": return "text/plain; charset=utf-8"
    default: return "application/octet-stream"
    }
  }
}
