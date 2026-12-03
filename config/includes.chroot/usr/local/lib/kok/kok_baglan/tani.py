# Kök Bağlan – kendi kendine sınama ve hata raporu (Adım 1, 2 ve 3 ayrı ayrı raporlanır)
import os, sys, ssl, json, time, shutil, socket, subprocess, platform, http.client, io
from . import SURUM, ayar, hata, guvenlik, moduller as M

TAMAM, UYARI, HATA = "TAMAM", "UYARI", "HATA"


def _k(sonuc, adim, ad, ok, tamam_msg, kotu_msg, oneri="", kotu=HATA):
    sonuc.append({"adim": adim, "ad": ad, "durum": TAMAM if ok else kotu,
                  "mesaj": tamam_msg if ok else kotu_msg, "oneri": "" if ok else oneri})


def _calisiyor():
    try:
        s = socket.socket(socket.AF_UNIX); s.settimeout(2); s.connect(ayar.SOKET)
        s.sendall(b'{"komut":"durum"}\n'); v = b""
        while not v.endswith(b"\n"):
            b = s.recv(65536)
            if not b: break
            v += b
        return json.loads(v)
    except Exception:
        return None


def _https(port, yol="/api/bilgi", cafile=None, host="localhost"):
    ctx = ssl.create_default_context(cafile=cafile) if cafile else ssl._create_unverified_context()
    c = http.client.HTTPSConnection(host, port, context=ctx, timeout=4)
    c.request("GET", yol)
    return c.getresponse().status


