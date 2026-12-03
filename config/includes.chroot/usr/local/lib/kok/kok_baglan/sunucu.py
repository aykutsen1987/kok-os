# Kök Bağlan – HTTPS + WebSocket sunucusu ve yerel denetim soketi
import os, sys, ssl, json, time, socket, socketserver, threading, mimetypes, re, signal, shutil, hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit, parse_qs, quote
from . import SURUM, ayar, guvenlik, hata, gecis as G, moduller as M
from .ws import WS, kabul

STATIK = {"/sw.js": "sw.js", "/": "index.html", "/index.html": "index.html", "/app.js": "app.js", "/stil.css": "stil.css",
          "/manifest.json": "manifest.json", "/ikon.png": "ikon.png", "/kok-ca.crt": None}
CSP = ("default-src 'self'; img-src 'self' data: blob:; style-src 'self'; script-src 'self'; "
       "connect-src 'self' wss: ws:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")


def mdns_adi():
    """kok-XXXX.local: makine kimliğinden türetilir, ağdaki başka Kök OS bilgisayarlarıyla çakışmaz."""
    try:
        mid = open("/etc/machine-id").read().strip()
    except OSError:
        mid = hashlib.md5(socket.gethostname().encode()).hexdigest()
    return "kok-" + mid[:4]


class Durum:
    """Çalışan hizmetin tüm durumu."""

    def __init__(self):
        self.ayar = ayar.Ayar()
        self.cihazlar = ayar.Cihazlar()
        self.eslesme = guvenlik.Eslesme()
        self.istemciler = {}          # WS -> cihaz id
        self.kilit = threading.RLock()
        self.pano = M.Pano(lambda v: self.yayin({"t": "pano", "v": v}, modul="pano"),
                           lambda h: self.yayin({"t": "pano_resim", "h": h}, modul="pano"))
        self.girdi = M.Girdi()
        self.ses = M.Ses()
        self.mikrofon = M.Mikrofon()
        self.kamera = M.Kamera()
        self.ikinci = M.Ikinci()
        self.ekran = M.Ekran()
        self.izleyen = 0
        self.birak_yol = os.path.join(ayar.VERI, "birak.json")
        self.birak = ayar._oku(self.birak_yol, [])[-200:]
        self.sunucu = None
        self.cert = ""
        self.ca = ""
        self.usb_bagli = set()
        self.baslangic = time.time()

    @staticmethod
    def _xlib():
        try:
            import Xlib  # noqa
            return os.environ.get("XDG_SESSION_TYPE", "") != "wayland"
        except Exception:
            return False

    def yayin(self, nesne, modul=None, haric=None, cihaz=None):
        if modul and not self.ayar.modul(modul):
            return
        with self.kilit:
            liste = list(self.istemciler.items())
        for ws, cid in liste:
            if ws is haric or (cihaz and cid != cihaz):
                continue
            try:
                ws.gonder(nesne)
            except Exception:
                self.cikar(ws)

    def cikar(self, ws):
        with self.kilit:
            self.istemciler.pop(ws, None)
        self.ses.cikar(ws)
        self.mikrofon.cikar(ws)
        self.kamera.kapat(ws)
        self.ikinci.kapat(ws)
        ws.kapat()

    def cihaz_kopar(self, cid):
        with self.kilit:
            hedef = [w for w, c in self.istemciler.items() if c == cid]
        for w in hedef:
            self.cikar(w)

    def birak_ekle(self, kayit):
        with self.kilit:
            self.birak.append(kayit)
            self.birak = self.birak[-200:]
            ayar._yaz(self.birak_yol, self.birak)

    def adresler(self):
        port = self.ayar.v["port"]
        a = ["https://%s.local:%d" % (mdns_adi(), port)]
        a += ["https://%s:%d" % (ip, port) for ip in ayar.yerel_ipler()]
        return a

    def ozet(self):
        with self.kilit:
            bagli = sorted({self.cihazlar.ad(c) for c in self.istemciler.values()})
        return {"surum": SURUM, "ad": self.ayar.v["ad"], "port": self.ayar.v["port"], "acik": True,
                "adresler": self.adresler(), "kod": self.eslesme.kod, "kod_kalan": self.eslesme.kalan(),
                "moduller": self.ayar.v["moduller"], "cihazlar": self.cihazlar.liste(), "bagli": bagli,
                "parmak": guvenlik.parmak(self.ca), "izleyen": self.izleyen,
                "destek": {"pano": self.pano.desteklenir(), "uzaktan": self.girdi.desteklenir(), "ses": self.ses.desteklenir(), "mikrofon": self.mikrofon.desteklenir(), "ikinci": self.ikinci.desteklenir(), "gecis": self._xlib(),
                           "ekran": self.ekran.desteklenir(), "usb": M.var("adb"),
                           "bildirim": M.var("dbus-monitor")},
                "usb": sorted(self.usb_bagli), "gecis": self.gecis.ozet() if getattr(self, "gecis", None) else [],
                "mdns": mdns_adi() + ".local"}


