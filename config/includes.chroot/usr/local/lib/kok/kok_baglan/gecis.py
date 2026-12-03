# Kök Bağlan – Adım 6: bilgisayardan bilgisayara fare/klavye geçişi
# Bu bilgisayarın ekran kenarına gelen fare, eşleşmiş diğer Kök Bağlan bilgisayarına geçer (fare, düğmeler, kaydırma, klavye, pano).
import os, ssl, json, time, socket, select, base64, hashlib, secrets, threading, http.client, re
from . import ayar, hata, moduller as M
from .ws import WS

ESLER_YOL = os.path.join(ayar.CFG, "baglan-esler.json")
ESLER_DIZIN = os.path.join(ayar.CFG, "baglan", "esler")
KENARLAR = ("sag", "sol", "ust", "alt")
KENAR_AD = {"sag": "sağında", "sol": "solunda", "ust": "üstünde", "alt": "altında"}
GECIKME = 0.15      # kenarda bu kadar durunca geçer (yanlışlıkla geçişi önler)
KENAR_PAYI = 24     # karşı ekrana bu kadar piksel içeriden girilir; geri dönmek için bu kadar geri gitmek gerekir


def esler():
    return ayar._oku(ESLER_YOL, {})


def _yaz_esler(v):
    ayar._yaz(ESLER_YOL, v)


def parmak_pem(pem):
    der = ssl.PEM_cert_to_DER_cert(pem)
    h = hashlib.sha256(der).hexdigest().upper()
    return ":".join(h[i:i + 2] for i in range(0, 16, 2))


def _adres_ayir(adres):
    adres = adres.strip().replace("https://", "").rstrip("/")
    port = 8443
    if adres.count(":") == 1:
        adres, p = adres.split(":")
        port = int(p)
    if not re.match(r"^[A-Za-z0-9.\-]+$", adres):
        raise ValueError("adres geçersiz")
    return adres, port


def ca_getir(adres):
    """Karşı bilgisayarın yerel CA'sını indirir (ilk güven için) ve parmak izini döndürür."""
    adres, port = _adres_ayir(adres)
    c = http.client.HTTPSConnection(adres, port, context=ssl._create_unverified_context(), timeout=6)
    c.request("GET", "/kok-ca.crt")
    r = c.getresponse()
    pem = r.read().decode(errors="replace")
    if r.status != 200 or "BEGIN CERTIFICATE" not in pem:
        raise RuntimeError("karşıdan sertifika alınamadı (Kök Bağlan açık mı?)")
    return adres, port, pem, parmak_pem(pem)


def esle(adres, kod, kenar="sag", ad=None, onayli_parmak=None):
    """Eşleşme: karşıdaki 6 haneli kodla bir kez yapılır. Parmak izi kullanıcı tarafından karşılaştırılmış olmalıdır."""
    if kenar not in KENARLAR:
        raise ValueError("kenar: sag, sol, ust ya da alt")
    adres, port, pem, fp = ca_getir(adres)
    if onayli_parmak and onayli_parmak.replace(" ", "").upper() != fp.replace(":", "").upper() and onayli_parmak.upper() != fp:
        raise RuntimeError("parmak izi eşleşmedi (%s ≠ %s): araya biri girmiş olabilir" % (onayli_parmak, fp))
    eid = secrets.token_hex(4)
    os.makedirs(ESLER_DIZIN, mode=0o700, exist_ok=True)
    capath = os.path.join(ESLER_DIZIN, eid + ".pem")
    open(capath, "w").write(pem); os.chmod(capath, 0o600)
    try:
        ctx = ssl.create_default_context(cafile=capath)
        c = http.client.HTTPSConnection(adres, port, context=ctx, timeout=8)
        c.request("POST", "/api/eslestir", json.dumps({"kod": str(kod).strip(), "ad": (ad or ayar.Ayar().v["ad"])}))
        r = c.getresponse(); govde = r.read()
        if r.status != 200:
            raise RuntimeError(json.loads(govde or b"{}").get("hata", "eşleşme reddedildi (%d)" % r.status))
        m = re.search(r"kok_t=([A-Za-z0-9_\-]+)", r.getheader("Set-Cookie", ""))
        if not m:
            raise RuntimeError("karşıdan jeton alınamadı")
    except ssl.SSLCertVerificationError as e:
        os.remove(capath)
        raise RuntimeError("adres sertifikada yok (IP ya da kok-xxxx.local adını kullanın): %s" % e.verify_message)
    except Exception:
        try: os.remove(capath)
        except OSError: pass
        raise
    v = esler()
    v[eid] = {"id": eid, "ad": adres, "adres": adres, "port": port, "ca": capath, "jeton": m.group(1), "kenar": kenar,
              "parmak": fp, "tarih": int(time.time())}
    _yaz_esler(v)
    return eid, fp


