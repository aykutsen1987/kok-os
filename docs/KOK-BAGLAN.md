# Kök Bağlan 1.0 – Kılavuz

## Hızlı başlangıç
1. Kök OS'ta **Uygulamalar › Kök Bağlan**'ı açın ve sağ üstteki anahtarı çalıştırın (komut satırı: `kok-baglan ac`).
2. Telefon ve bilgisayar **aynı Wi-Fi**'de olsun (ya da USB, ya da Tailscale – aşağıya bakın).
3. Telefonla penceredeki **QR kodu** okutun ya da tarayıcıya adresi yazın (`https://kok-XXXX.local:8443`; XXXX bu bilgisayara özgüdür ve pencerede yazar, ya da IP adresi).
4. Tarayıcı "güvenli değil" derse **Gelişmiş › Devam et** deyin. Kalıcı çözüm: eşleşme sayfasındaki **sertifikayı indirip yükleyin** (bir kez; Android/iPhone adımları orada yazar). Sertifika bu bilgisayarda üretilir; CA parmak izi pencerede görünür.
5. Pencerede görünen **6 haneli kodu** girin. Bir kez eşleşirsiniz; sonraki girişlerde kod gerekmez.

## USB ile (Android)
1. Telefonda **Ayarlar › Telefon hakkında** › "Yapı numarası"na 7 kez dokunun, sonra **Geliştirici seçenekleri › USB hata ayıklama**'yı açın.
2. Kabloyu takın, telefondaki "izin ver" sorusunu onaylayın.
3. Kök Bağlan açıksa tünel kendiliğinden kurulur ve masaüstünde bildirim çıkar. Elle: `kok-baglan usb` ya da penceredeki **USB ile bağlan**.
4. Telefonda `https://localhost:8443` açılır (WiFi gerekmez). İlk seferde kodu girin.

**iPhone/iPad USB:** Ayarlar › Kişisel Erişim Noktası'nı açıp kabloyla bağlanın; Linux'ta `ipheth` ağı kurar, sonra `https://kok-XXXX.local:8443` ya da IP adresi çalışır.
**Farklı ağdan:** iki cihaza da Tailscale kurun; Tailscale adresleri (100.x.x.x) kabul edilir.

## Özellikler ve varsayılanlar
Pano, dosya, bildirim, Bırak, hızlı düğmeler ve USB varsayılan **açık**; **Uzaktan kumanda**, **Ekran paylaşımı**, **Ses aktarımı**, **Telefon mikrofonu** ve **Telefon kamerası** ve **İkinci masaüstü** ve **Bilgisayar geçişi** varsayılan **kapalıdır** (pencereden uyarıyla açılır). Hepsi tek tek kapatılabilir.
Dosyalar `~/Kök Bağlan/` altındadır: **Gelen** (telefondan gelenler), **Paylaş** (telefonun indireceği dosyalar). Bilgisayardan göndermek için dosyayı **Paylaş**'a koyun ya da `kok-baglan gonder DOSYA`.

## Güvenlik tasarımı
- Hesap, bulut, telemetri yok. Yalnızca **yerel ağ, USB (loopback) ve Tailscale** adreslerinden bağlantı kabul edilir; internetten gelenler reddedilir.
- Tüm trafik **TLS** ile şifrelenir. Sertifika, bu bilgisayarda üretilen **yerel bir CA** tarafından imzalanır; CA'nın **ad kısıtı** vardır, yani yalnızca `.local`, `localhost` ve özel IP aralıkları için geçerli sertifika verebilir (telefona yüklense bile banka.com gibi bir siteyi taklit edemez). CA özel anahtarı yalnızca `~/.config/kok/baglan/` içinde, 600 izinle durur ve asla sunulmaz.
- Eşleşme kodu 10 dk geçerlidir; **5 yanlış denemede 10 dk kilit**. Cihaz jetonları yalnızca SHA-256 özeti olarak saklanır, cihaz bazında iptal edilebilir; **Acil durum** düğmesi hepsini kaldırır.
- Ekran izlenirken masaüstünde bildirim çıkar. Hızlı düğmeler sabit bir izin listesiyle sınırlıdır (rastgele komut çalıştırılamaz). Dosya adları temizlenir, klasör dışına çıkılamaz.
- Sahte site korumasına karşı WebSocket Origin denetimi ve `SameSite=Strict` çerez kullanılır.

