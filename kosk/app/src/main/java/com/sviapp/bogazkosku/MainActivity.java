package com.sviapp.bogazkosku;

import android.app.Activity;
import android.app.backup.BackupManager;
import android.content.Intent;
import android.net.Uri;
import android.graphics.Color;
import android.os.Build;
import android.os.Bundle;
import android.view.DisplayCutout;
import android.view.View;
import android.view.WindowInsets;
import android.view.WindowManager;
import android.webkit.JavascriptInterface;
import android.webkit.ValueCallback;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.window.OnBackInvokedDispatcher;

import androidx.webkit.WebViewAssetLoader;

import java.util.Locale;

public class MainActivity extends Activity {
    private WebView web;
    private Reklam reklam;
    /* Çentik / kamera deliği boşlukları (CSS pikseli) */
    private float insetTop = 0, insetBottom = 0;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        if (Build.VERSION.SDK_INT >= 28) {
            WindowManager.LayoutParams lp = getWindow().getAttributes();
            lp.layoutInDisplayCutoutMode = WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES;
            getWindow().setAttributes(lp);
        }
        web = new WebView(this);
        web.setBackgroundColor(Color.parseColor("#0E1B33"));
        web.setOverScrollMode(View.OVER_SCROLL_NEVER);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setMediaPlaybackRequiresUserGesture(false);
        /* Telefonun yazı boyutu ayarı oyun yerleşimini bozmasın */
        s.setTextZoom(100);

        final WebViewAssetLoader loader = new WebViewAssetLoader.Builder()
                .addPathHandler("/assets/", new WebViewAssetLoader.AssetsPathHandler(this))
                .build();
        web.setWebViewClient(new WebViewClient() {
            @Override
            public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest request) {
                return loader.shouldInterceptRequest(request.getUrl());
            }

            @Override
            public void onPageFinished(WebView view, String url) {
                pushInsets();
            }
        });
        web.setOnApplyWindowInsetsListener(new View.OnApplyWindowInsetsListener() {
            @Override
            public WindowInsets onApplyWindowInsets(View v, WindowInsets insets) {
                if (Build.VERSION.SDK_INT >= 28) {
                    DisplayCutout c = insets.getDisplayCutout();
                    float d = getResources().getDisplayMetrics().density;
                    insetTop = c == null ? 0 : c.getSafeInsetTop() / d;
                    insetBottom = c == null ? 0 : c.getSafeInsetBottom() / d;
                    pushInsets();
                }
                return insets;
            }
        });
        reklam = new Reklam(this);
        web.addJavascriptInterface(new Kopru(), "Yerel");
        setContentView(web);
        immersive();
        /* Android 13+ (ve hedef 36'da zorunlu): geri tuşu bu geri çağrıyla gelir */
        if (Build.VERSION.SDK_INT >= 33) {
            getOnBackInvokedDispatcher().registerOnBackInvokedCallback(
                    OnBackInvokedDispatcher.PRIORITY_DEFAULT, this::geri);
        }
        web.loadUrl("https://appassets.androidplatform.net/assets/index.html");
    }

    /* Sayfanın kullandığı küçük köprü: kalıcı kayıt (Google yedeğine girer) ve reklam */
    private class Kopru {
        @JavascriptInterface
        public void yaz(String json) {
            getSharedPreferences("kayit", MODE_PRIVATE).edit().putString("oyun", json).apply();
        }

        @JavascriptInterface
        public String oku() {
            return getSharedPreferences("kayit", MODE_PRIVATE).getString("oyun", "");
        }

        /* Ayarlar: Reklam izinleri düğmesi (yalnız AB/İngiltere gibi izin gereken yerlerde) */
        @JavascriptInterface
        public boolean izinVar() {
            return reklam != null && reklam.secenekVar();
        }

        @JavascriptInterface
        public void izinAc() {
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    if (reklam != null) reklam.secenekleriAc();
                }
            });
        }

        /* Gizlilik politikası gibi sayfaları telefonun tarayıcısında açar (yalnız https) */
        @JavascriptInterface
        public void adresAc(String adres) {
            if (adres == null || !adres.startsWith("https://")) return;
            try {
                startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(adres)));
            } catch (Exception e) {
                /* tarayıcı yoksa sessiz geç */
            }
        }

        @JavascriptInterface
        public void reklam() {
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    if (reklam != null) reklam.goster();
                }
            });
        }
    }

    private void pushInsets() {
        if (web == null) return;
        web.evaluateJavascript(String.format(Locale.US,
                "document.documentElement.style.setProperty('--sat','%.1fpx');"
                        + "document.documentElement.style.setProperty('--sab','%.1fpx');"
                        + "window.dispatchEvent(new Event('resize'));", insetTop, insetBottom), null);
    }

    @SuppressWarnings("deprecation")
    private void immersive() {
        getWindow().getDecorView().setSystemUiVisibility(
                View.SYSTEM_UI_FLAG_LAYOUT_STABLE
                        | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION
                        | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN
                        | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
                        | View.SYSTEM_UI_FLAG_FULLSCREEN
                        | View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY);
    }

    @Override
    public void onWindowFocusChanged(boolean hasFocus) {
        super.onWindowFocusChanged(hasFocus);
        if (hasFocus) immersive();
    }

    /* Geri tuşu: pencereleri ve ekranları sırayla kapatır, ana ekranda iki kez basınca çıkar. */
    @Override
    @SuppressWarnings("deprecation")
    public void onBackPressed() {
        geri();
    }

    private void geri() {
        if (web == null) { finish(); return; }
        web.evaluateJavascript("(window.gameBack?window.gameBack():'exit')", new ValueCallback<String>() {
            @Override
            public void onReceiveValue(String v) {
                if (v != null && v.contains("exit")) finish();
            }
        });
    }

    @Override
    protected void onPause() {
        super.onPause();
        if (web != null) {
            web.evaluateJavascript("window.Sfx&&Sfx.pause()", null);
            web.onPause();
        }
        new BackupManager(this).dataChanged();
    }

    @Override
    protected void onResume() {
        super.onResume();
        if (web != null) {
            web.onResume();
            web.evaluateJavascript("window.Sfx&&Sfx.resume()", null);
        }
    }

    @Override
    protected void onDestroy() {
        if (web != null) {
            web.destroy();
            web = null;
        }
        super.onDestroy();
    }
}