def esle_sil(eid):
    v = esler()
    e = v.pop(eid, None)
    if e:
        try: os.remove(e["ca"])
        except OSError: pass
        _yaz_esler(v)
    return bool(e)


def _keysym_adlari():
    import Xlib.XK as XK
    for g in ("latin1", "latin2", "miscellany", "xf86", "keyboard"):
        try: XK.load_keysym_group(g)
        except Exception: pass
    m = {}
    for ad in sorted(dir(XK)):
        if ad.startswith("XK_"):
            v = getattr(XK, ad)
            if isinstance(v, int):
                m.setdefault(v, ad[3:])
    return m


class Es:
    """Eşleşmiş bir uzak bilgisayar: sürekli WSS bağlantısı tutar."""

    def __init__(self, cfg, gecis):
        self.cfg, self.g = cfg, gecis
        self.ws, self.bagli, self.boyut, self.durum = None, False, None, "bağlanıyor"
        self.uzaktan_acik = False
        self.etkin = False   # fare şu an bu bilgisayarda mı
        threading.Thread(target=self._dongu, daemon=True, name="gecis-" + cfg["id"]).start()

    def _baglan(self):
        c = self.cfg
        raw = socket.create_connection((c["adres"], c["port"]), 5)
        ctx = ssl.create_default_context(cafile=c["ca"])
        sk = ctx.wrap_socket(raw, server_hostname=c["adres"])
        key = base64.b64encode(os.urandom(16)).decode()
        sk.sendall(("GET /ws HTTP/1.1\r\nHost: %s:%d\r\nOrigin: https://%s:%d\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                    "Sec-WebSocket-Key: %s\r\nSec-WebSocket-Version: 13\r\nCookie: kok_t=%s\r\n\r\n"
                    % (c["adres"], c["port"], c["adres"], c["port"], key, c["jeton"])).encode())
        f = sk.makefile("rb")
        satir = f.readline().decode(errors="replace")
        if " 101 " not in satir:
            sk.close()
            raise PermissionError("jeton geçersiz (karşıda eşleşme kaldırılmış olabilir)" if " 401 " in satir else satir.strip())
        while f.readline().strip():
            pass
        sk.settimeout(None)
        sk.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
        return WS(sk, f, maskeli=True)

    def _dongu(self):
        bekle = 2
        while True:
            if not self.g.etkin():
                self.bagli, self.durum = False, "kapalı"
                time.sleep(1); continue
            try:
                ws = self._baglan()
                self.ws, self.bagli, bekle = ws, True, 2
                self.durum = "bağlı"
                try:
                    while True:
                        op, veri = ws.al()
                        if op == 1:
                            self._mesaj(json.loads(veri))
                finally:
                    self.bagli, self.ws, self.durum = False, None, "bağlantı koptu"
                    if self.etkin:
                        self.g.zorla_geri = True
            except PermissionError as e:
                self.durum = "eşleşme geçersiz"
                hata.kaydet("gecis", "%s: %s" % (self.cfg["ad"], e))
                time.sleep(30)
            except (OSError, EOFError, ValueError, ssl.SSLError) as e:
                self.durum = "ulaşılamıyor"
                if not isinstance(e, (ConnectionError, TimeoutError, EOFError)):
                    hata.kaydet("gecis", "%s bağlantı hatası: %s" % (self.cfg["ad"], e), None, "UYARI")
                time.sleep(bekle); bekle = min(bekle * 2, 30)

    def _mesaj(self, m):
        t = m.get("t")
        if t == "merhaba":
            self.uzaktan_acik = bool(m.get("moduller", {}).get("uzaktan"))
            self.boyut = m.get("boyut")
            if not self.uzaktan_acik:
                self.durum = "karşıda Uzaktan kumanda kapalı"
        elif t == "moduller":
            self.uzaktan_acik = bool(m.get("moduller", {}).get("uzaktan"))
            self.durum = "bağlı" if self.uzaktan_acik else "karşıda Uzaktan kumanda kapalı"
            if not self.uzaktan_acik and self.etkin:
                self.g.zorla_geri = True
        elif t == "pano" and self.g.pano is not None:
            self.g.pano.ayarla(m.get("v", ""))   # karşının panosu bu bilgisayara da gelir

    def hazir(self):
        return self.bagli and self.uzaktan_acik and self.boyut

    def gonder(self, o):
        try:
            self.ws.gonder(o)
            return True
        except Exception:
            return False


