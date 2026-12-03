# Kök Bağlan – özellik modülleri: pano, girdi (fare/klavye), ekran, deck, bildirim, dosya, USB
import os, re, io, sys, json, time, queue, shutil, struct, threading, subprocess, html, hashlib
from . import ayar, hata

ORTAM = dict(os.environ)
ORTAM.setdefault("DISPLAY", ":0")


def calistir(args, girdi=None, zaman=5, ortam=None):
    try:
        return subprocess.run(args, input=girdi, capture_output=True, timeout=zaman, env=ortam or ORTAM)
    except Exception:
        return None


def var(komut):
    return shutil.which(komut) is not None


def bildir(baslik, metin=""):
    """Masaüstünde Kök Bağlan bildirimi gösterir."""
    if not var("notify-send"):
        return
    temiz = lambda s, n: html.escape(re.sub(r"[\x00-\x08\x0b-\x1f]", "", str(s))[:n])
    try:
        subprocess.Popen(["notify-send", "-a", "Kök Bağlan", "-i", "network-wireless",
                          temiz(baslik, 80), temiz(metin, 400)], env=ORTAM,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass


# ───────────────────────── Pano ─────────────────────────
class Pano:
    MAKS = 1 << 20
    RESIM_MAKS = 10 << 20

    def __init__(self, degisti, resim_degisti=None):
        self.degisti, self.resim_degisti = degisti, resim_degisti
        self.son = None
        self.resim, self.resim_hash = None, None
        self.kilit = threading.Lock()

    def desteklenir(self):
        return var("xclip")

    def hedefler(self):
        r = calistir(["xclip", "-selection", "clipboard", "-t", "TARGETS", "-o"], zaman=2)
        return r.stdout.decode(errors="replace").split() if r and r.returncode == 0 else []

    def oku(self):
        r = calistir(["xclip", "-selection", "clipboard", "-o"], zaman=2)
        if r is None or r.returncode != 0:
            return None
        return r.stdout[: self.MAKS].decode("utf-8", "replace")

    def resim_oku(self):
        r = calistir(["xclip", "-selection", "clipboard", "-t", "image/png", "-o"], zaman=4)
        if r and r.returncode == 0 and 0 < len(r.stdout) <= self.RESIM_MAKS and r.stdout[:4] == b"\x89PNG":
            return r.stdout
        return None

    def _tut(self, hedef, veri):
        try:
            p = subprocess.Popen(["xclip", "-selection", "clipboard", "-t", hedef, "-i"], stdin=subprocess.PIPE,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=ORTAM)
            p.stdin.write(veri); p.stdin.close()
        except Exception as e:
            hata.kaydet("pano_resim" if hedef.startswith("image") else "pano", "panoya yazılamadı: %s" % e, e)

    def ayarla(self, metin):
        metin = str(metin)[: self.MAKS]
        with self.kilit:
            self.son = metin
        self._tut("UTF8_STRING", metin.encode())

    def resim_ayarla(self, png):
        with self.kilit:
            self.resim, self.resim_hash = png, hashlib.md5(png).hexdigest()
        self._tut("image/png", png)

    def dongu(self, etkin_mi, istemci_var_mi):
        while True:
            time.sleep(0.8)
            if not (etkin_mi() and istemci_var_mi() and self.desteklenir()):
                continue
            if "image/png" in self.hedefler():
                png = self.resim_oku()
                if png:
                    h = hashlib.md5(png).hexdigest()
                    with self.kilit:
                        yeni = h != self.resim_hash
                        if yeni:
                            self.resim, self.resim_hash = png, h
                    if yeni and self.resim_degisti:
                        self.resim_degisti(h)
                    continue
            v = self.oku()
            if v is None:
                continue
            with self.kilit:
                if v == self.son:
                    continue
                self.son = v
            if v:
                self.degisti(v)


def resim_png(veri):
    """Yüklenen resmi (PNG/JPEG/WebP/GIF…) güvenli biçimde PNG'ye çevirir; geçersizse None."""
    try:
        from PIL import Image
        Image.MAX_IMAGE_PIXELS = 60_000_000
        im = Image.open(io.BytesIO(veri))
        im.load()
        b = io.BytesIO()
        im.convert("RGBA" if im.mode in ("RGBA", "LA", "P") else "RGB").save(b, "PNG")
        return b.getvalue()
    except Exception:
        return None


# ───────────────────── Fare ve klavye ─────────────────────
TUS_RE = re.compile(r"^[A-Za-z0-9_]+(\+[A-Za-z0-9_]+)*$")
DUGMELER = {"sol": "1", "orta": "2", "sag": "3"}


class Girdi:
    def __init__(self, ortam=None):
        self.ortam = ortam or ORTAM
        self.q = queue.Queue(maxsize=500)
        threading.Thread(target=self._dongu, daemon=True).start()

    def desteklenir(self):
        return var("xdotool") and bool(ORTAM.get("DISPLAY"))

    def ekle(self, *o):
        try:
            self.q.put_nowait(o)
        except queue.Full:
            pass

    def _x(self, *a):
        r = calistir(["xdotool", *a], zaman=3, ortam=self.ortam)
        if r is None or r.returncode != 0:
            hata.kaydet("ikinci" if self.ortam is not ORTAM else "uzaktan", "xdotool başarısız (%s): %s" % (a[0], (" ".join(r.stderr.decode(errors="replace").split())[:120] if r else "çalışmadı")))

    def _dongu(self):
        bekleyen = None
        while True:
            o = bekleyen or self.q.get()
            bekleyen = None
            if o[0] in ("h", "k"):  # art arda gelen hareket/kaydırmaları birleştir
                dx, dy = o[1], o[2]
                while True:
                    try:
                        n = self.q.get_nowait()
                    except queue.Empty:
                        break
                    if n[0] == o[0]:
                        dx += n[1]; dy += n[2]
                    else:
                        bekleyen = n; break
                if o[0] == "h":
                    self._x("mousemove_relative", "--", str(dx), str(dy))
                else:
                    self._kaydir(dx, dy)
            elif o[0] == "t":
                self._x("click", "--repeat", str(o[2]), "--delay", "60", o[1])
            elif o[0] == "b":
                self._x("mousedown" if o[2] else "mouseup", o[1])
            elif o[0] == "m":
                self._mutlak(o[1], o[2])
            elif o[0] == "y":
                self._x("type", "--delay", "4", "--clearmodifiers", "--", o[1])
            elif o[0] == "u":
                self._x("key", "--clearmodifiers", o[1])
            elif o[0] == "d":   # tuş basılı/bırakıldı (bilgisayardan bilgisayara geçiş)
                self._x("keydown" if o[2] else "keyup", o[1])

    def _kaydir(self, dx, dy):
        if dy:
            self._x("click", "--repeat", str(min(abs(dy), 20)), "--delay", "5", "5" if dy > 0 else "4")
        if dx:
            self._x("click", "--repeat", str(min(abs(dx), 20)), "--delay", "5", "7" if dx > 0 else "6")

    def boyut(self):
        r = calistir(["xdotool", "getdisplaygeometry"], zaman=2, ortam=self.ortam)
        try:
            w, h = r.stdout.split()
            return int(w), int(h)
        except Exception:
            return 1920, 1080

    def _mutlak(self, x, y):
        w, h = self.boyut()
        self._x("mousemove", str(int(max(0, min(1, x)) * (w - 1))), str(int(max(0, min(1, y)) * (h - 1))))

    # genel arayüz (değerler doğrulanır)
    def hareket(self, dx, dy):
        self.ekle("h", max(-400, min(400, int(dx))), max(-400, min(400, int(dy))))

    def kaydir(self, dx, dy):
        self.ekle("k", max(-20, min(20, int(dx))), max(-20, min(20, int(dy))))

    def tikla(self, d, sayi=1):
        if d in DUGMELER:
            self.ekle("t", DUGMELER[d], max(1, min(3, int(sayi))))

    def basili(self, d, asagi):
        if d in DUGMELER:
            self.ekle("b", DUGMELER[d], bool(asagi))

    def mutlak(self, x, y):
        self.ekle("m", float(x), float(y))

    def yaz(self, metin):
        metin = str(metin)[:2000]
        if metin:
            self.ekle("y", metin)

    def tus_durum(self, ad, asagi):
        ad = str(ad)
        if len(ad) <= 40 and re.match(r"^[A-Za-z0-9_]+$", ad):
            self.ekle("d", ad, bool(asagi))

    def tus(self, ad):
        ad = str(ad)
        if len(ad) <= 60 and TUS_RE.match(ad):
            self.ekle("u", ad)


# ───────────────────────── Ekran ─────────────────────────
class Ekran:
    def __init__(self):
        try:
            from PIL import Image, ImageGrab, ImageDraw
            self.Image, self.Grab, self.Draw = Image, ImageGrab, ImageDraw
            self.ok = True
        except Exception as e:
            self.ok = False
            hata.kaydet("ekran", "Pillow yüklenemedi: %s" % e, e, "UYARI")
        self.xdisp = None
        try:
            import Xlib.display
            self.xlib = Xlib.display
        except Exception:
            self.xlib = None

    def desteklenir(self):
        return self.ok

    def imleç(self, disp):
        try:
            p = disp.screen().root.query_pointer()
            return p.root_x, p.root_y
        except Exception:
            return None

    def kare(self, genislik=1280, kalite=55, disp=None):
        """Ekranın bir karesini JPEG olarak döndürür (imleç çizilir)."""
        im = self.Grab.grab().convert("RGB")
        w0, h0 = im.size
        konum = self.imleç(disp) if disp else None
        if genislik and w0 > genislik:
            oran = genislik / w0
            im = im.resize((genislik, int(h0 * oran)), self.Image.BILINEAR)
        else:
            oran = 1.0
        if konum:
            x, y = konum[0] * oran, konum[1] * oran
            d = self.Draw.Draw(im)
            d.polygon([(x, y), (x, y + 17), (x + 4, y + 13), (x + 8, y + 20), (x + 11, y + 18),
                       (x + 7, y + 11), (x + 12, y + 11)], fill=(255, 255, 255), outline=(0, 0, 0))
        b = io.BytesIO()
        im.save(b, "JPEG", quality=max(20, min(90, int(kalite))), optimize=False)
        return b.getvalue()

    def yeni_baglanti(self):
        if self.xlib:
            try:
                return self.xlib.Display()
            except Exception:
                return None
        return None


# ─────────────────────── Deck (hızlı düğmeler) ───────────────────────
SINK = "@DEFAULT_AUDIO_SINK@"
SRC = "@DEFAULT_AUDIO_SOURCE@"
DECK = {
    "ses_art": [["wpctl", "set-volume", "-l", "1.0", SINK, "5%+"], ["pactl", "set-sink-volume", "@DEFAULT_SINK@", "+5%"]],
    "ses_azalt": [["wpctl", "set-volume", SINK, "5%-"], ["pactl", "set-sink-volume", "@DEFAULT_SINK@", "-5%"]],
    "sessiz": [["wpctl", "set-mute", SINK, "toggle"], ["pactl", "set-sink-mute", "@DEFAULT_SINK@", "toggle"]],
    "mikrofon": [["wpctl", "set-mute", SRC, "toggle"]],
    "oynat": [["playerctl", "play-pause"], ["xdotool", "key", "XF86AudioPlay"]],
    "sonraki": [["playerctl", "next"], ["xdotool", "key", "XF86AudioNext"]],
    "onceki": [["playerctl", "previous"], ["xdotool", "key", "XF86AudioPrev"]],
    "kilitle": [["xflock4"], ["loginctl", "lock-session"]],
    "uyut": [["systemctl", "suspend"]],
    "ekran_kapat": [["xset", "dpms", "force", "off"]],
    "masaustu": [["xdotool", "key", "super+d"]],
    "pencere": [["xdotool", "key", "alt+Tab"]],
    "tam_ekran": [["xdotool", "key", "F11"]],
    "goruntu": [["xdotool", "key", "Print"]],
    "parlaklik_art": [["brightnessctl", "set", "+10%"], ["xbacklight", "-inc", "10"]],
    "parlaklik_azalt": [["brightnessctl", "set", "10%-"], ["xbacklight", "-dec", "10"]],
}


def deck_calistir(a, v=None):
    if a == "ses_ayarla":
        yuzde = max(0, min(100, int(v)))
        komutlar = [["wpctl", "set-volume", SINK, "%d%%" % yuzde],
                    ["pactl", "set-sink-volume", "@DEFAULT_SINK@", "%d%%" % yuzde]]
    else:
        komutlar = DECK.get(a)
    if not komutlar:
        return False
    for k in komutlar:
        if var(k[0]):
            r = calistir(k, zaman=4)
            if r is not None and r.returncode == 0:
                return True
    return False


def ses_durumu():
    r = calistir(["wpctl", "get-volume", SINK], zaman=2)
    if r and r.returncode == 0:
        m = re.search(r"([\d.]+)", r.stdout.decode())
        if m:
            return {"v": int(round(float(m.group(1)) * 100)), "sessiz": b"MUTED" in r.stdout}
    return None


# ─────────────── Masaüstü bildirimlerini dinle (telefona iletmek için) ───────────────
def bildirim_dinle(gonder, etkin_mi):
    """dbus-monitor çıktısından Notify çağrılarını okur; blok bitince (ya da 0,4 sn sessizlikte) iletir."""
    import select
    if not var("dbus-monitor"):
        return
    kural = "interface='org.freedesktop.Notifications',member='Notify'"
    while True:
        try:
            p = subprocess.Popen(["dbus-monitor", "--session", kural], stdout=subprocess.PIPE,
                                 stderr=subprocess.DEVNULL, bufsize=0, env=ORTAM)
        except Exception as e:
            hata.kaydet("bildirim", "dbus-monitor başlatılamadı: %s" % e, e)
            time.sleep(30); continue
        blok, tampon = [], b""

        def isle():
            metin = "".join(blok)
            blok.clear()
            if "member=Notify" not in metin:
                return
            s = [m.group(1) for m in re.finditer(r'^\s{3}string "(.*?)"$', metin, re.M | re.S)]
            if len(s) >= 4 and s[0] != "Kök Bağlan" and etkin_mi():
                gonder({"t": "bildirim", "uygulama": s[0][:40], "baslik": s[2][:120], "metin": s[3][:500],
                        "z": int(time.time())})

        while True:
            hazir, _, _ = select.select([p.stdout], [], [], 0.4)
            if not hazir:
                isle(); continue
            parca = os.read(p.stdout.fileno(), 65536)
            if not parca:
                break
            tampon += parca
            *satirlar, tampon = tampon.split(b"\n")
            for satir in satirlar:
                satir = satir.decode("utf-8", "replace") + "\n"
                if satir.startswith(("method call", "signal", "method return", "error")):
                    isle()
                blok.append(satir)
        isle()
        time.sleep(5)


# ───────────────────────── Dosyalar ─────────────────────────
def guvenli_ad(ad):
    ad = os.path.basename(str(ad).replace("\\", "/"))
    ad = re.sub(r"[\x00-\x1f/]", "", ad).strip().lstrip(".")
    return ad[:200] or "dosya"


def benzersiz(klasor, ad):
    ad = guvenli_ad(ad)
    yol = os.path.join(klasor, ad)
    if not os.path.exists(yol):
        return yol
    govde, uzanti = os.path.splitext(ad)
    i = 1
    while os.path.exists(os.path.join(klasor, "%s (%d)%s" % (govde, i, uzanti))):
        i += 1
    return os.path.join(klasor, "%s (%d)%s" % (govde, i, uzanti))


def klasor_yolu(k):
    return {"gelen": ayar.GELEN, "paylas": ayar.PAYLAS}.get(k)


def dosya_listesi(klasor):
    cikti = []
    try:
        for e in os.scandir(klasor):
            if e.is_file(follow_symlinks=False) and not e.name.startswith("."):
                st = e.stat()
                cikti.append({"ad": e.name, "boyut": st.st_size, "z": int(st.st_mtime)})
    except OSError:
        pass
    return sorted(cikti, key=lambda x: -x["z"])


def dosya_imzasi():
    return hashlib.md5(json.dumps([dosya_listesi(ayar.GELEN), dosya_listesi(ayar.PAYLAS)]).encode()).hexdigest()


# ───────────────────────── USB (Android) ─────────────────────────
def adb_cihazlari():
    r = calistir(["adb", "devices"], zaman=6)
    if not r:
        return {}
    d = {}
    for s in r.stdout.decode(errors="replace").splitlines()[1:]:
        p = s.split()
        if len(p) >= 2:
            d[p[0]] = p[1]
    return d


def usb_baglan(seri, port):
    """adb reverse: telefon https://localhost:PORT adresiyle bilgisayara USB üzerinden ulaşır."""
    r = calistir(["adb", "-s", seri, "reverse", "tcp:%d" % port, "tcp:%d" % port], zaman=8)
    if not (r and r.returncode == 0):
        hata.kaydet("usb", "adb reverse başarısız (%s): %s" % (seri, (" ".join(r.stderr.decode(errors="replace").split())[:120] if r else "zaman aşımı")))
    return bool(r and r.returncode == 0)


def usb_ac(seri, port):
    calistir(["adb", "-s", seri, "shell", "am", "start", "-a", "android.intent.action.VIEW",
              "-d", "https://localhost:%d" % port], zaman=8)


# ───────────────────────── Ses (bilgisayar → telefon) ─────────────────────────
class Ses:
    """Varsayılan çıkışın sesini (monitor) ham PCM olarak WebSocket'ten akıtır. Tek yakalama, çok dinleyici."""
    RATE, CH, CHUNK = 32000, 2, 3200   # 25 ms'lik parçalar, s16le

    def __init__(self):
        self.kilit = threading.Lock()
        self.dinleyen = {}   # ws -> Queue
        self.islem = None

    def desteklenir(self):
        return var("parec") or var("pw-record")

    def _komut(self):
        if var("parec"):
            return ["parec", "--format=s16le", "--rate=%d" % self.RATE, "--channels=%d" % self.CH,
                    "--device=@DEFAULT_MONITOR@", "--latency-msec=40", "--raw"]
        return ["pw-record", "--rate", str(self.RATE), "--channels", str(self.CH), "--format", "s16",
                "-P", "stream.capture.sink=true", "-"]

    def ekle(self, ws):
        with self.kilit:
            if ws in self.dinleyen:
                return True
            if not self.desteklenir():
                hata.kaydet("ses", "parec/pw-record yok", None, "UYARI")
                return False
            if self.islem is None:
                try:
                    self.islem = subprocess.Popen(self._komut(), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=ORTAM, bufsize=0)
                except Exception as e:
                    hata.kaydet("ses", "ses yakalama başlatılamadı: %s" % e, e)
                    return False
                threading.Thread(target=self._oku, args=(self.islem,), daemon=True).start()
            q = queue.Queue(maxsize=24)  # ≈ 0,6 sn; yavaş istemcide eski parçalar atılır
            self.dinleyen[ws] = q
        threading.Thread(target=self._gonder, args=(ws, q), daemon=True).start()
        return True

    def cikar(self, ws):
        with self.kilit:
            self.dinleyen.pop(ws, None)
            if not self.dinleyen:
                self._durdur()

    def hepsini_durdur(self):
        with self.kilit:
            self.dinleyen.clear()
            self._durdur()

    def _durdur(self):
        p, self.islem = self.islem, None
        if p:
            try:
                p.terminate()
            except Exception:
                pass

    def _oku(self, p):
        try:
            while True:
                b = b""
                while len(b) < self.CHUNK:
                    k = p.stdout.read(self.CHUNK - len(b))
                    if not k:
                        raise EOFError
                    b += k
                with self.kilit:
                    qs = list(self.dinleyen.values())
                for q in qs:
                    try:
                        q.put_nowait(b)
                    except queue.Full:
                        try: q.get_nowait()
                        except queue.Empty: pass
                        try: q.put_nowait(b)
                        except queue.Full: pass
        except Exception:
            with self.kilit:
                aktif = self.islem is p
                bekleyen = list(self.dinleyen.items())
            if aktif and bekleyen:
                hata.kaydet("ses", "ses yakalama beklenmedik şekilde durdu (ses sunucusu çalışıyor mu?)")
                for ws, q in bekleyen:
                    q.put(None)

    def _gonder(self, ws, q):
        while True:
            try:
                b = q.get(timeout=2)
            except queue.Empty:
                with self.kilit:
                    if ws not in self.dinleyen:
                        return
                continue
            if b is None:
                try: ws.gonder({"t": "ses_hata", "mesaj": "Bilgisayarda ses yakalanamadı"})
                except Exception: pass
                self.cikar(ws); return
            try:
                ws.ikili(b)
            except Exception:
                self.cikar(ws); return


# ─────────────── Telefon mikrofonu → bilgisayar (sanal mikrofon) ───────────────
class Mikrofon:
    """Telefondan gelen 16 kHz mono PCM, 'Kök-Telefon-Mikrofonu' adlı sanal mikrofona yazılır."""
    RATE = 16000

    def __init__(self):
        self.kilit = threading.Lock()
        self.ws, self.islem = None, None
        self.moduller = []   # yüklediğimiz pulse modül numaraları

    def desteklenir(self):
        return var("pactl") and var("pacat")

    def _hazirla(self):
        r = calistir(["pactl", "list", "short", "sinks"], zaman=4)
        if r is None or r.returncode != 0:
            raise RuntimeError("ses sunucusuna ulaşılamadı (PipeWire/Pulse çalışıyor mu?)")
        if b"kok_mikrofon" not in r.stdout:
            r = calistir(["pactl", "load-module", "module-null-sink", "sink_name=kok_mikrofon",
                          "sink_properties=device.description=Kok-Telefon-Mikrofonu-cikis"], zaman=5)
            if r is None or r.returncode != 0:
                raise RuntimeError("sanal ses çıkışı oluşturulamadı")
            self.moduller.append(r.stdout.decode().strip())
        r = calistir(["pactl", "list", "short", "sources"], zaman=4)
        if r is not None and b"kok_mikrofon_kaynak" not in r.stdout:
            r = calistir(["pactl", "load-module", "module-remap-source", "master=kok_mikrofon.monitor",
                          "source_name=kok_mikrofon_kaynak", "source_properties=device.description=Kok-Telefon-Mikrofonu"], zaman=5)
            if r is None or r.returncode != 0:
                raise RuntimeError("sanal mikrofon oluşturulamadı")
            self.moduller.append(r.stdout.decode().strip())

    def ekle(self, ws):
        with self.kilit:
            if self.ws is not None and self.ws is not ws:
                return "Başka bir cihaz mikrofonu kullanıyor"
            if not self.desteklenir():
                hata.kaydet("mikrofon", "pactl/pacat yok", None, "UYARI")
                return "Bilgisayarda pactl/pacat yok"
            try:
                self._hazirla()
                if self.islem is None or self.islem.poll() is not None:
                    self.islem = subprocess.Popen(["pacat", "--playback", "--device=kok_mikrofon", "--format=s16le",
                                                   "--rate=%d" % self.RATE, "--channels=1", "--raw", "--latency-msec=60"],
                                                  stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=ORTAM)
            except Exception as e:
                hata.kaydet("mikrofon", "sanal mikrofon kurulamadı: %s" % e, e)
                return "Sanal mikrofon kurulamadı: %s" % e
            self.ws = ws
        return None

    def yaz(self, ws, veri):
        if ws is not self.ws or not self.islem or len(veri) > 65536:
            return
        try:
            self.islem.stdin.write(veri); self.islem.stdin.flush()
        except Exception as e:
            hata.kaydet("mikrofon", "mikrofona yazılamadı: %s" % e, e)
            self.cikar(ws)

    def cikar(self, ws):
        with self.kilit:
            if self.ws is not ws:
                return
            self.ws = None
            p, self.islem = self.islem, None
        if p:
            try: p.stdin.close(); p.terminate()
            except Exception: pass

    def temizle(self):
        """Hizmet kapanırken yüklediğimiz sanal aygıtları kaldır."""
        self.cikar(self.ws)
        for n in reversed(self.moduller):
            calistir(["pactl", "unload-module", n], zaman=3)
        self.moduller = []


# ─────────────── Telefon kamerası → bilgisayar ───────────────
class Kamera:
    """Telefondan gelen JPEG kareleri tutar; /kamera.mjpg ve /kamera.jpg olarak sunulur."""
    MAKS = 2 << 20

    def __init__(self):
        self.durum = threading.Condition()
        self.ws, self.kare, self.sayi, self.zaman = None, None, 0, 0.0
        self.jetonlar = {}

    def ac(self, ws):
        with self.durum:
            if self.ws is not None and self.ws is not ws:
                return False
            self.ws = ws
        return True

    def kapat(self, ws):
        with self.durum:
            if self.ws is ws:
                self.ws, self.kare = None, None
                self.durum.notify_all()

    def koy(self, ws, b):
        if ws is not self.ws or b[:2] != b"\xff\xd8" or len(b) > self.MAKS:
            return
        with self.durum:
            self.kare, self.sayi, self.zaman = b, self.sayi + 1, time.time()
            self.durum.notify_all()

    def bekle(self, son, saniye=2.0):
        with self.durum:
            self.durum.wait_for(lambda: self.sayi != son or self.ws is None, saniye)
            return self.kare, self.sayi

    def aktif(self):
        return self.ws is not None

    def jeton(self):
        import secrets
        t = secrets.token_urlsafe(16)
        simdi = time.time()
        self.jetonlar = {k: v for k, v in self.jetonlar.items() if v > simdi}
        self.jetonlar[t] = simdi + 600
        return t

    def jeton_gecerli(self, t):
        return self.jetonlar.get(t, 0) > time.time()


# ─────────────── İkinci masaüstü (sanal X sunucusu) ───────────────
UYGULAMALAR = {  # telefondan başlatılabilen uygulamalar (izin listesi; rastgele komut çalıştırılamaz)
    "terminal": ["xfce4-terminal", "xterm"], "dosyalar": ["thunar", "pcmanfm"], "tarayici": ["firefox", "firefox-esr", "chromium"],
    "metin": ["mousepad", "gedit"], "hesap": ["galculator", "xcalc"]}


class Ikinci:
    """Ayrı bir sanal X sunucusu (Xvfb) açar: telefon/tablet 'ikinci masaüstü' olarak kullanır.
    Not: ana masaüstünün uzantısı değildir; uygulamalar buradan başlatılır (X11'de GPU'suz gerçek genişletme mümkün değil)."""

    def __init__(self):
        self.kilit = threading.RLock()
        self.durum = None
        self.yol = os.path.join(ayar.DURUM, "ikinci.json")
        self.yakalayici = None
        self.yk_kilit = threading.Lock()

    def desteklenir(self):
        return var("Xvfb") and var("xauth") and var("xdotool")

    def aktif(self):
        return self.durum is not None

    def _bos_ekran(self):
        for n in range(90, 120):
            if not os.path.exists("/tmp/.X11-unix/X%d" % n) and not os.path.exists("/tmp/.X%d-lock" % n):
                return n
        return None

    def ac(self, ws, w, h):
        """None = tamam, aksi halde hata iletisi."""
        with self.kilit:
            if self.durum:
                return None if self.durum["ws"] is ws else "Başka bir cihaz ikinci masaüstünü kullanıyor"
            if not self.desteklenir():
                hata.kaydet("ikinci", "Xvfb/xauth/xdotool eksik", None, "UYARI")
                return "Bilgisayarda Xvfb/xauth kurulu değil (sudo apt install xvfb xauth)"
            w, h = max(640, min(1920, int(w))), max(480, min(1200, int(h)))
            n = self._bos_ekran()
            if n is None:
                return "Boş ekran numarası bulunamadı"
            xa = os.path.join(ayar.DURUM, "ikinci.xauth")
            try:
                import secrets
                if os.path.exists(xa): os.remove(xa)
                r = calistir(["xauth", "-f", xa, "add", ":%d" % n, ".", secrets.token_hex(16)], zaman=4)
                if r is None or r.returncode != 0:
                    raise RuntimeError("xauth başarısız")
                os.chmod(xa, 0o600)
                ortam = dict(ORTAM, DISPLAY=":%d" % n, XAUTHORITY=xa)
                xs = subprocess.Popen(["Xvfb", ":%d" % n, "-screen", "0", "%dx%dx24" % (w, h), "-auth", xa,
                                       "-nolisten", "tcp", "-noreset"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                      start_new_session=True)
                for _ in range(50):
                    if xs.poll() is not None:
                        raise RuntimeError("Xvfb başlamadı (çıkış %s)" % xs.returncode)
                    if os.path.exists("/tmp/.X11-unix/X%d" % n):
                        r = calistir(["xdotool", "getdisplaygeometry"], zaman=2, ortam=ortam)
                        if r and r.returncode == 0:
                            break
                    time.sleep(0.1)
                else:
                    xs.terminate(); raise RuntimeError("sanal ekrana bağlanılamadı")
                ayar._yaz(self.yol, {"pid": xs.pid, "ekran": n, "xauth": xa})
                calistir(["xsetroot", "-solid", "#1b1f2a"], zaman=2, ortam=ortam)
                wm = None
                for ad in ("xfwm4", "openbox", "metacity"):
                    if var(ad):
                        try:
                            wm = subprocess.Popen([ad] + (["--compositor=off"] if ad == "xfwm4" else []), env=ortam,
                                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
                        except Exception:
                            wm = None
                        break
                ortam_py = dict(ortam, PYTHONPATH=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
                yk = subprocess.Popen([sys.executable, "-m", "kok_baglan.yakala"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                      stderr=subprocess.DEVNULL, env=ortam_py, bufsize=0)
                self.yakalayici = yk
                self.durum = {"ws": ws, "n": n, "w": w, "h": h, "xs": xs, "wm": wm, "ortam": ortam, "xauth": xa,
                              "girdi": Girdi(ortam), "uyg": []}
                return None
            except Exception as e:
                hata.kaydet("ikinci", "ikinci masaüstü açılamadı: %s" % e, e)
                self._temizle_sureclar()
                return "İkinci masaüstü açılamadı: %s" % e

    def _temizle_sureclar(self):
        d, self.durum = self.durum, None
        yk, self.yakalayici = self.yakalayici, None
        for p in [yk] + ([d["wm"]] + d["uyg"] + [d["xs"]] if d else []):
            if p:
                try: p.terminate()
                except Exception: pass
        if d:
            for p in [d["xs"]]:
                try: p.wait(timeout=3)
                except Exception:
                    try: p.kill()
                    except Exception: pass
            for f in (d["xauth"], self.yol):
                try: os.remove(f)
                except OSError: pass

    def kapat(self, ws=None):
        with self.kilit:
            if self.durum and (ws is None or self.durum["ws"] is ws):
                self._temizle_sureclar()

    def kurtar(self):
        """Hizmet çöktüyse arkada kalan sanal ekranı temizle."""
        eski = ayar._oku(self.yol, None)
        if not eski:
            return
        try:
            with open("/proc/%d/cmdline" % eski["pid"], "rb") as f:
                if b"Xvfb" in f.read():
                    os.kill(eski["pid"], 15)
        except (OSError, KeyError):
            pass
        for f in (eski.get("xauth"), self.yol):
            try: os.remove(f)
            except (OSError, TypeError): pass

    def uygulama(self, ad):
        d = self.durum
        if not d or ad not in UYGULAMALAR:
            return False
        for komut in UYGULAMALAR[ad]:
            if var(komut):
                try:
                    d["uyg"].append(subprocess.Popen([komut], env=d["ortam"], stdout=subprocess.DEVNULL,
                                                     stderr=subprocess.DEVNULL, start_new_session=True))
                    d["uyg"] = [p for p in d["uyg"] if p.poll() is None]
                    return True
                except Exception as e:
                    hata.kaydet("ikinci", "%s başlatılamadı: %s" % (komut, e), e)
                    return False
        return False

    def mevcut_uygulamalar(self):
        return [a for a, k in UYGULAMALAR.items() if any(var(x) for x in k)]

    def kare(self, genislik=1280, kalite=55):
        with self.yk_kilit:
            yk = self.yakalayici
            if not yk or yk.poll() is not None:
                raise RuntimeError("yakalayıcı çalışmıyor")
            yk.stdin.write(("%d %d\n" % (genislik, kalite)).encode())
            b = b""
            while len(b) < 4:
                k = yk.stdout.read(4 - len(b))
                if not k: raise RuntimeError("yakalayıcı kapandı")
                b += k
            n = struct.unpack(">I", b)[0]
            veri = b""
            while len(veri) < n:
                k = yk.stdout.read(n - len(veri))
                if not k: raise RuntimeError("yakalayıcı kapandı")
                veri += k
            return veri
