# -*- coding: utf-8 -*-
"""Soul Edge 텍스트 LZSS 디코더 — 후보 조합을 돌려 «읽히는 일본어»가 나오는 걸 고른다.

관측: 플래그 `ff` 뒤에 리터럴 8개가 그대로 나온다 (`ff 57 31 81 67 97 64 89 f7` = W1“妖怪).
⇒ 플래그 1비트 = 리터럴, 0 = 2바이트 매치.
"""
import io, os, sys, itertools

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG = ("F:/hospi/roms/ps roms/Soul Edge (Japan) (Rev 1)/"
       "Soul Edge (Japan) (Rev 1)/Soul Edge (Japan) (Rev 1).bin")


def dec(src, *, msb, obits, minlen, ring_init, hi_first, limit=0x2000):
    ring = bytearray([ring_init] * 4096)
    rp = 4096 - minlen - 1 if ring_init else 0
    out = bytearray()
    i, n = 0, len(src)
    while i < n and len(out) < limit:
        fl = src[i]; i += 1
        for k in range(8):
            if i >= n or len(out) >= limit:
                break
            bit = (fl >> (7 - k)) & 1 if msb else (fl >> k) & 1
            if bit:
                b = src[i]; i += 1
                out.append(b); ring[rp] = b; rp = (rp + 1) & 4095
            else:
                if i + 1 >= n:
                    return bytes(out)
                a, b2 = (src[i], src[i + 1]) if hi_first else (src[i + 1], src[i])
                i += 2
                if obits == 12:
                    off = a | ((b2 & 0xF0) << 4)
                    ln = (b2 & 0x0F) + minlen
                else:
                    off = ((a << 8) | b2) & ((1 << obits) - 1)
                    ln = (((a << 8) | b2) >> obits) + minlen
                for _ in range(ln):
                    c = ring[off & 4095]
                    out.append(c); ring[rp] = c
                    rp = (rp + 1) & 4095; off += 1
    return bytes(out)


def score(b):
    """읽히는 일본어일수록 높다 — SJIS 2바이트 비율."""
    n = ok = i = 0
    while i < len(b) - 1:
        h, l = b[i], b[i + 1]
        if (0x81 <= h <= 0x9f or 0xe0 <= h <= 0xef) and 0x40 <= l <= 0xfc:
            ok += 1; i += 2
        else:
            i += 1
        n += 1
    return ok / max(1, n)


if __name__ == '__main__':
    lo = int(sys.argv[1], 16) if len(sys.argv) > 1 else 0x1B819000
    with open(IMG, 'rb') as f:
        f.seek(lo)
        blob = f.read(0x4000)
    best = []
    for start in range(0, 0x60):
        for msb, obits, ml, ri, hf in itertools.product(
                (True, False), (12, 13), (2, 3), (0x20, 0x00), (True, False)):
            o = dec(blob[start:], msb=msb, obits=obits, minlen=ml,
                    ring_init=ri, hi_first=hf, limit=0x600)
            s = score(o)
            if s > 0.45:
                best.append((s, start, msb, obits, ml, ri, hf, o))
    best.sort(reverse=True, key=lambda t: t[0])
    out = ['후보 %d개' % len(best)]
    for s, st, msb, ob, ml, ri, hf, o in best[:4]:
        out.append('점수 %.2f  start=+0x%02X msb=%s off%d min%d ring=0x%02X hi_first=%s'
                   % (s, st, msb, ob, ml, ri, hf))
        out.append('   ' + o[:260].decode('cp932', 'replace').replace('\n', ' | '))
    io.open(os.path.join(ROOT, 'work', 'lzdec.txt'), 'w', encoding='utf-8').write('\n'.join(out))
    print(out[0])
