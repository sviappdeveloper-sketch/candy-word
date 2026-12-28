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
import com.google.android.ump.ConsentInformation;
import com.google.android.ump.ConsentRequestParameters;
import com.google.android.ump.UserMessagingPlatform;

import java.util.concurrent.atomic.AtomicBoolean;

/* Geçiş reklamı: 10 dakikada en fazla 1. Sayfa yalnızca bölüm bitip ana ekrana dönülürken çağırır. */
class Reklam {
    static final long ARALIK_MS = 10 * 60 * 1000L;
    /* AdMob birimi: Bolum sonu gecis */
    private static final String BIRIM = "ca-app-pub-5425620592844224/6156288037";
    private final Activity act;
    private final SharedPreferences not;
    private InterstitialAd hazir;
    private boolean yukleniyor;
    private final ConsentInformation izin;
    private final AtomicBoolean basladi = new AtomicBoolean(false);

    Reklam(Activity a) {
        act = a;
        not = a.getSharedPreferences("reklam", Context.MODE_PRIVATE);
        /* İlk açılışta sayaç şimdi başlar: ilk 10 dakika reklam yok */
        if (not.getLong("son", 0) == 0) isaretle();
        /* Reklam izni (AB/İngiltere için Google UMP): gerekiyorsa pencere açılır, sonra reklamlar başlar. */
        izin = UserMessagingPlatform.getConsentInformation(a);
        izin.requestConsentInfoUpdate(a, new ConsentRequestParameters.Builder().build(),
                () -> UserMessagingPlatform.loadAndShowConsentFormIfRequired(a, hata -> baslat()),
                hata -> baslat());
        /* Önceki açılıştan kalan izin varsa beklemeden başla */
        if (izin.canRequestAds()) baslat();
    }

    private void baslat() {
        if (!izin.canRequestAds() || basladi.getAndSet(true)) return;
        MobileAds.initialize(act, new OnInitializationCompleteListener() {
            @Override
            public void onInitializationComplete(InitializationStatus s) {
                yukle();
            }
        });
    }

    /* Ayarlar'daki "Reklam izinleri" düğmesi gösterilsin mi */
    boolean secenekVar() {
        return izin.getPrivacyOptionsRequirementStatus() == ConsentInformation.PrivacyOptionsRequirementStatus.REQUIRED;
    }

    void secenekleriAc() {
        UserMessagingPlatform.showPrivacyOptionsForm(act, hata -> baslat());
    }

    private void isaretle() {
        not.edit().putLong("son", System.currentTimeMillis()).apply();
    }

    private void yukle() {
        if (hazir != null || yukleniyor || act.isFinishing() || !basladi.get()) return;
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