## Telefon mikrofonu ve kamerası (Adım 4)
İkisi de varsayılan **kapalıdır**; Kök Bağlan penceresinden uyarıyla açılır. Telefonda tarayıcı izin sorar (**HTTPS gerekir**, bu yüzden sertifikayı yükleyin).
- **Mikrofon:** telefon sayfasında *Mikrofonu bilgisayara gönder*. Bilgisayarda **Kök-Telefon-Mikrofonu** adlı sanal mikrofon oluşur (PipeWire/Pulse); Zoom, Discord, OBS gibi uygulamalarda mikrofon olarak seçin. Aynı anda tek telefon kullanabilir. Hizmet kapanınca sanal aygıt kaldırılır.
- **Kamera:** telefon sayfasında *Kamerayı gönder* (ön/arka). Bilgisayarda **Kök Bağlan › Telefon kamerası** (ya da `kok-baglan kamera`) görüntüyü pencerede açar; pencerede OBS/VLC için akış adresi (10 dk geçerli jeton) de vardır. Gerçek webcam gibi görünmesi için `v4l2loopback` çekirdek modülü gerekir; 1.0'da yoktur (raporda *UYARI* olarak görünür).
- Mikrofon/kamera açıkken bilgisayarda bildirim çıkar; telefon sayfayı kapatınca ikisi de kendiliğinden durur.

## İkinci masaüstü (Adım 5)
Varsayılan **kapalıdır**. Telefon sayfasında **2. Ekran** sekmesi: boyutu seçip *Başlat*; bilgisayarda ayrı bir sanal ekran (Xvfb) açılır. Terminal, Dosyalar, Tarayıcı, Metin, Hesap uygulamalarını telefondan başlatır, dokunarak kullanırsınız; klavye için yazı kutusu ve Enter/Tab/Esc düğmeleri vardır.
- **Bu, ana masaüstünün uzantısı değildir.** Üzerinde çalışan uygulamalar ayrı bir ekrandadır; pencereleri ana ekrandan sürükleyemezsiniz. (Test sırasında görüldü: GPU sürücüsü sanal çıkış sunmayan X11'de, `xrandr` ile eklenen sahte monitör bölgesine imleç giremiyor; bu yüzden gerçek genişletme 1.0'da yoktur. Dosya paylaşımı için Dosya/Bırak sekmelerini kullanın.)
- Sanal ekran yetkilendirme dosyasıyla (`xauth`, 600 izin) korunur; yalnızca izin listesindeki uygulamalar başlatılabilir; bir anda tek telefon kullanır.
- Telefon sayfayı kapatınca, modül kapatılınca ya da hizmet çökünce sanal ekran kendiliğinden temizlenir.
- Hata günlüğü her adım için ayrı da tutulur: `~/.local/state/kok/baglan-adim-1.log … baglan-adim-6.log`; `kok-baglan hatalar [N]` adım adım gruplar.

## Bilgisayardan bilgisayara fare/klavye geçişi (Adım 6)
İki (ya da daha fazla) Kök OS bilgisayarını tek fare ve klavyeyle kullanın: fare ekran kenarından diğer bilgisayara geçer, klavye ve pano da onunla gider. Varsayılan **kapalıdır**; yalnızca X11 (Xorg) oturumunda çalışır.
1. **İki bilgisayarda da** Kök Bağlan'ı açın. **Yöneteceğiniz (karşıdaki)** bilgisayarda *Uzaktan kumanda*'yı açın.
2. **Fare/klavye olan** bilgisayarda: Kök Bağlan › *Bilgisayar geçişi*'ni açın, sonra *Bilgisayar ekle…* ile karşının adresini (IP ya da `kok-XXXX.local`) ve penceresindeki 6 haneli kodu girin, karşının hangi yönde durduğunu seçin.
3. **Parmak izini karşılaştırın:** iki pencerede *CA parmak izi* aynı olmalı. Farklıysa eşleşmeyin (ağda araya biri girmiş olabilir). Komut satırı: `kok-baglan esle ADRES KOD --kenar sag`.
4. Fareyi seçtiğiniz ekran kenarına götürüp ≈ 0,15 sn bekleyin: fare karşıya geçer, bildirim çıkar. Geri dönmek için fareyi karşıda giriş kenarından dışarı (ilk girdiğiniz yöne ters) çıkarın.
- **Acil dönüş: Ctrl+Alt+Esc** (ya da `kok-baglan geri`). Bağlantı koparsa, karşıda Uzaktan kumanda kapatılırsa ya da eşleşme silinirse fare kendiliğinden geri gelir. Basılı tuşlar karşıda bırakılır.
- Düğme basılıyken (sürükleme) kenara gelmek geçişi tetiklemez; kenara kısa değmek de tetiklemez.
- Pano geçişte iki yönde eşitlenir (metin). Karşıya yalnızca eşleşmiş ve parmak izi doğrulanmış bilgisayarlar bağlanır; karşıdaki, eşleşmeyi istediği an *Eşleşmiş cihazlar*'dan kaldırabilir.
- Klavye düzeni: tuşlar sembol adıyla gönderilir; iki bilgisayarda da aynı düzen (örn. Türkçe Q) kullanın. Fare/klavye yalnızca bu bilgisayardan karşıya gider, karşının girdisi buraya gelmez.
- Ağdaki bilgisayarları aramak için `kok-baglan bul` (mDNS; her ağda çalışmayabilir, IP adresiyle de eşleşebilirsiniz).

