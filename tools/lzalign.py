# -*- coding: utf-8 -*-
"""압축 스트림 ↔ RAM 정답지를 «전수 정렬»해 LZ 규칙을 확정한다.

시작 오프셋 · 플래그 비트순서 · 극성 · 길이/오프셋 패킹을 전부 돌려
정답지와 가장 길게 일치하는 조합을 고른다.
"""
import io, os, sys, itertools

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG = ("F:/hospi/roms/ps roms/Soul Edge (Japan) (Rev 1)/"
       "Soul Edge (Japan) (Rev 1)/Soul Edge (Japan) (Rev 1).bin")

PACKS = {
    'A': lambda a, b: (((a << 8 | b) >> 12) + 2, (a << 8 | b) & 0xFFF),   # 상위4=len
    'B': lambda a, b: ((b & 0x0F) + 2, a | ((b & 0xF0) << 4)),            # 하위4=len
    'C': lambda a, b: ((a & 0x0F) + 2, b | ((a & 0xF0) << 4)),
    'D': lambda a, b: (((a << 8 | b) & 0x0F) + 2, (a << 8 | b) >> 4),
}


def dec(src, *, msb, lit, pack, limit, back):
    out = bytearray()
    i, n = 0, len(src)
    f = PACKS[pack]
    while i < n and len(out) < limit:
        fl = src[i]; i += 1
        for k in range(8):
            if i >= n or len(out) >= limit:
                break
            bit = (fl >> (7 - k)) & 1 if msb else (fl >> k) & 1
            if bit == lit:
                out.append(src[i]); i += 1
            else:
                if i + 1 >= n:
                    return bytes(out)
                ln, off = f(src[i], src[i + 1]); i += 2
                if back:
                    if off == 0 or off > len(out):
                        return bytes(out)
                    for _ in range(ln):
                        out.append(out[-off])
                else:
                    if off >= len(out):
                        return bytes(out)
                    for _ in range(ln):
                        out.append(out[off]); off += 1
    return bytes(out)


def prefix(a, b):
    n = 0
    while n < len(a) and n < len(b) and a[n] == b[n]:
        n += 1
    return n


if __name__ == '__main__':
    ram = open(os.path.join(ROOT, 'work', 'ram_3.bin'), 'rb').read()
    exp = ram[0x1307D8:0x1307D8 + 400]
    lo, hi = 0x1B818E00, 0x1B819020
    with open(IMG, 'rb') as f:
        f.seek(lo)
        blob = f.read(hi - lo + 0x2000)
    best = (0,)
    for st in range(hi - lo + 1):
        for msb, lit, pack, back in itertools.product((True, False), (1, 0),
                                                      'ABCD', (True, False)):
            o = dec(blob[st:], msb=msb, lit=lit, pack=pack, limit=420, back=back)
            j = o.find(exp[:8])
            if j < 0:
                continue
            p = prefix(o[j:], exp)
            if p > best[0]:
                best = (p, lo + st, msb, lit, pack, back, o[j:j + 200])
    out = []
    if best[0]:
        p, st, msb, lit, pack, back, o = best
        out.append('★ 일치 %d B  start=0x%09X msb=%s lit=%d pack=%s back=%s'
                   % (p, st, msb, lit, pack, back))
        out.append('   ' + o.decode('cp932', 'replace').replace('\n', ' | '))
    else:
        out.append('일치 없음')
    io.open(os.path.join(ROOT, 'work', 'lzalign.txt'), 'w', encoding='utf-8').write('\n'.join(out))
    print(out[0])
