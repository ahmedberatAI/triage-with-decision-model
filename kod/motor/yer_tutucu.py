# -*- coding: utf-8 -*-
"""Hiz olcumu icin sifir agirlikli yer tutucu GGUF: gercek dosyanin basligi + seyrek (diskte yer kaplamayan) sifir veri.

python3 yer_tutucu.py KAYNAK.gguf[.part] CIKTI.gguf [f16]
f16: nicemlenmis matrisler F16 olarak yeniden bildirilir (Volta tensor cekirdekleriyle hiz karsilastirmasi icin).
Yalnizca hiz icindir; hesap yuku agirlik degerlerine bagli degildir.
"""
import struct
import sys

SZ = {0: 1, 1: 1, 2: 2, 3: 2, 4: 4, 5: 4, 6: 4, 7: 1, 10: 8, 11: 8, 12: 8}
BLOK = {0: (1, 4), 1: (1, 2), 8: (32, 34), 12: (256, 144), 14: (256, 210), 15: (256, 292), 30: (1, 2)}


def oku(f, n):
    b = f.read(n)
    assert len(b) == n, "baslik eksik"
    return b


def deger_atla(f, t):
    if t == 8:
        f.read(struct.unpack("<Q", oku(f, 8))[0])
    elif t == 9:
        et, n = struct.unpack("<IQ", oku(f, 12))
        if et in SZ:
            f.read(SZ[et] * n)
        else:
            for _ in range(n):
                deger_atla(f, et)
    else:
        oku(f, SZ[t])


def bayt(sh, ty):
    n = 1
    for s in sh:
        n *= s
    b, z = BLOK[ty]
    return n // b * z


def main(kay, cik, f16):
    with open(kay, "rb") as f:
        assert oku(f, 4) == b"GGUF"
        ver, nt, nk = struct.unpack("<IQQ", oku(f, 20))
        a = f.tell()
        for _ in range(nk):
            f.read(struct.unpack("<Q", oku(f, 8))[0])
            deger_atla(f, struct.unpack("<I", oku(f, 4))[0])
        b = f.tell()
        T = []
        for _ in range(nt):
            ad = oku(f, struct.unpack("<Q", oku(f, 8))[0])
            d, = struct.unpack("<I", oku(f, 4))
            sh = struct.unpack("<%dQ" % d, oku(f, 8 * d))
            ty, _off = struct.unpack("<IQ", oku(f, 12))
            T.append((ad, sh, ty))
        f.seek(a)
        kv = oku(f, b - a)
    out, off = [], 0
    for ad, sh, ty in T:
        if f16 and ty in (8, 12, 14):
            ty = 1
        out.append(struct.pack("<Q", len(ad)) + ad + struct.pack("<I", len(sh)) + struct.pack("<%dQ" % len(sh), *sh) + struct.pack("<IQ", ty, off))
        off = (off + bayt(sh, ty) + 31) // 32 * 32
    bas = b"GGUF" + struct.pack("<IQQ", ver, nt, nk) + kv + b"".join(out)
    bas += b"\0" * (-len(bas) % 32)
    with open(cik, "wb") as f:
        f.write(bas)
        f.truncate(len(bas) + off)
    print(cik, "tensor", nt, "boyut %.2f GB (seyrek)" % ((len(bas) + off) / 1e9))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], "f16" in sys.argv[3:])