## Hata olursa: otomatik rapor (Adım 1, 2, 3, 4, 5, 6)
Kök Bağlan çalışırken her hata **hangi adıma ve modüle ait olduğuyla** kaydedilir (`~/.local/state/kok/baglan-hatalar.jsonl`):
- **Adım 1** temel (eşleşme, pano, dosya, bildirim, kumanda, ekran, USB) • **Adım 2** güven ve resim panosu (CA, sertifika) • **Adım 3** ses, uygulama kabuğu (PWA), rapor • **Adım 4** telefon mikrofonu ve kamerası • **Adım 5** ikinci masaüstü • **Adım 6** bilgisayardan bilgisayara fare/klavye geçişi.
- Ciddi bir hata olursa masaüstünde bildirim çıkar (aynı modül için 10 dakikada bir).
- Hizmet çökerse **kendiliğinden yeniden başlar** (en çok 6 kez) ve çökme kaydedilir.
- **Rapor almak:** Kök Bağlan penceresinde *Hata raporu oluştur*, ya da `kok-baglan rapor`. Dosya `~/Kök Bağlan/Raporlar/` altına yazılır; Adım 1, 2, 3, 4, 5 ve 6 ayrı bölümlerdir, her satırda **öneri** vardır.
- `kok-baglan test` kendi kendine sınama yapar. **Kök Sağlık** ve **Kök Hata Raporu** da artık "KÖK BAĞLAN – Adım 1/2/3/4/5/6" bölümünü içerir.
- Rapora eşleşme kodu, jeton, pano içeriği, dosya adı ya da mesaj girmez.

## Bilinen sınırlar (1.0)
- **Xorg (X11) oturumu** hedeflenir (Kök OS XFCE/X11). Wayland'da uzaktan kumanda ve ekran paylaşımı çalışmaz.
- Telefonda **uygulama yok**, tarayıcı (PWA) var; CA yüklenirse "ana ekrana ekle" ile uygulama gibi açılır. Bilgisayar bildirimleri telefona yalnızca sayfa/uygulama açıkken ulaşır: gerçek Web Push, Google/Apple sunucularından geçer ve "bulutsuz" ilkesine aykırıdır, bu yüzden eklenmedi.
- **Ses** bilgisayar → telefon yönündedir (32 kHz stereo, gecikme ≈ 0,2 sn). Mikrofon 16 kHz mono; kamera ≈ 10 kare/sn JPEG. iPhone'da Safari arka planda mikrofon/kamerayı keser (sayfa açık kalmalı).
- CA yüklenmezse tarayıcı ilk seferde uyarı verir ve "ana ekrana ekle" tam uygulama gibi çalışmayabilir.
- Ekran paylaşımı JPEG akışıdır (≈ 8-15 kare/sn); ikinci ekran (genişletilmiş masaüstü), ses, kamera, arama/SMS ve bilgisayardan bilgisayara fare geçişi **sonraki sürümlerdedir**.
- Pano: metin ve resim (PNG, en çok 10 MB). Dosya kopyalama (dosya yöneticisinden) panoya dahil değil; Dosya sekmesini kullanın.

## Yol haritası
Adım 7: saha testi ve kararlılık (sürüm adı hep 1.0). Daha sonra isteğe bağlı: gerçek ekran genişletme (GPU'ya özel sanal çıkış), sanal webcam, Waydroid köprüsü, Android/iOS yerel uygulamaları, Bluetooth.

## Komutlar
`kok-baglan ac | kapat | durum | kod | modul AD ac|kapat | cihazlar | unut ID|hepsi | gonder DOSYA | birak "metin" | usb | kamera | test [--adim N] | rapor | hatalar [N]`
Günlük: `~/.local/state/kok/kok-baglan.log` • Ayar: `~/.config/kok/baglan.json`
