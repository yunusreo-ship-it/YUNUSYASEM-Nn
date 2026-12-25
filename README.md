# Sonsuz Stickman - APK
Bu klasör telefona kurulabilir APK üretmek için hazırdır. Uygulama simgesi ve açılış ekranı assets/ klasöründeki fotoğraftan yapılır.

## Yol 1: Bilgisayar gerekmeden (GitHub)
1. github.com'da ücretsiz hesap aç, yeni bir depo (repository) oluştur.
2. Bu klasörün içindekilerin hepsini (.github klasörü dahil) depoya yükle.
3. Depoda Actions sekmesi > "APK Derle" > Run workflow.
4. 5-10 dakika sonra işlem bitince sayfanın altındaki Artifacts bölümünden "stickman-apk" dosyasını indir. İçinden app-debug.apk çıkar.
5. APK'yı telefona gönder, aç, "bilinmeyen kaynaklara izin ver" de ve kur.

## Yol 2: Bilgisayarda
Node.js 20, Java 17 ve Android Studio kurulu olmalı. Klasörde sırayla:
    npm install
    npx cap add android
    npx capacitor-assets generate --android
    npx cap sync android
    cd android && gradlew assembleDebug      (Mac/Linux: ./gradlew assembleDebug)
APK: android/app/build/outputs/apk/debug/app-debug.apk

## Çok oyunculu
APK içinde oyun kendi dosyasından açıldığı için 🌐 panelindeki "Sunucu adresi" kutusuna bilgisayarın adresini yaz (ör. http://192.168.1.5:8000). Bilgisayarda server.py veya server.js çalışıyor olmalı, telefonlar aynı Wi-Fi'de olmalı.

## Simgeyi değiştirmek
assets/icon-only.png, icon-foreground.png, icon-background.png ve splash.png dosyalarını değiştirip APK'yı yeniden derle.
