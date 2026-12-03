# Kök OS 1.0 – Adım Raporu
> Sürüm adı tüm adımlarda **1.0** kalır. Her adım raporu: **Önceki adım → Bu adım → Sonraki adım**.
> Çalışma sırasında oluşan hatalar da aynı adım numaralarıyla (Adım 1/2/3/4/5) tek raporda, adım adım gruplanarak toplanır: `kok-baglan rapor`.

## Adım 1 – Temel
Kök Bağlan çekirdeği: eşleşme (kod/QR/kilit), TLS, metin panosu, dosya aktarımı, bildirimler, Bırak, hızlı düğmeler,
uzaktan kumanda, ekran paylaşımı, USB (adb reverse), masaüstü arayüzü, `kur.sh`, ISO entegrasyonu.

## Önceki adım (Adım 2) – Güven ve pano
| Değişiklik | Sonuç |
|---|---|
| Yerel CA + CA'dan imzalı sunucu sertifikası (825 gün, otomatik yenileme) | Test edildi: CA ile doğrulanan bağlantı çalışıyor, CA'sız reddediliyor |
| CA ad kısıtı (yalnızca .local, localhost, özel IP) | Test edildi: banka.com ve genel IP için sertifika doğrulaması **başarısız** (istenen) |
| `/kok-ca.crt` indirme + eşleşme sayfasında Android/iPhone yükleme adımları | Çalışıyor; özel anahtar sunulmuyor |
| Resim panosu (PC ↔ telefon, JPEG/WebP→PNG çevirme, 10 MB sınır, geçersiz dosya reddi) | Test edildi: iki yönlü, metin panosu bozulmadı |
| Sertifikaya yalnızca CA kapsamındaki IP'ler yazılıyor | Sandbox'ta yakalanan hata düzeltildi |

Test edilemeyenler: telefona CA kurulumu (gerçek cihaz gerekir), ISO derlemesi.

## Önceki adım (Adım 3) – Ses, PWA, hata raporu
| Değişiklik | Sonuç |
|---|---|
| Hata günlüğü: her hata adım + modül etiketiyle, bildirimli | Test edildi (X erişimi koparılınca "Adım 1 · uzaktan" kaydı düştü) |
| Çökme denetçisi (otomatik yeniden başlatma, en çok 6) | Test edildi (SIGKILL sonrası 6 sn içinde yeniden başladı, kayıt düştü) |
| `kok-baglan test` / `rapor` / `hatalar`, GUI "Hata raporu oluştur" | Test edildi: Adım 1/2/3 ayrı bölümler, öneri satırları |
| Kök Sağlık ve Kök Hata Raporu'na "KÖK BAĞLAN – Adım 1/2/3" bölümü | Ayrıştırma test edildi; tam araç ISO'da çalıştırılmalı |
| Ses aktarımı (PC → telefon, 32 kHz stereo, WebAudio) | Sahte ses kaynağıyla test edildi: 440 Hz doğru, gerçek zamanlı; gerçek PipeWire ve telefon test EDİLMEDİ |
| Servis çalışanı (çevrimdışı kabuk, bildirimleri showNotification ile) | Dosyalar sunuluyor; tarayıcıda çalışması CA yüklü gerçek telefonla doğrulanmalı |

Karar: **Web Push eklenmedi** (Google/Apple sunucuları gerekir, "bulutsuz" ilkesine aykırı).

## Önceki adım (Adım 4) – Telefon mikrofonu ve kamerası
| Değişiklik | Sonuç |
|---|---|
| Telefon mikrofonu → bilgisayarda "Kök-Telefon-Mikrofonu" sanal mikrofonu | Sahte pactl/pacat ile test edildi: PCM bayt bayt ulaştı, tek kullanıcı kuralı çalışıyor; **gerçek PipeWire ve uygulamalarda seçim test EDİLMEDİ** |
| Telefon kamerası → bilgisayar (JPEG akışı, `/kamera.jpg`, `/kamera.mjpg`) | Test edildi: yetkisiz 401, sahte jeton 401, çerezli ve loopback-jetonlu erişim 200, bozuk JPEG reddi, kapatınca 404 |
| `kok-baglan kamera` görüntüleyici penceresi (+ OBS/VLC adresi) | Sanal ekranda canlı kareyle denendi ("Canlı") |
| Hata raporuna **Adım 4** bölümü (8 denetim), hata günlüğü, GUI sayaçları, Kök Sağlık/Hata Raporu | `kok-baglan test/rapor` Adım 1-2-3-4'ü tek raporda gösteriyor |
| Adım 1-3 gerileme testleri | Hepsi geçti |