class Gecis:
    def __init__(self, etkin_mi, pano=None):
        self.etkin, self.pano = etkin_mi, pano
        self.zorla_geri = False
        self.aktif = None     # şu an fareyi alan Es
        self.eslar = {}
        self.son_yenileme = 0
        self.yukle()
        threading.Thread(target=self._izle, daemon=True, name="gecis-izleyici").start()

    def yukle(self):
        v = esler()
        for eid in list(self.eslar):
            if eid not in v:
                self.eslar.pop(eid)
        for eid, c in v.items():
            if eid not in self.eslar:
                self.eslar[eid] = Es(c, self)
            else:
                self.eslar[eid].cfg = c

    def ozet(self):
        return [{"id": e.cfg["id"], "ad": e.cfg["ad"], "adres": "%s:%d" % (e.cfg["adres"], e.cfg["port"]), "kenar": e.cfg["kenar"],
                 "durum": e.durum, "hazir": bool(e.hazir()), "aktif": e.etkin, "parmak": e.cfg.get("parmak", "")}
                for e in self.eslar.values()]

    # ── yerel girdiyi yakalayıp karşıya gönderme ──
    def _izle(self):
        try:
            from Xlib import X, display
        except Exception as e:
            hata.kaydet("gecis", "python3-xlib yok: geçiş çalışmaz (%s)" % e, None, "UYARI")
            return
        d = None
        sayac, onceki = 0, None
        while True:
            try:
                if not self.etkin() or not any(e.hazir() for e in self.eslar.values()):
                    time.sleep(0.4); sayac = 0; continue
                if d is None:
                    d = display.Display()
                    self.adlar = _keysym_adlari()
                root = d.screen().root
                W, H = d.screen().width_in_pixels, d.screen().height_in_pixels
                p = root.query_pointer()
                es = self._kenar_es(p.root_x, p.root_y, W, H) if not (p.mask & (X.Button1Mask | X.Button2Mask | X.Button3Mask)) else None
                if es and es is onceki:
                    sayac += 1
                else:
                    sayac = 1 if es else 0
                onceki = es
                if es and sayac * 0.015 >= GECIKME:
                    self._uzak_mod(d, root, es, p.root_x, p.root_y, W, H)
                    sayac, onceki = 0, None
                    time.sleep(0.3)
                time.sleep(0.015)
            except Exception as e:
                hata.kaydet("gecis", "geçiş izleyicisi hatası: %s" % e, e)
                d = None
                time.sleep(2)

    def _kenar_es(self, x, y, W, H):
        for e in self.eslar.values():
            if not e.hazir():
                continue
            k = e.cfg["kenar"]
            if (k == "sag" and x >= W - 1) or (k == "sol" and x <= 0) or (k == "ust" and y <= 0) or (k == "alt" and y >= H - 1):
                return e
        return None

    def _uzak_mod(self, d, root, es, x, y, W, H):
        from Xlib import X
        rW, rH = es.boyut
        k = es.cfg["kenar"]
        # karşı ekranda giriş konumu (karşı kenardan KENAR_PAYI içeride, dik eksende oransal)
        if k == "sag":   vx, vy = KENAR_PAYI, y * rH / H
        elif k == "sol": vx, vy = rW - 1 - KENAR_PAYI, y * rH / H
        elif k == "ust": vx, vy = x * rW / W, rH - 1 - KENAR_PAYI
        else:            vx, vy = x * rW / W, KENAR_PAYI
        # boş imleç
        pm = d.screen().root.create_pixmap(1, 1, 1)
        bos = pm.create_cursor(pm, (0, 0, 0), (0, 0, 0), 0, 0)
        mask = X.PointerMotionMask | X.ButtonPressMask | X.ButtonReleaseMask
        if root.grab_pointer(False, mask, X.GrabModeAsync, X.GrabModeAsync, X.NONE, bos, X.CurrentTime) != X.GrabSuccess:
            return   # başka bir uygulama (menü vb.) fareyi tutuyor
        if root.grab_keyboard(False, X.GrabModeAsync, X.GrabModeAsync, X.CurrentTime) != X.GrabSuccess:
            d.ungrab_pointer(X.CurrentTime); d.sync(); return
        cx, cy = W // 2, H // 2
        root.warp_pointer(cx, cy); d.sync()
        es.etkin, self.aktif, self.zorla_geri = True, es, False
        es.gonder({"t": "gecis", "d": True, "ad": ayar.Ayar().v["ad"]})
        if self.pano is not None:
            try:
                v = self.pano.oku()
                if v:
                    es.gonder({"t": "pano", "v": v})
            except Exception:
                pass
        es.gonder({"t": "mutlak", "x": vx / max(rW - 1, 1), "y": vy / max(rH - 1, 1)})
        basili_tus, basili_dugme = set(), set()
        acil = False
        try:
            while es.etkin and not self.zorla_geri and es.bagli and self.etkin():
                ndx = ndy = 0
                while d.pending_events():
                    e = d.next_event()
                    if e.type == X.MotionNotify:
                        ndx += e.root_x - cx; ndy += e.root_y - cy
                    elif e.type in (X.ButtonPress, X.ButtonRelease):
                        b, asagi = e.detail, e.type == X.ButtonPress
                        if b in (1, 2, 3):
                            ad = {1: "sol", 2: "orta", 3: "sag"}[b]
                            (basili_dugme.add if asagi else basili_dugme.discard)(ad)
                            es.gonder({"t": "basili", "d": ad, "b": asagi})
                        elif asagi and b in (4, 5):
                            es.gonder({"t": "kaydir", "dy": -1 if b == 4 else 1})
                        elif asagi and b in (6, 7):
                            es.gonder({"t": "kaydir", "dx": -1 if b == 6 else 1})
                    elif e.type in (X.KeyPress, X.KeyRelease):
                        sym = d.keycode_to_keysym(e.detail, 0)
                        ad = self.adlar.get(sym)
                        if e.type == X.KeyPress and ad == "Escape" and e.state & X.ControlMask and e.state & X.Mod1Mask:
                            acil = True; break   # Ctrl+Alt+Esc: acil dönüş
                        if ad:
                            asagi = e.type == X.KeyPress
                            (basili_tus.add if asagi else basili_tus.discard)(ad)
                            es.gonder({"t": "tusdurum", "v": ad, "b": asagi})
                if acil:
                    break
                if ndx or ndy:
                    es.gonder({"t": "fare", "dx": int(ndx), "dy": int(ndy)})
                    vx = max(-200, min(rW + 200, vx + ndx)); vy = max(-200, min(rH + 200, vy + ndy))
                    root.warp_pointer(cx, cy); d.sync()
                    if (k == "sag" and vx < 0) or (k == "sol" and vx > rW - 1) or (k == "ust" and vy > rH - 1) or (k == "alt" and vy < 0):
                        break   # karşı ekranın giriş kenarından geri çıkıldı
                else:
                    select.select([d.fileno()], [], [], 0.05)
        finally:
            for t in list(basili_tus):
                es.gonder({"t": "tusdurum", "v": t, "b": False})
            for b in list(basili_dugme):
                es.gonder({"t": "basili", "d": b, "b": False})
            es.gonder({"t": "gecis", "d": False})
            d.ungrab_keyboard(X.CurrentTime); d.ungrab_pointer(X.CurrentTime)
            # yerel imleci, çıkılan kenarın hemen içine bırak
            ry = min(max(vy * H / rH, 2), H - 3); rx = min(max(vx * W / rW, 2), W - 3)
            if k == "sag":   root.warp_pointer(W - 4, int(ry))
            elif k == "sol": root.warp_pointer(3, int(ry))
            elif k == "ust": root.warp_pointer(int(rx), 3)
            else:            root.warp_pointer(int(rx), H - 4)
            d.sync()
            es.etkin, self.aktif, self.zorla_geri = False, None, False

    def geri(self):
        self.zorla_geri = True
