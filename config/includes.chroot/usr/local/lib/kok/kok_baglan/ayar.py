# Kök Bağlan – ayarlar, eşleşmiş cihaz kaydı, yollar
import os, json, time, threading, hashlib, secrets, socket, subprocess, re

HOME = os.path.expanduser("~")
CFG = os.path.join(os.environ.get("XDG_CONFIG_HOME", HOME + "/.config"), "kok")
DURUM = os.path.join(os.environ.get("XDG_STATE_HOME", HOME + "/.local/state"), "kok")
VERI = os.path.join(os.environ.get("XDG_DATA_HOME", HOME + "/.local/share"), "kok")
KLASOR = os.path.join(HOME, "Kök Bağlan")
GELEN = os.path.join(KLASOR, "Gelen")
PAYLAS = os.path.join(KLASOR, "Paylaş")
WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web")
RUNTIME = os.environ.get("XDG_RUNTIME_DIR") or DURUM
SOKET = os.path.join(RUNTIME, "kok-baglan.sock")

for d in (CFG, DURUM, VERI, GELEN, PAYLAS):
    os.makedirs(d, exist_ok=True)
os.chmod(CFG, 0o700)

MODULLER = ("pano", "dosya", "bildirim", "birak", "deck", "uzaktan", "ekran", "usb", "ses", "mikrofon", "kamera", "ikinci", "gecis")
# Güvenlik açısından hassas olanlar (uzaktan, ekran) varsayılan KAPALI
VARSAYILAN = {
    "acik": False,
    "port": 8443,
    "ad": socket.gethostname(),
    "maks_dosya_mb": 8192,
    "moduller": {"pano": True, "dosya": True, "bildirim": True, "birak": True,
                 "deck": True, "uzaktan": False, "ekran": False, "usb": True, "ses": False, "mikrofon": False, "kamera": False, "ikinci": False, "gecis": False},
}


def _yaz(yol, veri):
    gecici = yol + ".tmp"
    with open(gecici, "w", encoding="utf-8") as f:
        json.dump(veri, f, ensure_ascii=False, indent=1)
    os.chmod(gecici, 0o600)
    os.replace(gecici, yol)


def _oku(yol, varsayilan):
    try:
        with open(yol, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return varsayilan


class Ayar:
    def __init__(self):
        self.yol = os.path.join(CFG, "baglan.json")
        self.kilit = threading.RLock()
        k = _oku(self.yol, {})
        self.v = json.loads(json.dumps(VARSAYILAN))
        for a, b in k.items():
            if a == "moduller" and isinstance(b, dict):
                self.v["moduller"].update({m: bool(x) for m, x in b.items() if m in MODULLER})
            elif a in self.v and a != "moduller":
                self.v[a] = b

    def kaydet(self):
        with self.kilit:
            _yaz(self.yol, self.v)

    def modul(self, ad):
        return bool(self.v["moduller"].get(ad))

    def modul_ayarla(self, ad, deger):
        if ad not in MODULLER:
            raise ValueError("bilinmeyen modül")
        with self.kilit:
            self.v["moduller"][ad] = bool(deger)
            self.kaydet()

    def ayarla(self, anahtar, deger):
        if anahtar == "port":
            deger = int(deger)
            if not 1024 <= deger <= 65535:
                raise ValueError("port 1024-65535 olmalı")
        elif anahtar == "ad":
            deger = re.sub(r"[\x00-\x1f]", "", str(deger)).strip()[:40] or socket.gethostname()
        elif anahtar == "acik":
            deger = bool(deger)
        elif anahtar == "maks_dosya_mb":
            deger = max(1, min(int(deger), 1048576))
        else:
            raise ValueError("bilinmeyen ayar")
        with self.kilit:
            self.v[anahtar] = deger
            self.kaydet()


def _ozet(token):
    return hashlib.sha256(token.encode()).hexdigest()


class Cihazlar:
    """Eşleşmiş cihazlar. Jetonun kendisi saklanmaz, yalnızca SHA-256 özeti saklanır."""

    def __init__(self):
        self.yol = os.path.join(CFG, "baglan-cihazlar.json")
        self.kilit = threading.RLock()
        self.v = _oku(self.yol, {})

    def ekle(self, ad, ip):
        ad = re.sub(r"[\x00-\x1f<>]", "", str(ad)).strip()[:40] or "Cihaz"
        token = secrets.token_urlsafe(32)
        cid = secrets.token_hex(4)
        with self.kilit:
            self.v[cid] = {"ad": ad, "ozet": _ozet(token), "tarih": int(time.time()),
                           "son": int(time.time()), "ip": ip}
            _yaz(self.yol, self.v)
        return cid, token

    def dogrula(self, token):
        if not token:
            return None
        o = _ozet(token)
        with self.kilit:
            for cid, d in self.v.items():
                if secrets.compare_digest(d["ozet"], o):
                    return cid
        return None

    def gor(self, cid, ip):
        with self.kilit:
            d = self.v.get(cid)
            if d and time.time() - d.get("son", 0) > 60:
                d["son"] = int(time.time()); d["ip"] = ip
                _yaz(self.yol, self.v)

    def sil(self, cid):
        with self.kilit:
            if self.v.pop(cid, None) is not None:
                _yaz(self.yol, self.v)
                return True
        return False

    def hepsini_sil(self):
        with self.kilit:
            self.v = {}
            _yaz(self.yol, self.v)

    def liste(self):
        with self.kilit:
            return [{"id": c, "ad": d["ad"], "tarih": d["tarih"], "son": d.get("son", 0), "ip": d.get("ip", "")}
                    for c, d in self.v.items()]

    def ad(self, cid):
        return self.v.get(cid, {}).get("ad", "Cihaz")


def yerel_ipler():
    """Bu bilgisayarın IPv4 adresleri (loopback hariç)."""
    ipler = []
    try:
        cikti = subprocess.run(["ip", "-4", "-o", "addr", "show", "scope", "global"],
                               capture_output=True, text=True, timeout=3).stdout
        ipler = re.findall(r"inet (\d+\.\d+\.\d+\.\d+)/", cikti)
    except Exception:
        pass
    if not ipler:
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("10.255.255.255", 1))
            ipler = [s.getsockname()[0]]
            s.close()
        except Exception:
            pass
    return ipler
