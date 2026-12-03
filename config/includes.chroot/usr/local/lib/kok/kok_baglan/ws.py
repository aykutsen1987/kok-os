# Kök Bağlan – küçük WebSocket uygulaması (yalnızca standart kütüphane)
import base64, hashlib, struct, threading, json, os

GUID = b"258EAFA5-E914-47DA-95CA-C5AB0DC85B11"


def kabul(anahtar):
    return base64.b64encode(hashlib.sha1(anahtar.encode() + GUID).digest()).decode()


class WS:
    MAKS = 1 << 20  # 1 MB

    def __init__(self, sock, rfile, maskeli=False):
        self.sock, self.rf, self.maskeli = sock, rfile, maskeli   # istemci tarafı çerçeveleri maskelemek zorundadır
        self.kilit = threading.Lock()
        self.acik = True

    def _oku(self, n):
        b = self.rf.read(n)
        if b is None or len(b) < n:
            raise EOFError
        return b

    def al(self):
        """Bir mesaj okur: (1=metin | 2=ikili, veri). Bağlantı kapanırsa EOFError."""
        veri, op0 = b"", None
        while True:
            b1, b2 = self._oku(2)
            fin, op, maske, n = b1 & 0x80, b1 & 0x0F, b2 & 0x80, b2 & 0x7F
            if n == 126:
                n = struct.unpack(">H", self._oku(2))[0]
            elif n == 127:
                n = struct.unpack(">Q", self._oku(8))[0]
            if n > self.MAKS:
                raise ValueError("mesaj çok büyük")
            m = self._oku(4) if maske else None
            p = self._oku(n) if n else b""
            if m and n:
                x = int.from_bytes(p, "big") ^ int.from_bytes((m * (n // 4 + 1))[:n], "big")
                p = x.to_bytes(n, "big")
            if op == 8:
                raise EOFError
            if op == 9:
                self._gonder(10, p); continue
            if op == 10:
                continue
            if op in (1, 2):
                op0, veri = op, p
            elif op == 0:
                veri += p
                if len(veri) > self.MAKS:
                    raise ValueError("mesaj çok büyük")
            if fin:
                return op0, veri

    def _gonder(self, op, p):
        n = len(p)
        m = 0x80 if self.maskeli else 0
        if n < 126:
            baslik = struct.pack(">BB", 0x80 | op, m | n)
        elif n < 65536:
            baslik = struct.pack(">BBH", 0x80 | op, m | 126, n)
        else:
            baslik = struct.pack(">BBQ", 0x80 | op, m | 127, n)
        if self.maskeli:
            anahtar = os.urandom(4)
            if n:
                p = (int.from_bytes(p, "big") ^ int.from_bytes((anahtar * (n // 4 + 1))[:n], "big")).to_bytes(n, "big")
            baslik += anahtar
        with self.kilit:
            self.sock.sendall(baslik + p)

    def gonder(self, nesne):
        self._gonder(1, json.dumps(nesne, ensure_ascii=False).encode())

    def ikili(self, veri):
        self._gonder(2, veri)

    def ping(self):
        self._gonder(9, b"")

    def kapat(self):
        self.acik = False
        try:
            self._gonder(8, b"")
        except Exception:
            pass
        try:
            self.sock.shutdown(2)
        except Exception:
            pass