D = None


class Istek(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "KokBaglan"
    sys_version = ""
    timeout = 60

    def setup(self):
        if not guvenlik.ozel_ip(self.client_address[0]):
            self.request.close()
            raise ConnectionError("yerel olmayan adres")
        self.request.settimeout(10)
        self.request.do_handshake()
        super().setup()

    def log_message(self, *a):
        pass

    # ── yardımcılar ──
    def baslik(self, kod, tur, uzunluk=None, ekstra=()):
        self.send_response(kod)
        self.send_header("Content-Type", tur)
        if uzunluk is not None:
            self.send_header("Content-Length", str(uzunluk))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", CSP)
        self.send_header("Cache-Control", "no-store")
        for k, v in ekstra:
            self.send_header(k, v)
        self.end_headers()

    def cevap(self, kod, govde, tur="text/plain; charset=utf-8", ekstra=()):
        if isinstance(govde, str):
            govde = govde.encode()
        self.baslik(kod, tur, len(govde), ekstra)
        if self.command != "HEAD":
            self.wfile.write(govde)

    def json(self, kod, nesne, ekstra=()):
        self.cevap(kod, json.dumps(nesne, ensure_ascii=False), "application/json; charset=utf-8", ekstra)

    def govde_json(self, maks=65536):
        n = int(self.headers.get("Content-Length") or 0)
        if n > maks:
            raise ValueError("büyük")
        return json.loads(self.rfile.read(n) or b"{}")

    def cihaz(self):
        c = self.headers.get("Cookie", "")
        m = re.search(r"(?:^|;\s*)kok_t=([A-Za-z0-9_\-]+)", c)
        cid = D.cihazlar.dogrula(m.group(1)) if m else None
        if cid:
            D.cihazlar.gor(cid, self.client_address[0])
        return cid

    def yetkisiz(self):
        self.json(401, {"hata": "Eşleşme gerekli"})

    # ── yönlendirme ──
    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        try:
            u = urlsplit(self.path)
            yol, q = u.path, {k: v[0] for k, v in parse_qs(u.query).items()}
            if yol in STATIK:
                return self.statik(STATIK[yol])
            if yol == "/api/bilgi":
                return self.bilgi()
            if yol in ("/kamera.mjpg", "/kamera.jpg"):
                return self.kamera(yol, q)
            cid = self.cihaz()
            if not cid:
                return self.yetkisiz()
            if yol == "/ws":
                return self.websocket(cid)
            if yol == "/api/dosyalar":
                k = M.klasor_yolu(q.get("k"))
                if not (k and D.ayar.modul("dosya")):
                    return self.json(403, {"hata": "Dosya paylaşımı kapalı"})
                return self.json(200, M.dosya_listesi(k))
            if yol == "/api/indir":
                return self.indir(q)
            if yol == "/api/pano-resim":
                if not D.ayar.modul("pano") or not D.pano.resim:
                    return self.json(404, {"hata": "Panoda resim yok"})
                return self.cevap(200, D.pano.resim, "image/png")
            if yol in ("/ekran.mjpg", "/ekran.jpg"):
                return self.ekran(yol, q, cid)
            if yol == "/ikinci.mjpg":
                return self.ikinci_akis(q, cid)
            self.json(404, {"hata": "Bulunamadı"})
        except (BrokenPipeError, ConnectionError, TimeoutError, ssl.SSLError):
            self.close_connection = True
        except Exception as e:
            hata.kaydet("sunucu", "GET %s: %s" % (self.path.split("?")[0], e), e)
            try: self.json(500, {"hata": "Sunucu hatası"})
            except Exception: pass

    def do_POST(self):
        try:
            u = urlsplit(self.path)
            yol, q = u.path, {k: v[0] for k, v in parse_qs(u.query).items()}
            if yol == "/api/eslestir":
                return self.eslestir()
            cid = self.cihaz()
            if not cid:
                return self.yetkisiz()
            if yol == "/api/yukle":
                return self.yukle(q, cid)
            if yol == "/api/sil":
                return self.sil()
            if yol == "/api/pano-resim":
                return self.pano_resim_yukle(cid)
            if yol == "/api/cikis":
                D.cihaz_kopar(cid)
                D.cihazlar.sil(cid)
                return self.json(200, {"ok": True}, [("Set-Cookie", "kok_t=; Path=/; Max-Age=0; Secure; HttpOnly")])
            self.json(404, {"hata": "Bulunamadı"})
        except (BrokenPipeError, ConnectionError, TimeoutError, ssl.SSLError):
            self.close_connection = True
        except (ValueError, KeyError):
            self.json(400, {"hata": "Geçersiz istek"})
        except Exception as e:
            hata.kaydet("sunucu", "POST %s: %s" % (self.path.split("?")[0], e), e)
            try: self.json(500, {"hata": "Sunucu hatası"})
            except Exception: pass

    # ── uç noktalar ──
    def statik(self, ad):
        if ad is None:  # yerel CA (yalnızca genel sertifika; özel anahtar asla sunulmaz)
            try:
                with open(D.ca, "rb") as f:
                    return self.cevap(200, f.read(), "application/x-x509-ca-cert",
                                      [("Content-Disposition", 'attachment; filename="kok-baglan-ca.crt"')])
            except OSError:
                return self.json(404, {"hata": "Bulunamadı"})
        try:
            with open(os.path.join(ayar.WEB, ad), "rb") as f:
                veri = f.read()
        except OSError:
            return self.json(404, {"hata": "Bulunamadı"})
        tur = mimetypes.guess_type(ad)[0] or "application/octet-stream"
        if tur.startswith("text/") or tur.endswith("javascript") or tur.endswith("json"):
            tur += "; charset=utf-8"
        self.cevap(200, veri, tur)

    def bilgi(self):
        cid = self.cihaz()
        o = {"surum": SURUM, "ad": D.ayar.v["ad"], "eslesmis": bool(cid)}
        if cid:
            o.update({"moduller": D.ayar.v["moduller"], "cihaz": D.cihazlar.ad(cid)})
        self.json(200, o)

    def eslestir(self):
        g = self.govde_json()
        ok, mesaj = D.eslesme.dene(self.client_address[0], g.get("kod", ""))
        if not ok:
            return self.json(403, {"hata": mesaj})
        cid, token = D.cihazlar.ekle(g.get("ad", "Cihaz"), self.client_address[0])
        D.eslesme.yeni()
        M.bildir("Yeni cihaz eşleşti", D.cihazlar.ad(cid))
        self.json(200, {"ok": True}, [("Set-Cookie",
                  "kok_t=%s; Path=/; Max-Age=31536000; HttpOnly; Secure; SameSite=Strict" % token)])

    def yukle(self, q, cid):
        if not D.ayar.modul("dosya"):
            return self.json(403, {"hata": "Dosya paylaşımı kapalı"})
        n = int(self.headers.get("Content-Length") or -1)
        maks = D.ayar.v["maks_dosya_mb"] * 1048576
        if n < 0:
            return self.json(411, {"hata": "Boyut gerekli"})
        if n > maks:
            return self.json(413, {"hata": "Dosya çok büyük"})
        if shutil.disk_usage(ayar.GELEN).free < n + (200 << 20):
            return self.json(507, {"hata": "Diskte yeterli yer yok"})
        yol = M.benzersiz(ayar.GELEN, q.get("ad", "dosya"))
        gecici = yol + ".kismi"
        kalan = n
        self.connection.settimeout(120)
        try:
            with open(gecici, "wb") as f:
                while kalan > 0:
                    b = self.rfile.read(min(1 << 20, kalan))
                    if not b:
                        raise ConnectionError("yarım kaldı")
                    f.write(b); kalan -= len(b)
            os.replace(gecici, yol)
        except Exception:
            try: os.remove(gecici)
            except OSError: pass
            self.close_connection = True
            return
        ad = os.path.basename(yol)
        M.bildir("Dosya alındı", "%s ← %s" % (ad, D.cihazlar.ad(cid)))
        self.json(200, {"ok": True, "ad": ad})

    def pano_resim_yukle(self, cid):
        if not D.ayar.modul("pano"):
            return self.json(403, {"hata": "Pano kapalı"})
        n = int(self.headers.get("Content-Length") or -1)
        if not 0 < n <= M.Pano.RESIM_MAKS:
            return self.json(413, {"hata": "Resim 10 MB'tan küçük olmalı"})
        self.connection.settimeout(60)
        png = M.resim_png(self.rfile.read(n))
        if not png:
            return self.json(415, {"hata": "Geçerli bir resim değil"})
        D.pano.resim_ayarla(png)
        D.yayin({"t": "pano_resim", "h": D.pano.resim_hash}, modul="pano")
        self.json(200, {"ok": True})

    def indir(self, q):
        k = M.klasor_yolu(q.get("k"))
        if not (k and D.ayar.modul("dosya")):
            return self.json(403, {"hata": "Dosya paylaşımı kapalı"})
        ad = M.guvenli_ad(q.get("ad", ""))
        yol = os.path.join(k, ad)
        if os.path.dirname(os.path.realpath(yol)) != os.path.realpath(k) or not os.path.isfile(yol) or os.path.islink(yol):
            return self.json(404, {"hata": "Dosya yok"})
        boyut = os.path.getsize(yol)
        self.baslik(200, "application/octet-stream", boyut,
                    [("Content-Disposition", "attachment; filename*=UTF-8''" + quote(ad))])
        if self.command == "HEAD":
            return
        self.connection.settimeout(120)
        with open(yol, "rb") as f:
            while True:
                b = f.read(1 << 20)
                if not b:
                    break
                self.wfile.write(b)

    def sil(self):
        g = self.govde_json()
        k = M.klasor_yolu(g.get("k"))
        if not (k and D.ayar.modul("dosya")):
            return self.json(403, {"hata": "Dosya paylaşımı kapalı"})
        yol = os.path.join(k, M.guvenli_ad(g.get("ad", "")))
        if os.path.isfile(yol) and not os.path.islink(yol) and os.path.dirname(os.path.realpath(yol)) == os.path.realpath(k):
            os.remove(yol)
            return self.json(200, {"ok": True})
        self.json(404, {"hata": "Dosya yok"})

    def ekran(self, yol, q, cid):
        if not (D.ayar.modul("ekran") and D.ekran.desteklenir()):
            return self.json(403, {"hata": "Ekran paylaşımı kapalı"})
        gen = max(320, min(3840, int(q.get("g", 1280))))
        kal = max(20, min(90, int(q.get("k", 55))))
        if yol == "/ekran.jpg":
            return self.cevap(200, D.ekran.kare(gen, kal), "image/jpeg")
        fps = max(1, min(30, int(q.get("f", 8))))
        sinir = "kokkare"
        self.connection.settimeout(None)
        self.baslik(200, "multipart/x-mixed-replace; boundary=" + sinir)
        D.izleyen += 1
        ad = D.cihazlar.ad(cid)
        M.bildir("Ekranınız izleniyor", ad + " ekranınızı görüntülüyor")
        disp = D.ekran.yeni_baglanti()
        son, son_z = None, 0
        try:
            while D.ayar.modul("ekran") and D.cihazlar.v.get(cid):
                t0 = time.time()
                kare = D.ekran.kare(gen, kal, disp)
                h = hash(kare)
                if h != son or t0 - son_z > 1.0:
                    self.wfile.write(("--%s\r\nContent-Type: image/jpeg\r\nContent-Length: %d\r\n\r\n" % (sinir, len(kare))).encode()
                                     + kare + b"\r\n")
                    self.wfile.flush()
                    son, son_z = h, t0
                time.sleep(max(0.0, 1.0 / fps - (time.time() - t0)))
        except (BrokenPipeError, ConnectionError, OSError):
            pass
        except Exception as e:
            hata.kaydet("ekran", "ekran yakalanamadı: %s" % e, e)
        finally:
            D.izleyen = max(0, D.izleyen - 1)
            self.close_connection = True

    def ikinci_akis(self, q, cid):
        if not (D.ayar.modul("ikinci") and D.ikinci.aktif()):
            return self.json(403, {"hata": "İkinci masaüstü kapalı"})
        gen = max(320, min(1920, int(q.get("g", 1280))))
        kal = max(20, min(90, int(q.get("k", 55))))
        fps = max(1, min(30, int(q.get("f", 10))))
        sinir = "kokikinci"
        self.connection.settimeout(None)
        self.baslik(200, "multipart/x-mixed-replace; boundary=" + sinir)
        son, son_z = None, 0
        try:
            while D.ayar.modul("ikinci") and D.ikinci.aktif() and D.cihazlar.v.get(cid):
                t0 = time.time()
                kare = D.ikinci.kare(gen, kal)
                if not kare:
                    time.sleep(0.2); continue
                h = hash(kare)
                if h != son or t0 - son_z > 1.0:
                    self.wfile.write(("--%s\r\nContent-Type: image/jpeg\r\nContent-Length: %d\r\n\r\n" % (sinir, len(kare))).encode() + kare + b"\r\n")
                    self.wfile.flush()
                    son, son_z = h, t0
                time.sleep(max(0.0, 1.0 / fps - (time.time() - t0)))
        except (BrokenPipeError, ConnectionError, OSError):
            pass
        except Exception as e:
            if D.ikinci.aktif():
                hata.kaydet("ikinci", "ikinci masaüstü akışı koptu: %s" % e, e)
        finally:
            self.close_connection = True

    def kamera(self, yol, q):
        yerel = self.client_address[0].startswith("127.") or self.client_address[0] == "::1"
        if not (self.cihaz() or (yerel and D.kamera.jeton_gecerli(q.get("t", "")))):
            return self.yetkisiz()
        if not D.ayar.modul("kamera"):
            return self.json(403, {"hata": "Kamera aktarımı kapalı"})
        if yol == "/kamera.jpg":
            kare, _ = D.kamera.bekle(-1, 0.1)
            if not kare:
                return self.json(404, {"hata": "Telefon kamerası kapalı"})
            return self.cevap(200, kare, "image/jpeg")
        sinir = "kokkamera"
        self.connection.settimeout(None)
        self.baslik(200, "multipart/x-mixed-replace; boundary=" + sinir)
        son = -1
        try:
            while D.ayar.modul("kamera"):
                kare, son2 = D.kamera.bekle(son, 5.0)
                if kare is None:
                    if not D.kamera.aktif():
                        break
                    continue
                if son2 == son:
                    continue
                son = son2
                self.wfile.write(("--%s\r\nContent-Type: image/jpeg\r\nContent-Length: %d\r\n\r\n" % (sinir, len(kare))).encode() + kare + b"\r\n")
                self.wfile.flush()
        except (BrokenPipeError, ConnectionError, OSError):
            pass
        finally:
            self.close_connection = True

    def websocket(self, cid):
        anahtar = self.headers.get("Sec-WebSocket-Key")
        origin = self.headers.get("Origin")
        if not anahtar or self.headers.get("Upgrade", "").lower() != "websocket":
            return self.json(400, {"hata": "WebSocket gerekli"})
        if origin and urlsplit(origin).netloc != self.headers.get("Host"):
            return self.json(403, {"hata": "Köken reddedildi"})
        self.send_response(101)
        self.send_header("Upgrade", "websocket")
        self.send_header("Connection", "Upgrade")
        self.send_header("Sec-WebSocket-Accept", kabul(anahtar))
        self.end_headers()
        self.wfile.flush()
        self.connection.settimeout(None)
        self.connection.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
        ws = WS(self.connection, self.rfile)
        with D.kilit:
            D.istemciler[ws] = cid
        ad = D.cihazlar.ad(cid)
        try:
            ws.gonder({"t": "merhaba", "ad": D.ayar.v["ad"], "cihaz": ad, "moduller": D.ayar.v["moduller"],
                       "pano": D.pano.son if D.ayar.modul("pano") else None,
                       "pano_resim": D.pano.resim_hash if D.ayar.modul("pano") else None,
                       "boyut": list(D.girdi.boyut()) if D.ayar.modul("uzaktan") and D.girdi.desteklenir() else None, "birak": D.birak[-50:],
                       "ses": M.ses_durumu() if D.ayar.modul("deck") else None,
                       "destek": {"uzaktan": D.girdi.desteklenir(), "ekran": D.ekran.desteklenir(), "ses": D.ses.desteklenir(),
                                  "mikrofon": D.mikrofon.desteklenir(), "ikinci": D.ikinci.desteklenir()}})
            while True:
                op, veri = ws.al()
                if op == 1:
                    self.mesaj(ws, cid, ad, json.loads(veri))
                elif op == 2 and veri:
                    if veri[0] == 1 and D.ayar.modul("mikrofon"):
                        D.mikrofon.yaz(ws, veri[1:])
                    elif veri[0] == 2 and D.ayar.modul("kamera"):
                        D.kamera.koy(ws, veri[1:])
        except (EOFError, ValueError, OSError, ssl.SSLError):
            pass
        finally:
            D.cikar(ws)
            self.close_connection = True

    def mesaj(self, ws, cid, ad, m):
        t, a = m.get("t"), D.ayar.modul
        g = D.girdi
        if m.get("ek"):   # ikinci masaüstüne yönelik girdi
            if not (a("ikinci") and D.ikinci.durum and D.ikinci.durum["ws"] is ws):
                return
            g = D.ikinci.durum["girdi"]
            a = lambda x: x == "uzaktan"   # aşağıdaki "uzaktan" denetimleri ikinci masaüstü için geçerli sayılır
        if t == "pano" and a("pano"):
            D.pano.ayarla(m["v"]); D.yayin({"t": "pano", "v": D.pano.son}, haric=ws, modul="pano")
        elif t == "fare" and a("uzaktan"):
            g.hareket(m["dx"], m["dy"])
        elif t == "kaydir" and a("uzaktan"):
            g.kaydir(m.get("dx", 0), m.get("dy", 0))
        elif t == "tikla" and a("uzaktan"):
            g.tikla(m["d"], m.get("c", 1))
        elif t == "basili" and a("uzaktan"):
            g.basili(m["d"], m["b"])
        elif t == "mutlak" and a("uzaktan"):
            g.mutlak(m["x"], m["y"])
        elif t == "tusdurum" and a("uzaktan"):
            g.tus_durum(m["v"], m["b"])
        elif t == "gecis" and a("uzaktan") and not m.get("ek"):
            if m.get("d"):
                M.bildir("Fare ve klavye başka bilgisayardan kullanılıyor", "%s bilgisayarı kontrolü aldı. Dönmek için o bilgisayarda Ctrl+Alt+Esc." % str(m.get("ad", ad))[:40])
        elif t == "yaz" and a("uzaktan"):
            g.yaz(m["v"])
        elif t == "tus" and a("uzaktan"):
            g.tus(m["v"])
        elif t == "deck" and a("deck"):
            ok = M.deck_calistir(m.get("a"), m.get("v"))
            ws.gonder({"t": "deck_sonuc", "a": m.get("a"), "ok": ok, "ses": M.ses_durumu()})
        elif t == "bildirim" and a("bildirim"):
            M.bildir("%s: %s" % (ad, str(m.get("baslik", ""))[:60]), str(m.get("metin", ""))[:300])
        elif t == "birak" and a("birak"):
            v = str(m.get("v", "")).strip()[:4000]
            if v:
                k = {"id": int(time.time() * 1000), "ad": ad, "v": v, "z": int(time.time())}
                D.birak_ekle(k)
                D.yayin({"t": "birak", "k": k}, modul="birak")
                M.bildir("Bırak: " + ad, v[:200])
        elif t == "ses" and a("ses"):
            if m.get("d"):
                if D.ses.ekle(ws):
                    ws.gonder({"t": "ses_bilgi", "rate": M.Ses.RATE, "kanal": M.Ses.CH})
                else:
                    ws.gonder({"t": "ses_hata", "mesaj": "Bilgisayarda ses yakalama kullanılamıyor"})
            else:
                D.ses.cikar(ws)
        elif t == "mikrofon" and a("mikrofon"):
            if m.get("d"):
                hata_msg = D.mikrofon.ekle(ws)
                if hata_msg:
                    ws.gonder({"t": "mikrofon_hata", "mesaj": hata_msg})
                else:
                    ws.gonder({"t": "mikrofon_bilgi", "rate": M.Mikrofon.RATE})
                    M.bildir("Telefon mikrofonu açık", "%s mikrofonu “Kök-Telefon-Mikrofonu” olarak kullanılabilir" % ad)
            else:
                D.mikrofon.cikar(ws)
        elif t == "kamera" and a("kamera"):
            if m.get("d"):
                if D.kamera.ac(ws):
                    ws.gonder({"t": "kamera_bilgi"})
                    M.bildir("Telefon kamerası açık", "%s kamerası gönderiliyor. Görmek için Kök Bağlan › Telefon kamerası" % ad)
                else:
                    ws.gonder({"t": "kamera_hata", "mesaj": "Başka bir cihaz kamerayı kullanıyor"})
            else:
                D.kamera.kapat(ws)
        elif t == "ikinci" and D.ayar.modul("ikinci"):
            if m.get("d"):
                hata_msg = D.ikinci.ac(ws, m.get("w", 1280), m.get("h", 720))
                if hata_msg:
                    ws.gonder({"t": "ikinci_hata", "mesaj": hata_msg})
                else:
                    d = D.ikinci.durum
                    ws.gonder({"t": "ikinci_bilgi", "w": d["w"], "h": d["h"], "uygulamalar": D.ikinci.mevcut_uygulamalar()})
                    M.bildir("İkinci masaüstü açık", "%s için %dx%d sanal ekran" % (ad, d["w"], d["h"]))
            else:
                D.ikinci.kapat(ws)
        elif t == "ikinci_uygulama" and D.ayar.modul("ikinci") and D.ikinci.durum and D.ikinci.durum["ws"] is ws:
            if not D.ikinci.uygulama(str(m.get("a", ""))):
                ws.gonder({"t": "ikinci_hata", "mesaj": "Uygulama başlatılamadı (kurulu mu?)"})
        elif t == "ping":
            ws.gonder({"t": "pong"})


class Sunucu(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 64
    allow_reuse_address = True

    def handle_error(self, request, client_address):
        e = sys.exc_info()[1]
        if not isinstance(e, (ssl.SSLError, ConnectionError, TimeoutError, OSError)):
            hata.kaydet("sunucu", "işlenmeyen hata: %r" % e, e)


# ───────────────────────── Denetim soketi (arayüz ve komut satırı için) ─────────────────────────
def komut(k):
    c = k.get("komut")
    if c == "durum":
        return D.ozet()
    if c == "yeni_kod":
        D.eslesme.yeni(); return D.ozet()
    if c == "modul":
        D.ayar.modul_ayarla(k["ad"], k["deger"])
        if k["ad"] == "ses" and not k["deger"]:
            D.ses.hepsini_durdur()
        if k["ad"] == "mikrofon" and not k["deger"]:
            D.mikrofon.cikar(D.mikrofon.ws)
        if k["ad"] == "kamera" and not k["deger"]:
            D.kamera.kapat(D.kamera.ws)
        if k["ad"] == "ikinci" and not k["deger"]:
            D.ikinci.kapat()
        D.yayin({"t": "moduller", "moduller": D.ayar.v["moduller"]})
        return D.ozet()
    if c == "ayar":
        D.ayar.ayarla(k["anahtar"], k["deger"]); return D.ozet()
    if c == "cihaz_sil":
        D.cihaz_kopar(k["id"]); D.cihazlar.sil(k["id"]); return D.ozet()
    if c == "hepsini_sil":
        for x in D.cihazlar.liste():
            D.cihaz_kopar(x["id"])
        D.cihazlar.hepsini_sil(); return D.ozet()
    if c == "gonder":  # masaüstünden telefona dosya
        yol = os.path.realpath(k["yol"])
        if not os.path.isfile(yol):
            return {"hata": "dosya yok"}
        hedef = M.benzersiz(ayar.PAYLAS, os.path.basename(yol))
        shutil.copy2(yol, hedef)
        return {"ok": True, "ad": os.path.basename(hedef)}
    if c == "birak":
        v = str(k.get("v", "")).strip()[:4000]
        if v:
            z = {"id": int(time.time() * 1000), "ad": D.ayar.v["ad"], "v": v, "z": int(time.time())}
            D.birak_ekle(z); D.yayin({"t": "birak", "k": z}, modul="birak")
        return {"ok": True}
    if c == "esler_yenile":
        D.gecis.yukle(); return D.ozet()
    if c == "gecis_geri":
        D.gecis.geri(); return {"ok": True}
    if c == "kamera_url":
        t = D.kamera.jeton()
        p = D.ayar.v["port"]
        return {"url": "https://localhost:%d/kamera.jpg?t=%s" % (p, t), "mjpg": "https://localhost:%d/kamera.mjpg?t=%s" % (p, t),
                "ca": D.ca, "aktif": D.kamera.aktif(), "modul": D.ayar.modul("kamera")}
    if c == "durdur":
        threading.Timer(0.3, lambda: os.kill(os.getpid(), signal.SIGTERM)).start()
        return {"ok": True}
    return {"hata": "bilinmeyen komut"}


class SoketIsleyici(socketserver.StreamRequestHandler):
    def handle(self):
        try:
            k = json.loads(self.rfile.readline(65536))
            try:
                c = komut(k)
            except Exception as e:
                c = {"hata": str(e)}
            self.wfile.write((json.dumps(c, ensure_ascii=False) + "\n").encode())
        except Exception:
            pass


def soket_dinle():
    try:
        os.remove(ayar.SOKET)
    except OSError:
        pass
    s = socketserver.ThreadingUnixStreamServer(ayar.SOKET, SoketIsleyici)
    os.chmod(ayar.SOKET, 0o600)
    s.daemon_threads = True
    threading.Thread(target=s.serve_forever, daemon=True).start()


# ───────────────────────── Arka plan işleri ─────────────────────────
def dosya_izle():
    son = M.dosya_imzasi()
    while True:
        time.sleep(2)
        if D.ayar.modul("dosya") and D.istemciler:
            y = M.dosya_imzasi()
            if y != son:
                son = y
                D.yayin({"t": "dosya"}, modul="dosya")


def usb_izle():
    uyarilan = set()
    while True:
        time.sleep(4)
        if not (D.ayar.modul("usb") and M.var("adb")):
            continue
        port, simdiki = D.ayar.v["port"], M.adb_cihazlari()
        for seri, durum in simdiki.items():
            if durum == "device" and seri not in D.usb_bagli:
                if M.usb_baglan(seri, port):
                    D.usb_bagli.add(seri)
                    M.bildir("Telefon USB ile bağlandı", "Telefonda tarayıcıda https://localhost:%d adresini açın." % port)
            elif durum == "unauthorized" and seri not in uyarilan:
                uyarilan.add(seri)
                M.bildir("Telefonda izin gerekli", "Telefon ekranındaki “USB hata ayıklamaya izin ver” sorusunu onaylayın.")
        D.usb_bagli &= {s for s, d in simdiki.items() if d == "device"}


def mdns_yayinla():
    try:
        from zeroconf import Zeroconf, ServiceInfo
    except Exception:
        hata.kaydet("mdns", "python3-zeroconf yok: kok.local yayınlanmayacak, IP adresi kullanın", None, "UYARI")
        return
    zc, kayit, onceki = Zeroconf(), None, None
    while True:
        ipler = ayar.yerel_ipler()
        if ipler and ipler != onceki:
            try:
                if kayit:
                    zc.unregister_service(kayit)
                ad = D.ayar.v["ad"].replace(".", " ")
                kayit = ServiceInfo("_kokbaglan._tcp.local.", ad + "._kokbaglan._tcp.local.",
                                    addresses=[socket.inet_aton(i) for i in ipler], port=D.ayar.v["port"],
                                    properties={"surum": SURUM}, server=mdns_adi() + ".local.")
                zc.register_service(kayit, allow_name_change=True)
                onceki = ipler
            except Exception as e:
                hata.kaydet("mdns", "mDNS yayını başarısız: %s" % e, e, "UYARI")
        time.sleep(30)


def ping_dongusu():
    while True:
        time.sleep(25)
        with D.kilit:
            liste = list(D.istemciler)
        for ws in liste:
            try:
                ws.ping()
            except Exception:
                D.cikar(ws)


def kod_yenile():
    while True:
        time.sleep(15)
        if D.eslesme.kalan() == 0:
            D.eslesme.yeni()


def calisiyor():
    """Başka bir kopya çalışıyor mu?"""
    try:
        s = socket.socket(socket.AF_UNIX)
        s.settimeout(2); s.connect(ayar.SOKET)
        s.sendall(b'{"komut":"durum"}\n'); s.recv(10)
        return True
    except OSError:
        return False


def calistir():
    global D
    if calisiyor():
        print("Kök Bağlan zaten çalışıyor.")
        return 0
    hata.kanca_kur()
    D = Durum()
    D.ikinci.kurtar()
    D.gecis = G.Gecis(lambda: D.ayar.modul("gecis"), D.pano)
    d = D.ayar
    adlar = {"kok.local", mdns_adi() + ".local", "localhost", socket.gethostname().split(".")[0] + ".local"}
    try:
        D.cert, anahtar, D.ca = guvenlik.sertifika_hazirla(adlar, [i for i in ayar.yerel_ipler() if guvenlik.ca_icinde(i)])
    except Exception as e:
        hata.kaydet("sertifika", "sertifika üretilemedi (openssl var mı?): %s" % e, e)
        raise
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    ctx.load_cert_chain(D.cert, anahtar)
    try:
        sunucu = Sunucu(("0.0.0.0", d.v["port"]), Istek)
    except OSError as e:
        hata.kaydet("sunucu", "port %d açılamadı (başka program kullanıyor olabilir): %s" % (d.v["port"], e), e)
        raise
    sunucu.socket = ctx.wrap_socket(sunucu.socket, server_side=True, do_handshake_on_connect=False)
    D.sunucu = sunucu
    soket_dinle()
    for f, a in ((D.pano.dongu, (lambda: d.modul("pano"), lambda: bool(D.istemciler))),
                 (M.bildirim_dinle, (lambda o: D.yayin(o, modul="bildirim"), lambda: d.modul("bildirim"))),
                 (dosya_izle, ()), (usb_izle, ()), (mdns_yayinla, ()), (ping_dongusu, ()), (kod_yenile, ())):
        threading.Thread(target=f, args=a, daemon=True).start()
    signal.signal(signal.SIGTERM, lambda *_: threading.Thread(target=sunucu.shutdown, daemon=True).start())
    print("Kök Bağlan %s çalışıyor: %s" % (SURUM, ", ".join(D.adresler())), flush=True)
    try:
        sunucu.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        try: D.mikrofon.temizle()
        except Exception: pass
        try: D.ikinci.kapat()
        except Exception: pass
        try: os.remove(ayar.SOKET)
        except OSError: pass
    return 0
