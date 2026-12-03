# Kök Bağlan – ikinci masaüstü için ekran yakalayıcı (ayrı süreç; DISPLAY/XAUTHORITY ortamından okur)
import sys, struct
from .moduller import Ekran


def main():
    e = Ekran()
    disp = e.yeni_baglanti()
    for satir in sys.stdin.buffer:
        try:
            g, k = (int(x) for x in satir.split())
            b = e.kare(g, k, disp)
        except Exception:
            b = b""
        sys.stdout.buffer.write(struct.pack(">I", len(b)) + b)
        sys.stdout.buffer.flush()


if __name__ == "__main__":
    main()
