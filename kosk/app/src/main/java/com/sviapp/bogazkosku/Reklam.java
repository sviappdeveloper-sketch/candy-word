package com.sviapp.bogazkosku;

import android.app.Activity;
import android.content.Context;
import android.content.SharedPreferences;

import com.google.android.gms.ads.AdRequest;
import com.google.android.gms.ads.FullScreenContentCallback;
import com.google.android.gms.ads.LoadAdError;
import com.google.android.gms.ads.MobileAds;
import com.google.android.gms.ads.initialization.InitializationStatus;
import com.google.android.gms.ads.initialization.OnInitializationCompleteListener;
import com.google.android.gms.ads.interstitial.InterstitialAd;
import com.google.android.gms.ads.interstitial.InterstitialAdLoadCallback;

/* Geçiş reklamı: 5 dakikada en fazla 1. Sayfa yalnızca bölüm bitip ana ekrana dönülürken çağırır. */
class Reklam {
    static final long ARALIK_MS = 5 * 60 * 1000L;
    /* Google'ın DENEME reklam birimi; yayından önce kendi birimimizle değişecek */
    private static final String BIRIM = "ca-app-pub-3940256099942544/1033173712";
    private final Activity act;
    private final SharedPreferences not;
    private InterstitialAd hazir;
    private boolean yukleniyor;

    Reklam(Activity a) {
        act = a;
        not = a.getSharedPreferences("reklam", Context.MODE_PRIVATE);
        /* İlk açılışta sayaç şimdi başlar: ilk 5 dakika reklam yok */
        if (not.getLong("son", 0) == 0) isaretle();
        MobileAds.initialize(a, new OnInitializationCompleteListener() {
            @Override
            public void onInitializationComplete(InitializationStatus s) {
                yukle();
            }
        });
    }

    private void isaretle() {
        not.edit().putLong("son", System.currentTimeMillis()).apply();
    }

    private void yukle() {
        if (hazir != null || yukleniyor || act.isFinishing()) return;
        yukleniyor = true;
        InterstitialAd.load(act, BIRIM, new AdRequest.Builder().build(), new InterstitialAdLoadCallback() {
            @Override
            public void onAdLoaded(InterstitialAd ad) {
                yukleniyor = false;
                hazir = ad;
            }

            @Override
            public void onAdFailedToLoad(LoadAdError e) {
                yukleniyor = false;
            }
        });
    }

    void goster() {
        long gecen = System.currentTimeMillis() - not.getLong("son", 0);
        /* Telefon saati geri alınırsa sayaç yeniden başlar */
        if (gecen < 0) { isaretle(); return; }
        if (gecen < ARALIK_MS) return;
        if (hazir == null) { yukle(); return; }
        InterstitialAd ad = hazir;
        hazir = null;
        ad.setFullScreenContentCallback(new FullScreenContentCallback() {
            @Override
            public void onAdShowedFullScreenContent() {
                isaretle();
            }

            @Override
            public void onAdDismissedFullScreenContent() {
                yukle();
            }
        });
        ad.show(act);
    }
}