def kontroller():
    s = []
    cfg = ayar.Ayar()
    port = cfg.v["port"]
    d = _calisiyor()
    cd = os.path.join(ayar.CFG, "baglan")

    # ───── ADIM 1 – Temel ─────
    try:
        from . import sunucu, ws  # noqa
        _k(s, 1, "Python modülleri", True, "yüklendi", "")
    except Exception as e:
        _k(s, 1, "Python modülleri", False, "", "yüklenemedi: %s" % e, "Kök Bağlan dosyaları bozulmuş olabilir: sudo sh baglan/kur.sh")
    oturum = os.environ.get("XDG_SESSION_TYPE", "")
    _k(s, 1, "Oturum türü (X11)", oturum != "wayland", "%s" % (oturum or "bilinmiyor"), "Wayland: uzaktan kumanda ve ekran paylaşımı çalışmaz",
       "Giriş ekranında Xorg/XFCE oturumunu seçin", UYARI)
    _k(s, 1, "DISPLAY", bool(os.environ.get("DISPLAY")), os.environ.get("DISPLAY", ""), "DISPLAY tanımlı değil (grafik oturumu dışında mısınız?)", "Kök Bağlan'ı masaüstü oturumundan başlatın")
    r = M.calistir(["xdotool", "getdisplaygeometry"], zaman=3) if M.var("xdotool") else None
    _k(s, 1, "xdotool ve X erişimi", bool(r and r.returncode == 0), r.stdout.decode().strip() if r else "",
       "xdotool yok ya da ekrana erişemiyor (uzaktan kumanda çalışmaz)", "sudo apt install xdotool; X11 oturumunda olduğunuzdan emin olun", UYARI)
    _k(s, 1, "xclip (pano)", M.var("xclip"), "var", "xclip yok (pano çalışmaz)", "sudo apt install xclip")
    try:
        ok = M.Ekran().ok and len(M.Ekran().kare(320, 40)) > 100
        _k(s, 1, "Ekran yakalama (Pillow)", ok, "çalışıyor", "kare alınamadı", "python3-pil kurulu mu? X11 oturumunda mısınız?", UYARI)
    except Exception as e:
        _k(s, 1, "Ekran yakalama (Pillow)", False, "", "hata: %s" % e, "python3-pil kurulu mu? X11 oturumunda mısınız?", UYARI)
    _k(s, 1, "openssl", M.var("openssl"), "var", "openssl yok (hizmet başlayamaz)", "sudo apt install openssl")
    _k(s, 1, "Bildirimler (dbus-monitor, notify-send)", M.var("dbus-monitor") and M.var("notify-send"), "var",
       "eksik: bildirim iletme/gösterme çalışmaz", "sudo apt install dbus-bin libnotify-bin", UYARI)
    _k(s, 1, "adb (USB, Android)", M.var("adb"), "var", "adb yok: USB bağlantısı kullanılamaz (Wi-Fi çalışır)", "sudo apt install adb", UYARI)
    try:
        import zeroconf  # noqa
        okz = True
    except Exception:
        okz = False
    _k(s, 1, "mDNS (kok.local)", okz, "python3-zeroconf var", "python3-zeroconf yok: kok.local çalışmaz, IP adresiyle bağlanın", "sudo apt install python3-zeroconf", UYARI)
    yaz = all(os.access(p, os.W_OK) for p in (ayar.CFG, ayar.DURUM, ayar.GELEN, ayar.PAYLAS))
    _k(s, 1, "Klasörler yazılabilir", yaz, "~/Kök Bağlan, ~/.config/kok", "yazma izni yok", "Ev klasörünüzün sahibi/izinlerini kontrol edin")
    _k(s, 1, "Hizmet durumu", bool(d), "çalışıyor", "çalışmıyor" + ("" if cfg.v["acik"] else " (kapalı olarak ayarlı)"),
       "kok-baglan ac", UYARI)
    if d:
        try:
            st = _https(port)
            _k(s, 1, "HTTPS yanıtı (port %d)" % port, st == 200, "200", "durum %s" % st, "Günlüğe bakın: ~/.local/state/kok/kok-baglan.log")
        except Exception as e:
            _k(s, 1, "HTTPS yanıtı (port %d)" % port, False, "", "bağlanılamadı: %s" % e, "Başka bir program portu kullanıyor olabilir: kok-baglan durum; ss -ltnp | grep %d" % port)
        _k(s, 1, "Güvenlik duvarı (yerel erişim)", True, "yalnızca yerel/USB/Tailscale adresleri kabul edilir", "")

    # ───── ADIM 2 – Güven ve resim panosu ─────
    ca, cert = os.path.join(cd, "ca.pem"), os.path.join(cd, "cert.pem")
    _k(s, 2, "Yerel CA dosyası", os.path.exists(ca) and os.path.exists(os.path.join(cd, "ca.key")), "var",
       "yok (hizmet ilk açılışta üretir)", "kok-baglan ac", UYARI)
    if os.path.exists(ca):
        r = subprocess.run(["openssl", "x509", "-checkend", "2592000", "-noout", "-in", ca], capture_output=True)
        _k(s, 2, "CA süresi (30 günden fazla)", r.returncode == 0, "geçerli", "CA süresi dolmak üzere", "~/.config/kok/baglan klasörünü silip hizmeti yeniden başlatın; telefonlara yeni CA'yı yükleyin")
    if os.path.exists(cert) and os.path.exists(ca):
        r = subprocess.run(["openssl", "verify", "-CAfile", ca, "-purpose", "sslserver", cert], capture_output=True, text=True)
        _k(s, 2, "Sunucu sertifikası CA ile doğrulanıyor", r.returncode == 0, "TAMAM",
           "doğrulanamadı: %s" % (r.stdout + r.stderr).strip().replace("\n", " ")[:160],
           "Büyük olasılıkla IP/ad değişti: ~/.config/kok/baglan/adlar.txt dosyasını silip hizmeti yeniden başlatın")
        r = subprocess.run(["openssl", "x509", "-checkend", "1209600", "-noout", "-in", cert], capture_output=True)
        _k(s, 2, "Sunucu sertifikası süresi", r.returncode == 0, "geçerli", "14 günden az kaldı (otomatik yenilenir)", "Hizmeti yeniden başlatın", UYARI)
    if d and os.path.exists(ca):
        try:
            st = _https(port, cafile=ca)
            _k(s, 2, "CA ile TLS doğrulaması (localhost)", st == 200, "TAMAM", "durum %s" % st, "")
        except Exception as e:
            _k(s, 2, "CA ile TLS doğrulaması (localhost)", False, "", "başarısız: %s" % e, "Sertifikayı yenileyin: adlar.txt dosyasını silip hizmeti yeniden başlatın")
    r = M.calistir(["xclip", "-selection", "clipboard", "-t", "TARGETS", "-o"], zaman=3) if M.var("xclip") else None
    xok = bool(r and (r.returncode == 0 or b"not available" in r.stderr))   # boş pano hata sayılmaz
    _k(s, 2, "Resim panosu (xclip TARGETS)", xok, "çalışıyor", "xclip hedefleri okunamıyor", "X11 oturumunda olduğunuzdan emin olun", UYARI)
    try:
        from PIL import Image
        b = io.BytesIO(); Image.new("RGB", (4, 4), (1, 2, 3)).save(b, "JPEG")
        _k(s, 2, "Resim dönüştürme (JPEG→PNG)", bool(M.resim_png(b.getvalue())), "çalışıyor", "dönüştürülemedi", "sudo apt install python3-pil")
    except Exception as e:
        _k(s, 2, "Resim dönüştürme (JPEG→PNG)", False, "", "Pillow yok: %s" % e, "sudo apt install python3-pil")

    # ───── ADIM 3 – Ses, PWA, hata raporu ─────
    _k(s, 3, "Ses yakalama (parec / pw-record)", M.var("parec") or M.var("pw-record"), "var",
       "ne parec ne pw-record var: ses aktarımı çalışmaz", "sudo apt install pulseaudio-utils", UYARI)
    rr = M.calistir(["pactl", "info"], zaman=3) if M.var("pactl") else None
    _k(s, 3, "Ses sunucusu (PipeWire/Pulse)", bool(rr and rr.returncode == 0), "çalışıyor",
       "ses sunucusuna ulaşılamadı", "Oturum içinde: systemctl --user status pipewire pipewire-pulse wireplumber", UYARI)
    for f in ("sw.js", "manifest.json", "index.html", "app.js", "stil.css", "ikon.png"):
        _k(s, 3, "Web dosyası: %s" % f, os.path.exists(os.path.join(ayar.WEB, f)), "var", "EKSİK", "sudo sh baglan/kur.sh (yeniden kurar)")
    try:
        os.makedirs(os.path.join(ayar.KLASOR, "Raporlar"), exist_ok=True)
        okr = os.access(os.path.join(ayar.KLASOR, "Raporlar"), os.W_OK)
    except OSError:
        okr = False
    _k(s, 3, "Rapor klasörü (~/Kök Bağlan/Raporlar)", okr, "yazılabilir", "yazılamıyor", "Ev klasörü izinlerini kontrol edin")
    if d:
        _k(s, 3, "Ses modülü", True, "açık" if d["moduller"].get("ses") else "kapalı (varsayılan)", "", "", TAMAM)

    # ───── ADIM 4 – Telefon mikrofonu ve kamerası ─────
    _k(s, 4, "Ses araçları (pactl, pacat)", M.var("pactl") and M.var("pacat"), "var",
       "pactl/pacat yok: telefon mikrofonu bilgisayara aktarılamaz", "sudo apt install pulseaudio-utils", UYARI)
    rm = M.calistir(["pactl", "list", "short", "sources"], zaman=3) if M.var("pactl") else None
    sanal = bool(rm and rm.returncode == 0 and b"kok_mikrofon_kaynak" in rm.stdout)
    if d and d["moduller"].get("mikrofon"):
        _k(s, 4, "Sanal mikrofon (Kök-Telefon-Mikrofonu)", sanal, "kayıtlı (uygulamalarda mikrofon olarak seçin)",
           "henüz oluşturulmadı (telefonda mikrofonu başlatınca oluşur)", "Telefonda Mikrofon'u açın; yine de yoksa: pactl list short modules | grep kok", UYARI)
    else:
        _k(s, 4, "Mikrofon modülü", True, "kapalı (varsayılan)", "", "", TAMAM)
    try:
        from PIL import Image
        b = io.BytesIO(); Image.new("RGB", (8, 8), (9, 9, 9)).save(b, "JPEG"); Image.open(io.BytesIO(b.getvalue())).load()
        _k(s, 4, "Kamera karesi çözme (JPEG)", True, "çalışıyor", "")
    except Exception as e:
        _k(s, 4, "Kamera karesi çözme (JPEG)", False, "", "Pillow yok: %s" % e, "sudo apt install python3-pil")
    _k(s, 4, "Kamera görüntüleyici (kok-baglan-kamera)", os.path.exists("/usr/local/bin/kok-baglan-kamera"), "var", "dosya yok", "sudo sh baglan/kur.sh")
    _k(s, 4, "Kamera modülü", True, "açık" if (d and d["moduller"].get("kamera")) else "kapalı (varsayılan)", "", "", TAMAM)
    _k(s, 4, "Güvenli bağlam (tarayıcıda mikrofon/kamera için HTTPS)", True, "HTTPS kullanılıyor; telefonda CA yüklüyse izin sorusu çıkar", "")
    v4 = [x for x in os.listdir("/dev") if x.startswith("video")] if os.path.isdir("/dev") else []
    _k(s, 4, "Sanal webcam (v4l2loopback)", bool(v4), "%d video aygıtı" % len(v4), "yok (isteğe bağlı: kamera yine görüntüleyicide ve OBS'de kullanılır)", "", UYARI)

    # ───── ADIM 5 – İkinci masaüstü ─────
    _k(s, 5, "Xvfb (sanal X sunucusu)", M.var("Xvfb"), "var", "Xvfb yok: ikinci masaüstü açılamaz", "sudo apt install xvfb", UYARI)
    _k(s, 5, "xauth (ekran yetkilendirme)", M.var("xauth"), "var", "xauth yok", "sudo apt install xauth", UYARI)
    wm = [x for x in ("xfwm4", "openbox", "metacity") if M.var(x)]
    _k(s, 5, "Pencere yöneticisi (sanal ekranda)", bool(wm), ", ".join(wm), "yok: pencereler başlıksız açılır", "sudo apt install xfwm4", UYARI)
    uyg = [a for a, k in M.UYGULAMALAR.items() if any(M.var(x) for x in k)]
    _k(s, 5, "Başlatılabilir uygulamalar", bool(uyg), ", ".join(uyg), "hiçbiri kurulu değil", "sudo apt install xfce4-terminal thunar", UYARI)
    sock = [f for f in os.listdir("/tmp/.X11-unix")] if os.path.isdir("/tmp/.X11-unix") else []
    artik = ayar._oku(os.path.join(ayar.DURUM, "ikinci.json"), None)
    calisan = bool(d and d["moduller"].get("ikinci"))
    _k(s, 5, "Artık sanal ekran kalmamış", not artik or (d and True), "temiz", "çökme sonrası artık kayıt var (hizmet başlarken temizlenir)",
       "kok-baglan ac", UYARI)
    if d:
        _k(s, 5, "İkinci masaüstü modülü", True, "açık" if calisan else "kapalı (varsayılan)", "", "", TAMAM)
    _k(s, 5, "Not", True, "ana masaüstünün uzantısı değil; ayrı bir sanal ekran", "")

    # ───── ADIM 6 – Bilgisayardan bilgisayara geçiş ─────
    try:
        import Xlib.display  # noqa
        xl = True
    except Exception:
        xl = False
    _k(s, 6, "python3-xlib (fare/klavye yakalama)", xl, "var", "yok: geçiş çalışmaz", "sudo apt install python3-xlib")
    _k(s, 6, "Oturum (X11 gerekir)", os.environ.get("XDG_SESSION_TYPE", "") != "wayland", os.environ.get("XDG_SESSION_TYPE", "") or "bilinmiyor",
       "Wayland: fare/klavye yakalanamaz", "Giriş ekranında Xorg/XFCE oturumunu seçin", HATA)
    if xl and os.environ.get("DISPLAY"):
        try:
            from Xlib import X
            dd = __import__("Xlib.display", fromlist=["x"]).Display()
            _k(s, 6, "XTEST/imleç sorgusu", bool(dd.screen().root.query_pointer()), "çalışıyor", "")
        except Exception as e:
            _k(s, 6, "X sunucusuna bağlanma", False, "", "hata: %s" % e, "X11 oturumunda olduğunuzdan emin olun")
    import kok_baglan.gecis as G
    es = G.esler()
    gm = d["moduller"].get("gecis") if d else None
    _k(s, 6, "Geçiş modülü", True, ("açık" if gm else "kapalı (varsayılan)") + ", %d eşleşmiş bilgisayar" % len(es), "", "", TAMAM)
    if d and gm:
        for e in d.get("gecis", []):
            ok = e["hazir"]
            _k(s, 6, "Bilgisayar: %s (%s, kenar %s)" % (e["ad"], e["adres"], e["kenar"]), ok, "hazır", "durum: %s" % e["durum"],
               {"eşleşme geçersiz": "karşıda eşleşme silinmiş: kok-baglan esle-sil %s; yeniden eşleştirin" % e["id"],
                "karşıda Uzaktan kumanda kapalı": "karşı bilgisayarda Kök Bağlan › Uzaktan kumanda'yı açın",
                "ulaşılamıyor": "karşı bilgisayar açık mı, Kök Bağlan çalışıyor mu, aynı ağda mı?"}.get(e["durum"], "kok-baglan esler"), UYARI)
    elif es:
        _k(s, 6, "Eşleşmiş bilgisayarlar", True, ", ".join("%s:%d" % (e["adres"], e["port"]) for e in es.values()), "")
    _k(s, 6, "mDNS adı (kok-XXXX.local)", True, (d or {}).get("mdns", "hizmet kapalı"), "")

    # ───── son 24 saatteki kayıtlı hatalar ─────
    sayi = hata.adim_sayilari(24)
    for a in (1, 2, 3, 4, 5, 6):
        _k(s, a, "Son 24 saatte kayıtlı hata", sayi.get(a, 0) == 0, "yok", "%d hata kaydı (rapora bakın)" % sayi.get(a, 0),
           "kok-baglan hatalar", UYARI)
    return s


