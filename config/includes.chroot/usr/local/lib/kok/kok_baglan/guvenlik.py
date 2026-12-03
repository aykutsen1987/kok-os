# Kök Bağlan – güvenlik: yerel ağ denetimi, otomatik sertifika, eşleşme kodu ve deneme kilidi
import ipaddress, os, secrets, subprocess, time, threading, hashlib, ssl
from . import ayar

CGNAT = ipaddress.ip_network("100.64.0.0/10")  # Tailscale vb.


CA_AGLARI = [ipaddress.ip_network(n) for n in ("127.0.0.0/8", "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16",
                                               "100.64.0.0/10", "169.254.0.0/16")]


def ca_icinde(ip):
    """Yerel CA'nın ad kısıtı bu adresi kapsıyor mu? (sertifikaya yalnızca bunlar yazılır)"""
    try:
        a = ipaddress.ip_address(ip)
        return any(a in n for n in CA_AGLARI)
    except ValueError:
        return False


def ozel_ip(ip):
    """Yalnızca yerel ağdan, USB'den (loopback) ve Tailscale'den gelen bağlantılara izin verilir."""
    try:
        a = ipaddress.ip_address(ip)
        if getattr(a, "ipv4_mapped", None):
            a = a.ipv4_mapped
        return a.is_loopback or a.is_private or a.is_link_local or a in CGNAT
    except ValueError:
        return False


def _openssl(*a):
    subprocess.run(["openssl", *a], check=True, capture_output=True)


def sertifika_hazirla(adlar, ipler):
    """Yerel CA (yalnızca yerel adreslerle sınırlı) + onun imzaladığı sunucu sertifikası.
    CA bir kez telefona yüklenirse tarayıcı uyarısı kalkar. Döndürür: (sertifika, anahtar, ca_yolu)."""
    d = os.path.join(ayar.CFG, "baglan")
    os.makedirs(d, mode=0o700, exist_ok=True)
    p = lambda x: os.path.join(d, x)
    # 1) CA (10 yıl). Ad kısıtı: yalnızca .local, localhost ve özel IP aralıkları için sertifika imzalayabilir.
    if not (os.path.exists(p("ca.pem")) and os.path.exists(p("ca.key"))):
        open(p("ca.cnf"), "w").write(
            "[req]\ndistinguished_name=dn\nprompt=no\nx509_extensions=ca\n[dn]\nCN=Kok Baglan Yerel CA (%s)\n"
            "[ca]\nbasicConstraints=critical,CA:TRUE,pathlen:0\nkeyUsage=critical,keyCertSign,cRLSign\n"
            "subjectKeyIdentifier=hash\nnameConstraints=critical,@nc\n[nc]\n"
            "permitted;DNS.1=.local\npermitted;DNS.2=localhost\n"
            "permitted;IP.1=127.0.0.0/255.0.0.0\npermitted;IP.2=10.0.0.0/255.0.0.0\n"
            "permitted;IP.3=172.16.0.0/255.240.0.0\npermitted;IP.4=192.168.0.0/255.255.0.0\n"
            "permitted;IP.5=100.64.0.0/255.192.0.0\npermitted;IP.6=169.254.0.0/255.255.0.0\n" % os.uname().nodename)
        _openssl("req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1", "-nodes",
                 "-days", "3650", "-config", p("ca.cnf"), "-keyout", p("ca.key"), "-out", p("ca.pem"))
        os.chmod(p("ca.key"), 0o600)
        for eski in ("cert.pem", "adlar.txt"):
            try: os.remove(p(eski))
            except OSError: pass
    # 2) Sunucu sertifikası (825 gün). Adresler değişirse ya da 30 günden az kaldıysa yenilenir.
    san = sorted(set(["DNS:" + a for a in adlar if a == "localhost" or a.endswith(".local")] + ["IP:127.0.0.1"] + ["IP:" + i for i in ipler]))
    imza = ",".join(san)
    try:
        eski = open(p("adlar.txt")).read()
    except OSError:
        eski = ""
    bitiyor = subprocess.run(["openssl", "x509", "-checkend", "2592000", "-noout", "-in", p("cert.pem")],
                             capture_output=True).returncode != 0 if os.path.exists(p("cert.pem")) else True
    if bitiyor or eski != imza or not os.path.exists(p("key.pem")):
        open(p("ext.cnf"), "w").write("subjectAltName=%s\nextendedKeyUsage=serverAuth\nbasicConstraints=CA:FALSE\n"
                                     "keyUsage=digitalSignature\n" % imza)
        _openssl("req", "-new", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1", "-nodes",
                 "-subj", "/CN=Kok Baglan", "-keyout", p("key.pem"), "-out", p("cert.csr"))
        _openssl("x509", "-req", "-in", p("cert.csr"), "-CA", p("ca.pem"), "-CAkey", p("ca.key"),
                 "-CAcreateserial", "-days", "825", "-sha256", "-extfile", p("ext.cnf"), "-out", p("cert.pem"))
        os.chmod(p("key.pem"), 0o600)
        open(p("adlar.txt"), "w").write(imza)
    return p("cert.pem"), p("key.pem"), p("ca.pem")


def parmak(cert_yolu):
    try:
        der = ssl.PEM_cert_to_DER_cert(open(cert_yolu).read())
        h = hashlib.sha256(der).hexdigest().upper()
        return ":".join(h[i:i + 2] for i in range(0, 16, 2))
    except Exception:
        return ""


class Eslesme:
    GECERLILIK = 600          # kod 10 dakika geçerli
    DENEME = 5                # 5 yanlış denemede
    KILIT = 600               # 10 dakika engel

    def __init__(self):
        self.kilit = threading.Lock()
        self.hatalar = {}
        self.yeni()

    def yeni(self):
        with self.kilit:
            self.kod = "%06d" % secrets.randbelow(1000000)
            self.zaman = time.time()
        return self.kod

    def kalan(self):
        return max(0, int(self.GECERLILIK - (time.time() - self.zaman)))

    def dene(self, ip, kod):
        """(basarili, mesaj) döndürür."""
        simdi = time.time()
        with self.kilit:
            sayi, ilk, engel = self.hatalar.get(ip, (0, simdi, 0))
            if engel > simdi:
                return False, "Çok fazla yanlış deneme. %d dk sonra tekrar deneyin." % (int(engel - simdi) // 60 + 1)
            if simdi - self.zaman > self.GECERLILIK:
                return False, "Kodun süresi doldu. Bilgisayardaki Kök Bağlan penceresinden yeni kod alın."
            if secrets.compare_digest(str(kod).strip(), self.kod):
                self.hatalar.pop(ip, None)
                return True, ""
            sayi += 1
            engel = simdi + self.KILIT if sayi >= self.DENEME else 0
            self.hatalar[ip] = (0 if engel else sayi, simdi, engel)
            return False, "Kod yanlış." if not engel else "Çok fazla yanlış deneme. 10 dk bekleyin."
