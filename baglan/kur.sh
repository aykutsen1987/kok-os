#!/bin/sh
# Kök Bağlan'ı mevcut bir Debian/Ubuntu/Mint bilgisayara kurar (Kök OS'ta zaten kurulu gelir).
# Kullanım:  sudo sh kur.sh        kaldırmak için:  sudo sh kur.sh kaldir
set -e
[ "$(id -u)" = 0 ] || { echo "Lütfen sudo ile çalıştırın: sudo sh $0"; exit 1; }
KAYNAK="$(cd "$(dirname "$0")/.." && pwd)/config/includes.chroot"
[ -d "$KAYNAK/usr/local/lib/kok/kok_baglan" ] || { echo "Kaynak bulunamadı: $KAYNAK"; exit 1; }
if [ "$1" = "kaldir" ]; then
  rm -rf /usr/local/lib/kok/kok_baglan
  rm -f /usr/local/bin/kok-baglan /usr/local/bin/kok-baglan-arayuz /usr/local/bin/kok-baglan-otomatik /usr/local/bin/kok-baglan-kamera \
        /usr/share/applications/kok-baglan.desktop /etc/xdg/autostart/kok-baglan.desktop
  echo "Kök Bağlan kaldırıldı. Kişisel verileriniz (~/.config/kok, ~/Kök Bağlan) silinmedi."; exit 0
fi
echo "[1/3] Gerekli paketler kuruluyor…"
apt-get update -qq
apt-get install -y python3 python3-gi gir1.2-gtk-3.0 python3-pil python3-zeroconf python3-xlib python3-qrcode \
  openssl xdotool xclip x11-xserver-utils playerctl adb libnotify-bin dbus-bin iproute2 pulseaudio-utils xvfb xauth || \
  echo "UYARI: bazı paketler kurulamadı; ilgili özellikler çalışmayabilir."
echo "[2/3] Dosyalar kopyalanıyor…"
mkdir -p /usr/local/lib/kok /usr/local/bin /usr/share/applications /etc/xdg/autostart
cp -r "$KAYNAK/usr/local/lib/kok/kok_baglan" /usr/local/lib/kok/
for f in kok-baglan kok-baglan-arayuz kok-baglan-otomatik kok-baglan-kamera; do
  install -m 755 "$KAYNAK/usr/local/bin/$f" /usr/local/bin/$f
done
install -m 644 "$KAYNAK/usr/share/applications/kok-baglan.desktop" /usr/share/applications/
install -m 644 "$KAYNAK/etc/xdg/autostart/kok-baglan.desktop" /etc/xdg/autostart/
mkdir -p /usr/local/lib/kok/kok_baglan/web
echo "[3/3] Tamam."
echo "Başlatmak için uygulama menüsünden “Kök Bağlan”ı açın ya da:  kok-baglan ac"
echo "Not: Kök Bağlan X11 (Xorg) oturumunda tam çalışır; Wayland'da uzaktan kumanda ve ekran paylaşımı sınırlıdır."
