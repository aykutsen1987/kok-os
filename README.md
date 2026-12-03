# Kök OS 1.0

Eski ve yeni bilgisayarlar için hafif, şık ve Türkçe bir Linux (Debian 13 tabanlı).
Windows programları (Wine), Android uygulamaları (Waydroid) ve Linux uygulamaları (Flatpak) tek sistemde.
**Yeni (1.0): Kök Bağlan** ile telefonunuz ve bilgisayarlarınız tek masa gibi çalışır.

## İndirme ve kurulum
1. Sağdaki **Releases** bölümünden en son sürümü açın.
2. ISO'yu (ya da `.001`, `.002` parçalarını), `SHA256SUMS.txt` ve **Kok-OS-Kurulum-Rehberi.pdf** dosyalarını indirin.
3. Rehberdeki adımları izleyin: USB'ye yazın (Rufus, DD modu), bilgisayarı USB'den başlatın, **Kök OS'u Kur**'a tıklayın.

**Gereksinim:** 64-bit işlemci, en az 2 GB RAM (4 GB önerilir), 25 GB disk. Kurulumda internet gerekmez.
Windows'un yanına kurulumda diğer sistemler korunur; "Diski sil" seçeneği ise kırmızı uyarıyla çift onay ister.

## Kök Bağlan (yeni, 1.0)
Telefon/tablet ve Kök OS bilgisayarı arasında hesapsız, bulutsuz, yerel ağda çalışan köprü. Telefonda uygulama gerekmez; tarayıcı yeter.

| Özellik | Durum |
|---|---|
| Ortak pano (metin ve resim, iki yönlü) | ✔ |
| Dosya gönderme/alma (sürükle-bırak, ilerleme çubuğu) | ✔ |
| Bilgisayar bildirimleri telefonda, telefondan bildirim gönderme | ✔ |
| Bırak (not/bağlantı taşıma) | ✔ |
| Hızlı düğmeler: ses, parlaklık, medya, kilitle, uyut | ✔ |
| Uzaktan kumanda: dokunmatik yüzey, klavye, kısayollar | ✔ (varsayılan kapalı) |
| Ekran paylaşımı + dokunarak tıklama | ✔ (varsayılan kapalı) |
| USB (Android): kablo takılınca otomatik bağlanır | ✔ |
| Ses aktarımı (bilgisayar → telefon) | ✔ (varsayılan kapalı) |
| Telefon mikrofonu → bilgisayar (sanal mikrofon) | ✔ (varsayılan kapalı) |
| Telefon kamerası → bilgisayar (pencere / OBS) | ✔ (varsayılan kapalı) |
| İkinci masaüstü: telefonda ayrı sanal ekran, uygulama başlatma, dokunma | ✔ (varsayılan kapalı) |
| Bilgisayardan bilgisayara fare/klavye/pano geçişi (ekran kenarı, Ctrl+Alt+Esc ile acil dönüş) | ✔ (varsayılan kapalı, X11) |
| Hata raporu: Adım 1-2-3-4-5-6 tek raporda (grup grup), çökünce otomatik yeniden başlama | ✔ |
| Eşleşme: kod + QR, deneme kilidi, cihaz başına iptal | ✔ |
| Yerel CA (uyarısız HTTPS, yalnızca yerel adreslere kısıtlı) | ✔ |

Kullanım: **Uygulamalar › Kök Bağlan** → anahtarı açın → telefonda QR kodu okutun → kodu girin.
Ayrıntılar ve güvenlik notları: [`docs/KOK-BAGLAN.md`](docs/KOK-BAGLAN.md). Kök OS dışındaki Debian/Ubuntu için: `sudo sh baglan/kur.sh`.

> v0.9 ayrı bir sürüm olarak kalır; v1.0 yeni ISO olarak yayınlanır.

## ISO'yu kendiniz derleme
GitHub Actions ile otomatik derlenir: **Actions → Kök OS ISO derle → Run workflow**.
Derleme sonunda ISO, **Artifacts** bölümünde çıkar. Yayınlamak için `yayinla` seçeneğini `true` yapın
ya da `v1.0` gibi bir etiket (tag) gönderin; ISO, GitHub'ın 2 GB dosya sınırı nedeniyle parçalara bölünerek **Releases**'e eklenir.

## Depo yapısı
- `auto/`, `config/` : live-build ayarları, paket listeleri, kancalar ve sisteme giren dosyalar
- `.github/workflows/build-iso.yml` : otomatik derleme ve yayınlama
- `kok-build-rapor.sh` : derleme raporu (hata ayıklama için)
- `config/includes.chroot/usr/local/lib/kok/kok_baglan/` : Kök Bağlan çekirdeği (Python) ve web arayüzü
- `baglan/kur.sh` : Kök Bağlan'ı başka Debian/Ubuntu sistemlerine kurar
- `docs/` : kurulum rehberi (PDF) ve Kök Bağlan kılavuzu
  
## 👤 Geliştirici

**@aykutsen1987**
[YouTube](https://www.youtube.com/@aykutsen1987) · [Play Store uygulamaları](https://play.google.com/store/search?q=pub%3A%20%40aykutsen1987&c=apps)
