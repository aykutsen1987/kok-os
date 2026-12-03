<div align="center">

<img src="docs/img/kok-logo.png" width="96" alt="Kök OS">

# Kök OS

**Eski ve yeni bilgisayarlar için hafif, şık ve Türkçe Linux** · *A light, elegant, Turkish-first Linux for old and new computers*

![Debian 13](https://img.shields.io/badge/Debian-13-A81D33?logo=debian&logoColor=white)
![Wine](https://img.shields.io/badge/Windows-Wine-6e4a7e)
![Waydroid](https://img.shields.io/badge/Android-Waydroid-3DDC84?logo=android&logoColor=white)
![Flatpak](https://img.shields.io/badge/Linux-Flatpak-4A90D9?logo=flatpak&logoColor=white)
![v0.9](https://img.shields.io/badge/v0.9-kararlı%20·%20stable-2ea44f)
![v1.0](https://img.shields.io/badge/v1.0-test%20aşamasında%20·%20in%20testing-f0ad4e)

**Windows programları · Android uygulamaları · Linux uygulamaları — tek sistemde**
**Windows apps · Android apps · Linux apps — in one system**

### 🌐 Dil / Language
**Aşağıdaki başlığa tıklayın · Click a heading below** &nbsp;▼

</div>

---

<details open>
<summary><h2>🇹🇷 Türkçe</h2></summary>

## 📦 Sürümler

| | **v0.9** | **v1.0** |
|---|---|---|
| Durum | ✅ Kararlı, yayınlandı | 🧪 Test aşamasında (saha testi sürüyor) |
| Kök OS (Wine, Waydroid, Flatpak, Türkçe arayüz) | ✔ | ✔ |
| **Kök Bağlan** (telefon ve bilgisayar köprüsü) | ✘ | ✔ **Yeni** |
| Nereden | **Releases › v0.9** (silinmez, olduğu gibi kalır) | `v1.0` dalı / **Releases › v1.0** |

> v0.9 ve v1.0 ayrı sürümlerdir. v0.9'u kullanmaya devam edebilirsiniz; v1.0 yeni bir ISO olarak yayınlanır.

## ✨ Kök OS nedir?

- 🪶 **Hafif:** eski bilgisayarlarda da rahat çalışır (en az 2 GB RAM, 4 GB önerilir).
- 🇹🇷 **Türkçe:** kurulumdan masaüstüne her şey Türkçe.
- 🍷 **Windows programları** (Wine), 🤖 **Android uygulamaları** (Waydroid), 📦 **Linux uygulamaları** (Flatpak) tek sistemde.
- 🛡 **Güvenli kurulum:** Windows'un yanına kurulumda diğer sistemler korunur; "Diski sil" kırmızı uyarıyla çift onay ister. Kurulumda internet gerekmez.

## 🔗 Kök Bağlan (yeni, v1.0)

> Telefonunuz ve bilgisayarlarınız **tek masa gibi** çalışır. **Hesap yok, bulut yok, telemetri yok.** Telefonda uygulama gerekmez, tarayıcı yeter.

<table>
<tr>
<td width="62%" valign="top">

| | Özellik |
|---|---|
| 📋 | **Ortak pano** — metin ve resim, iki yönlü |
| 📁 | **Dosya gönderme/alma** — sürükle-bırak, ilerleme çubuğu |
| 🔔 | **Bildirimler** — bilgisayarınki telefonda, telefondan bilgisayara |
| 📝 | **Bırak** — not ve bağlantıları cihazlar arasında taşı |
| 🎛 | **Hızlı düğmeler** — ses, parlaklık, medya, kilitle, uyut |
| 🖱 | **Uzaktan kumanda** — dokunmatik yüzey, klavye, kısayollar |
| 🖥 | **Ekran paylaşımı** — bilgisayar ekranı telefonda, dokunarak tıkla |
| 🔌 | **USB (Android)** — kablo takılınca otomatik bağlanır |
| 🔊 | **Ses aktarımı** — bilgisayarın sesi telefonda |
| 🎤 | **Telefon mikrofonu** → bilgisayarda sanal mikrofon |
| 📷 | **Telefon kamerası** → bilgisayarda pencere / OBS |
| 🪟 | **İkinci masaüstü** — telefonda ayrı sanal ekran, uygulama başlat |
| 🔀 | **Bilgisayardan bilgisayara geçiş** — fare, klavye ve pano ekran kenarından geçer |
| 🧰 | **Hata raporu** — Adım 1-6 grup grup, çökünce otomatik yeniden başlar |

</td>
<td width="38%" valign="top" align="center">

<img src="docs/img/kok-baglan-pencere.png" width="300" alt="Kök Bağlan penceresi">

<sub>Kök Bağlan penceresi: eşleşme kodu, QR ve özellik anahtarları</sub>

</td>
</tr>
</table>

### 🚀 Nasıl kullanılır?
1. **Uygulamalar › Kök Bağlan**'ı açın ve sağ üstteki anahtarı çalıştırın.
2. Telefonla penceredeki **QR kodu** okutun (aynı Wi-Fi, USB ya da Tailscale).
3. Pencerede görünen **6 haneli kodu** girin. Bir kez eşleşirsiniz.

### 📡 Nasıl bağlanır?
| Yol | Nasıl |
|---|---|
| **Wi-Fi** | Aynı ağda adresi açın |
| **USB (Android)** | USB hata ayıklamayı açıp kabloyu takın |
| **Tailscale** | Farklı ağdan, `100.x.x.x` adresiyle |

### 🔒 Güvenlik
Yalnızca yerel ağ, USB ve Tailscale adreslerinden bağlantı kabul edilir · TLS ile şifreli, yerel CA (yalnızca yerel adreslere kısıtlı) · eşleşme kodu 10 dk geçerli, 5 yanlış denemede 10 dk kilit · cihaz başına iptal ve **acil durum** düğmesi · uzaktan kumanda, ekran, ses, mikrofon, kamera, ikinci masaüstü ve bilgisayar geçişi **varsayılan kapalı**.

### ⚠️ Sınırlar (v1.0)
- Fare/klavye, ekran paylaşımı ve ikinci masaüstü **X11 (Xorg)** oturumunda çalışır; Wayland'da çalışmaz.
- **İkinci masaüstü**, ana masaüstünün uzantısı değil, ayrı bir sanal ekrandır.
- Telefonda uygulama yoktur (tarayıcı/PWA). Sertifika yüklenmezse tarayıcı ilk girişte uyarı verir.
- v1.0 test aşamasındadır: gerçek telefon ve iki fiziksel bilgisayarla saha testi sürüyor. Sorun görürseniz `kok-baglan rapor` dosyasını gönderin.

📖 Ayrıntılı kılavuz: [`docs/KOK-BAGLAN.md`](docs/KOK-BAGLAN.md) · Adım raporu: [`docs/RAPOR.md`](docs/RAPOR.md)

## ⬇️ İndirme ve kurulum
1. Sağdaki **Releases** bölümünden sürümü seçin (kararlı için **v0.9**, yenilikler için **v1.0**).
2. ISO'yu (ya da `.001`, `.002` parçalarını), `SHA256SUMS.txt` ve **Kok-OS-Kurulum-Rehberi.pdf** dosyalarını indirin.
3. USB'ye yazın (Rufus, DD modu) → bilgisayarı USB'den başlatın → **Kök OS'u Kur**'a tıklayın.

**Gereksinim:** 64-bit işlemci, en az 2 GB RAM (4 GB önerilir), 25 GB disk.

Kök OS dışındaki Debian/Ubuntu'ya yalnızca Kök Bağlan'ı kurmak için: `sudo sh baglan/kur.sh`

## 🛠 ISO'yu kendiniz derleme
**Actions › Kök OS ISO derle › Run workflow**. Derleme sonunda ISO **Artifacts** bölümünde çıkar. Yayınlamak için `yayinla` seçeneğini `true` yapın ya da `v1.0` gibi bir etiket (tag) gönderin; ISO, GitHub'ın 2 GB sınırı nedeniyle parçalara bölünerek **Releases**'e eklenir.

> ⚠️ `main`/`master` dalına yapılan her push bir derleme başlatır. v0.9'u korumak için v1.0'ı ayrı bir dalda (`v1.0`) geliştirin.

## 🗂 Depo yapısı
| Yol | Ne |
|---|---|
| `auto/`, `config/` | live-build ayarları, paket listeleri, kancalar, sisteme giren dosyalar |
| `config/includes.chroot/usr/local/lib/kok/kok_baglan/` | Kök Bağlan çekirdeği (Python) ve web arayüzü |
| `baglan/kur.sh` | Kök Bağlan'ı başka Debian/Ubuntu sistemlerine kurar |
| `.github/workflows/build-iso.yml` | otomatik derleme ve yayınlama |
| `kok-build-rapor.sh` | derleme raporu (hata ayıklama) |
| `docs/` | kurulum rehberi (PDF), Kök Bağlan kılavuzu, adım raporu, tanıtım sayfası |

</details>

<details>
<summary><h2>🇬🇧 English</h2></summary>

## 📦 Versions

| | **v0.9** | **v1.0** |
|---|---|---|
| Status | ✅ Stable, released | 🧪 In testing (field testing in progress) |
| Kök OS (Wine, Waydroid, Flatpak, Turkish UI) | ✔ | ✔ |
| **Kök Bağlan** (phone and computer bridge) | ✘ | ✔ **New** |
| Where | **Releases › v0.9** (never removed, stays as is) | `v1.0` branch / **Releases › v1.0** |

> v0.9 and v1.0 are separate releases. You can keep using v0.9; v1.0 ships as a new ISO.

## ✨ What is Kök OS?

- 🪶 **Light:** runs well on old computers too (2 GB RAM minimum, 4 GB recommended).
- 🇹🇷 **Turkish-first:** from the installer to the desktop.
- 🍷 **Windows programs** (Wine), 🤖 **Android apps** (Waydroid) and 📦 **Linux apps** (Flatpak) in one system.
- 🛡 **Safe install:** installing next to Windows keeps your other systems; "Erase disk" asks for a double confirmation with a red warning. No internet needed to install.

## 🔗 Kök Bağlan (new in v1.0)

> Your phone and computers working **like one desk**. **No account, no cloud, no telemetry.** No app on the phone: a browser is enough.

<table>
<tr>
<td width="62%" valign="top">

| | Feature |
|---|---|
| 📋 | **Shared clipboard** — text and pictures, both ways |
| 📁 | **Send/receive files** — drag and drop, progress bar |
| 🔔 | **Notifications** — the computer's on the phone, and back |
| 📝 | **Drop** — carry notes and links between devices |
| 🎛 | **Quick buttons** — sound, brightness, media, lock, sleep |
| 🖱 | **Remote control** — touchpad, keyboard, shortcuts |
| 🖥 | **Screen sharing** — the computer's screen on the phone, tap to click |
| 🔌 | **USB (Android)** — connects automatically when you plug in |
| 🔊 | **Sound** — the computer's sound on the phone |
| 🎤 | **Phone microphone** → a virtual microphone on the computer |
| 📷 | **Phone camera** → a window / OBS on the computer |
| 🪟 | **Second desktop** — a separate virtual screen on the phone, launch apps |
| 🔀 | **Computer to computer** — mouse, keyboard and clipboard cross the screen edge |
| 🧰 | **Error report** — Steps 1-6 grouped, restarts itself after a crash |

</td>
<td width="38%" valign="top" align="center">

<img src="docs/img/kok-baglan-pencere.png" width="300" alt="Kök Bağlan window">

<sub>The Kök Bağlan window: pairing code, QR and feature switches (Turkish UI)</sub>

</td>
</tr>
</table>

### 🚀 How to use
1. Open **Applications › Kök Bağlan** and switch it on (top right).
2. Scan the **QR code** with your phone (same Wi-Fi, USB or Tailscale).
3. Enter the **6-digit code** shown in the window. You pair once.

### 📡 How to connect
| Way | How |
|---|---|
| **Wi-Fi** | Open the address on the same network |
| **USB (Android)** | Turn on USB debugging and plug in the cable |
| **Tailscale** | From another network, with the `100.x.x.x` address |

### 🔒 Security
Only local-network, USB and Tailscale addresses are accepted · encrypted with TLS, with a local CA limited to local addresses · pairing code valid 10 min, 10 min lockout after 5 wrong tries · per-device revoke and an **emergency** button · remote control, screen, sound, microphone, camera, second desktop and computer-to-computer are **off by default**.

### ⚠️ Limits (v1.0)
- Mouse/keyboard, screen sharing and the second desktop need an **X11 (Xorg)** session; they don't work on Wayland.
- The **second desktop** is a separate virtual screen, not an extension of your main desktop.
- There is no phone app (browser/PWA). Without installing the certificate, the browser warns on first visit.
- v1.0 is in testing: field testing with real phones and two physical computers is in progress. If something breaks, send the `kok-baglan rapor` file.

📖 Full guide (Turkish): [`docs/KOK-BAGLAN.md`](docs/KOK-BAGLAN.md) · Step report: [`docs/RAPOR.md`](docs/RAPOR.md)

## ⬇️ Download and install
1. Pick a release under **Releases** (**v0.9** for stable, **v1.0** for the new features).
2. Download the ISO (or the `.001`, `.002` parts), `SHA256SUMS.txt` and **Kok-OS-Kurulum-Rehberi.pdf**.
3. Write it to a USB stick (Rufus, DD mode) → boot from USB → click **Install Kök OS** (**Kök OS'u Kur**).

**Requirements:** 64-bit CPU, 2 GB RAM minimum (4 GB recommended), 25 GB disk.

To install only Kök Bağlan on another Debian/Ubuntu: `sudo sh baglan/kur.sh`

## 🛠 Build the ISO yourself
**Actions › Kök OS ISO derle › Run workflow**. The ISO appears under **Artifacts**. To publish, set `yayinla` to `true` or push a tag such as `v1.0`; because of GitHub's 2 GB file limit the ISO is split into parts and attached to **Releases**.

> ⚠️ Every push to `main`/`master` starts a build. To protect v0.9, develop v1.0 on a separate branch (`v1.0`).

## 🗂 Repository layout
| Path | What |
|---|---|
| `auto/`, `config/` | live-build settings, package lists, hooks, files that go into the system |
| `config/includes.chroot/usr/local/lib/kok/kok_baglan/` | Kök Bağlan core (Python) and web UI |
| `baglan/kur.sh` | installs Kök Bağlan on other Debian/Ubuntu systems |
| `.github/workflows/build-iso.yml` | automatic build and release |
| `kok-build-rapor.sh` | build report (debugging) |
| `docs/` | install guide (PDF), Kök Bağlan guide, step report, landing page |

</details>

---

<div align="center">

## 👤 Geliştirici · Developer

**@aykutsen1987**

[![YouTube](https://img.shields.io/badge/YouTube-@aykutsen1987-FF0000?logo=youtube&logoColor=white)](https://www.youtube.com/@aykutsen1987)
[![Play Store](https://img.shields.io/badge/Play%20Store-Uygulamalar%20·%20Apps-3DDC84?logo=googleplay&logoColor=white)](https://play.google.com/store/search?q=pub%3A%20%40aykutsen1987&c=apps)

</div>