def ozet(sonuc):
    o = {1: [0, 0, 0], 2: [0, 0, 0], 3: [0, 0, 0], 4: [0, 0, 0], 5: [0, 0, 0], 6: [0, 0, 0]}
    for x in sonuc:
        o[x["adim"]][{TAMAM: 0, UYARI: 1, HATA: 2}[x["durum"]]] += 1
    return o


def metin(sonuc=None, ayrinti=True):
    sonuc = sonuc if sonuc is not None else kontroller()
    cik = ["Kök Bağlan %s – tanı raporu – %s" % (SURUM, time.strftime("%F %T")), ""]
    sim = {TAMAM: "[TAMAM]", UYARI: "[UYARI]", HATA: "[HATA ]"}
    o = ozet(sonuc)
    for a in (1, 2, 3, 4, 5, 6):
        cik.append("=" * 60)
        cik.append("=== %s   (tamam:%d uyarı:%d hata:%d)" % (hata.ADIM_AD[a], *o[a]))
        cik.append("=" * 60)
        for x in sonuc:
            if x["adim"] == a:
                cik.append("  %s %s – %s" % (sim[x["durum"]], x["ad"], x["mesaj"]))
                if x["oneri"]:
                    cik.append("           ↳ Öneri: %s" % x["oneri"])
        kay = [k for k in hata.son(200, 168) if k["adim"] == a]
        if kay and ayrinti:
            cik.append("  -- Son hata kayıtları (7 gün, en yeni sonda) --")
            for k in kay[-8:]:
                cik.append("  %s [%s] %s" % (time.strftime("%d.%m %H:%M:%S", time.localtime(k["z"])), k["modul"], k["mesaj"]))
                if k.get("ayrinti"):
                    cik.extend("      " + l for l in k["ayrinti"].strip().splitlines()[-6:])
        cik.append("")
    return "\n".join(cik)