Test edilemeyenler: gerçek telefonda `getUserMedia` (CA kurulu HTTPS gerekir), gerçek webcam taklidi (v4l2loopback), ISO derlemesi.

## Önceki adım (Adım 5) – İkinci masaüstü (sanal ekran) ve 5 adımlı rapor
| Değişiklik | Sonuç |
|---|---|
| Plan değişikliği: "gerçek genişletme" yerine **ayrı sanal masaüstü** | `xrandr --setmonitor` yöntemi denendi: çerçeve tamponu büyüyor, bölge yakalanıyor **ama imleç o bölgeye giremiyor** (Xvnc'de doğrulandı, Xorg'da aynı kısıt var). Bu yüzden Xvfb tabanlı sanal ekran yapıldı |
| Xvfb + xauth korumalı sanal ekran, uygulama izin listesi, dokunma/klavye girdisi | Test edildi: açılış, 800×600 kare akışı, terminal başlatma (kare değişti), imleç yalnızca ikinci ekranda hareket etti, ana ekran etkilenmedi |
| Tek kullanıcı, yetkisiz cihaz girdisi yok sayma, izin dışı uygulama reddi | Test edildi |
| Kapatınca / çökünce sanal ekran ve dosyalar temizleniyor | Test edildi (kill -9 sonrası artık Xvfb kalmadı) |
| Rapor: **Adım 1-2-3-4-5** tek raporda, grup grup; adım başına ayrı günlük (`baglan-adim-N.log`); `kok-baglan hatalar [N]`, `test --adim N` | Test edildi |
| Adım 1-4 gerileme testleri | Hepsi geçti |

Test edilemeyenler: gerçek telefonda dokunma, XFCE penceresi/xfwm4 ile sanal ekranda pencere yönetimi, ISO derlemesi.

## Bu adım (Adım 6) – Bilgisayardan bilgisayara fare/klavye geçişi ve 6 adımlı rapor
| Değişiklik | Sonuç |
|---|---|
| Ekran kenarından diğer Kök OS bilgisayarına geçiş (fare, 3 düğme, tekerlek, klavye, pano) | **İki ayrı sanal ekran + iki hizmetle test edildi:** kenarda 0,15 sn bekleyince geçti, karşı imleç doğru yere indi, +30/+10 hareket karşıda aynen uygulandı, tuşlar (Shift dahil), tıklar ve tekerlek karşıya ulaştı, pano iki yönde eşitlendi |
| Geri dönüş: karşı kenardan çıkış, Ctrl+Alt+Esc, bağlantı kopması, eşleşme silinmesi, karşıda Uzaktan kumanda kapanması | Test edildi; basılı tuşlar karşıda bırakıldı |
| Yanlışlıkla geçişe karşı: düğme basılıyken ve 50 ms'lik değmede geçmiyor | Test edildi |
| Güvenli eşleşme: kod + CA parmak izi doğrulaması, parmak izi eşleşmezse reddediliyor, yanlış kod reddediliyor, jeton 600 izinli dosyada | Test edildi |
| mDNS adı makineye özel (`kok-XXXX.local`): iki Kök OS aynı ağda çakışmasın | Eklendi; çoklu bilgisayarlı gerçek ağda doğrulanmalı |
| Rapor: **Adım 1-2-3-4-5-6** tek raporda grup grup; günlükler `baglan-adim-1…6.log` | Test edildi (Adım 6 hataları doğru gruba düştü) |
| Adım 1-5 gerileme testleri | Hepsi geçti |

Test edilemeyenler: gerçek iki fiziksel bilgisayar ve gerçek klavye (otomatik/tekrarlı tuşlar, AltGr, Türkçe karakterler), farklı çözünürlüklerde geçiş hissi, `kok-baglan bul` (sandbox'ta mDNS yok), ISO derlemesi. **Bilinen sınır:** tek ekranlı X11 hedeflenir (çok monitörde yalnızca tüm çerçevenin kenarı); Wayland desteklenmez.

## Kalan adımlar: 1
| Adım | İçerik |
|---|---|
| **Adım 7** | Saha testi ve kararlılık: ISO derleme, gerçek cihaz/bilgisayar hataları (`kok-baglan rapor` çıktılarıyla), son temizlik. **Sizin denemenize bağlıdır.** |
