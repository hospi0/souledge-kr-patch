# -*- coding: utf-8 -*-
"""압축 코덱 역산 — LZSS 변종을 훑어 «RAM 정답지»가 나오는 조합을 찾는다.

정답지: 세이브스테이트 RAM 0x130A40 부근의 프로필 본문(평문 SJIS).
디스크에서 「平四郎」이 리터럴로 보이는 0x1B868000 근처가 압축 블록 안이다.
→ [[reference_custom_codec_playbook]] 디코더 먼저.
"""
import io, os, sys, itertools

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG = ("F:/hospi/roms/ps roms/Soul Edge (Japan) (Rev 1)/"
       "Soul Edge (Japan) (Rev 1)/Soul Edge (Japan) (Rev 1).bin")
MARK = '御剣'.encode('cp932')


def lzss(src, *, lit_bit, msb_first, obits, lbits, minlen, ring_init, limit=0x4000):
    """고전 LZSS 한 판. 실패하면 None."""
    out = bytearray()
    ring = bytearray([ring_init] * (1 << obits))
    rp = (1 << obits) - minlen - 1
    i, n = 0, len(src)
    while i < n and len(out) < limit:
        flags = src[i]; i += 1
        for k in range(8):
            if i >= n or len(out) >= limit:
                break
            bit = (flags >> (7 - k)) & 1 if msb_first else (flags >> k) & 1
            if bit == lit_bit:
                b = src[i]; i += 1
                out.append(b)
                ring[rp] = b
                rp = (rp + 1) & ((1 << obits) - 1)
            else:
                if i + 1 >= n:
                    return bytes(out)
                a, b2 = src[i], src[i + 1]; i += 2
                if obits == 12 and lbits == 4:
                    off = a | ((b2 & 0xF0) << 4)
                    ln = (b2 & 0x0F) + minlen
                else:
                    v = a | (b2 << 8)
                    off = v & ((1 << obits) - 1)
                    ln = (v >> obits) + minlen
                for _ in range(ln):
                    c = ring[off & ((1 << obits) - 1)]
                    out.append(c)
                    ring[rp] = c
                    rp = (rp + 1) & ((1 << obits) - 1)
                    off += 1
    return bytes(out)


if __name__ == '__main__':
    lo = int(sys.argv[1], 16) if len(sys.argv) > 1 else 0x1B867000
    hi = int(sys.argv[2], 16) if len(sys.argv) > 2 else 0x1B868200
    with open(IMG, 'rb') as f:
        f.seek(lo)
        blob = f.read(hi - lo + 0x8000)
    res = []
    combos = list(itertools.product((1, 0), (True, False), ((12, 4), (11, 5), (13, 3)),
                                    (2, 3), (0x20, 0x00)))
    for start in range(0, hi - lo, 2):
        for lit, msb, (ob, lb), ml, ri in combos:
            try:
                o = lzss(blob[start:], lit_bit=lit, msb_first=msb, obits=ob,
                         lbits=lb, minlen=ml, ring_init=ri)
            except Exception:
                continue
            if MARK in o:
                res.append((lo + start, lit, msb, ob, lb, ml, ri, o))
                break
        if len(res) >= 3:
            break
    out = ['후보 %d개' % len(res)]
    for st, lit, msb, ob, lb, ml, ri, o in res:
        out.append('0x%09X  lit=%d msb=%s off%d/len%d min%d ring=0x%02X  -> %d B'
                   % (st, lit, msb, ob, lb, ml, ri, len(o)))
        out.append('   ' + o[:200].decode('cp932', 'replace').replace('\n', '|'))
    io.open(os.path.join(ROOT, 'work', 'lz.txt'), 'w', encoding='utf-8').write('\n'.join(out))
    print('\n'.join(out[:1]))