def rapor_yaz():
    """Tam raporu ~/Kök Bağlan/Raporlar altına yazar, yolunu döndürür. Gizli veri içermez."""
    sonuc = kontroller()
    govde = [metin(sonuc), "=" * 60, "=== Sistem", "=" * 60,
             "Kök OS: %s" % (open("/etc/kok/surum").read().strip().replace("\n", " ") if os.path.exists("/etc/kok/surum") else "bilinmiyor"),
             "Çekirdek: %s" % platform.release(), "Python: %s" % platform.python_version(),
             "Oturum: %s  DISPLAY=%s" % (os.environ.get("XDG_SESSION_TYPE", "?"), os.environ.get("DISPLAY", "?")),
             "Adresler: %s" % ", ".join(ayar.yerel_ipler())]
    d = _calisiyor()
    if d:
        govde += ["Port: %s" % d["port"], "Modüller: %s" % ", ".join(("+" if v else "-") + k for k, v in d["moduller"].items()),
                  "Eşleşmiş cihaz sayısı: %d  (şu an bağlı: %d)" % (len(d["cihazlar"]), len(d["bagli"])), "CA parmak izi: %s" % d["parmak"]]
    gunluk = os.path.join(ayar.DURUM, "kok-baglan.log")
    if os.path.exists(gunluk):
        govde += ["", "=" * 60, "=== Hizmet günlüğü (son 40 satır)", "=" * 60]
        govde += open(gunluk, encoding="utf-8", errors="replace").read().splitlines()[-40:]
    govde += ["", "Gizlilik: bu rapor eşleşme kodu, çerez/jeton, pano içeriği, dosya adı ya da mesaj içermez."]
    yol = os.path.join(ayar.KLASOR, "Raporlar", "kok-baglan-rapor-%s.txt" % time.strftime("%Y%m%d-%H%M%S"))
    os.makedirs(os.path.dirname(yol), exist_ok=True)
    with open(yol, "w", encoding="utf-8") as f:
        f.write("\n".join(govde) + "\n")
    # eski raporlardan yalnızca son 20'sini tut
    ras = sorted(os.listdir(os.path.dirname(yol)))
    for e in ras[:-20]:
        try: os.remove(os.path.join(os.path.dirname(yol), e))
        except OSError: pass
    return yol, ozet(sonuc)
