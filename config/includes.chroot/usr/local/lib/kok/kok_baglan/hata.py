# Kök Bağlan – hata günlüğü: her hata hangi ADIMA ve modüle ait olduğuyla kaydedilir
import os, json, time, threading, traceback, sys, subprocess
from . import ayar

YOL = os.path.join(ayar.DURUM, "baglan-hatalar.jsonl")
# Modül → Kök Bağlan adımı (1 = temel, 2 = güven ve resim, 3 = ses/PWA/rapor, 4 = mikrofon ve kamera, 5 = ikinci masaüstü, 6 = bilgisayardan bilgisayara geçiş)
ADIM = {"cekirdek": 1, "sunucu": 1, "eslesme": 1, "pano": 1, "dosya": 1, "bildirim": 1, "birak": 1, "deck": 1,
        "uzaktan": 1, "ekran": 1, "usb": 1, "arayuz": 1, "mdns": 1,
        "sertifika": 2, "ca": 2, "pano_resim": 2,
        "ses": 3, "pwa": 3, "rapor": 3,
        "mikrofon": 4, "kamera": 4,
        "ikinci": 5, "gecis": 6}
ADIM_AD = {1: "Adım 1 – Temel (eşleşme, pano, dosya, bildirim, kumanda, ekran, USB)",
           2: "Adım 2 – Güven ve resim panosu (yerel CA, sertifika, resim)",
           3: "Adım 3 – Ses, uygulama kabuğu (PWA), hata raporu",
           4: "Adım 4 – Telefon mikrofonu ve kamerası (bilgisayara)",
           5: "Adım 5 – İkinci masaüstü (sanal ekran)",
           6: "Adım 6 – Bilgisayardan bilgisayara fare/klavye geçişi"}
_kilit = threading.Lock()
_son = {}            # (modül, mesaj) -> zaman  (tekrarları sınırlamak için)
_bildirim_son = {}   # modül -> zaman


def _bildir(modul, adim):
    """Aynı modül için en fazla 10 dakikada bir masaüstü bildirimi."""
    simdi = time.time()
    if simdi - _bildirim_son.get(modul, 0) < 600:
        return
    _bildirim_son[modul] = simdi
    try:
        subprocess.Popen(["notify-send", "-a", "Kök Bağlan", "-i", "dialog-warning",
                          "Kök Bağlan bir sorunla karşılaştı",
                          "Adım %d · %s. Ayrıntı için Kök Bağlan › Hata raporu oluştur." % (adim, modul)],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass


def kaydet(modul, mesaj, istisna=None, seviye="HATA"):
    """Hatayı günlüğe yazar. Aynı hata 60 sn içinde tekrarlanırsa yeniden yazılmaz."""
    adim = ADIM.get(modul, 1)
    mesaj = str(mesaj)[:300]
    anahtar = (modul, mesaj)
    simdi = time.time()
    with _kilit:
        if simdi - _son.get(anahtar, 0) < 60:
            return
        _son[anahtar] = simdi
        kayit = {"z": int(simdi), "adim": adim, "modul": modul, "seviye": seviye, "mesaj": mesaj}
        if istisna is not None:
            kayit["ayrinti"] = "".join(traceback.format_exception(type(istisna), istisna, istisna.__traceback__))[-1500:]
        try:
            with open(YOL, "a", encoding="utf-8") as f:
                f.write(json.dumps(kayit, ensure_ascii=False) + "\n")
            with open(os.path.join(ayar.DURUM, "baglan-adim-%d.log" % adim), "a", encoding="utf-8") as g:
                g.write("%s [%s] %s: %s\n" % (time.strftime("%F %T", time.localtime(simdi)), seviye, modul, mesaj))
            if os.path.getsize(YOL) > 512 * 1024:
                with open(YOL, encoding="utf-8") as f:
                    satirlar = f.readlines()[-300:]
                with open(YOL, "w", encoding="utf-8") as f:
                    f.writelines(satirlar)
        except OSError:
            pass
    print("[KOK-HATA:BAGLAN-A%d:%s] %s" % (adim, modul, mesaj), file=sys.stderr, flush=True)
    if seviye == "HATA":
        _bildir(modul, adim)


def son(n=50, saat=None):
    try:
        with open(YOL, encoding="utf-8") as f:
            s = [json.loads(x) for x in f.readlines()[-500:] if x.strip()]
    except (OSError, ValueError):
        return []
    if saat:
        s = [x for x in s if x["z"] >= time.time() - saat * 3600]
    return s[-n:]


def adim_sayilari(saat=24):
    c = {1: 0, 2: 0, 3: 0, 4: 0, 5: 0, 6: 0}
    for x in son(500, saat):
        if x.get("seviye") == "HATA":
            c[x["adim"]] = c.get(x["adim"], 0) + 1
    return c


def kanca_kur():
    """Yakalanmamış istisnaları (ana ve arka plan iş parçacıkları) günlüğe yaz."""
    def ana(tip, deger, tb):
        kaydet("cekirdek", "Yakalanmamış hata: %s" % deger, deger)
        sys.__excepthook__(tip, deger, tb)

    def parca(a):
        kaydet("cekirdek", "Arka plan hatası (%s): %s" % (a.thread.name if a.thread else "?", a.exc_value), a.exc_value)

    sys.excepthook = ana
    threading.excepthook = parca
