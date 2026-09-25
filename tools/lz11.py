# -*- coding: utf-8 -*-
"""11비트 오프셋 + 5비트 길이 가설.

단서: 매치 오프셋이 전부 0x800 비트를 갖고 있었다(2049·2052·2076·2100·2122·2164).
     ⇒ 12비트 오프셋이 아니라 **상위 5비트 = 길이 / 하위 11비트 = 오프셋**.
확인: `19 BB` -> 0x19BB>>11 = 3, `1A 1C` -> 0x1A1C>>11 = 3 (둘 다 3바이트 매치)
"""
import io, os, sys, itertools

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def dec(src, *, mode, addlen, ring_init=0x20, rp0=0, limit=1 << 20):
    out = bytearray()
    ring = bytearray([ring_init] * 2048)
    rp = rp0
    i, n = 0, len(src)
    while i < n and len(out) < limit:
        fl = src[i]; i += 1
        for _ in range(7):
            if i >= n or len(out) >= limit:
                break
            if fl & 1:
                c = src[i]; i += 1
                out.append(c); ring[rp] = c; rp = (rp + 1) & 2047
            else:
                if i + 1 >= n:
                    return bytes(out)
                v = (src[i] << 8) | src[i + 1]; i += 2
                ln = (v >> 11) + addlen
                off = v & 0x7FF
                if mode == 'back':
                    for _ in range(ln):
                        c = out[-off] if 0 < off <= len(out) else ring_init
                        out.append(c); ring[rp] = c; rp = (rp + 1) & 2047
                else:
                    for _ in range(ln):
                        c = ring[off & 2047]
                        out.append(c); ring[rp] = c
                        rp = (rp + 1) & 2047; off += 1
            fl >>= 1
    return bytes(out)


if __name__ == '__main__':
    d = open(os.path.join(ROOT, 'work', 'iso', 'SOUL.BNS'), 'rb').read()
    blob = d[0xF8D80:0xF8D80 + 0x3400]
    ram = open(os.path.join(ROOT, 'work', 'ram_3.bin'), 'rb').read()
    anchor = '天賦古砕流'.encode('cp932')
    j = ram.find(anchor)
    res = []
    for mode, add, ri, rp0 in itertools.product(('back', 'ring'), (0, 1, 2, 3),
                                                (0x20, 0x00), (0, 0x7EE, 0x7F0)):
        o = dec(blob, mode=mode, addlen=add, ring_init=ri, rp0=rp0)
        i = o.find(anchor)
        if i < 0:
            continue
        m = 0
        while i + m < len(o) and j + m < len(ram) and o[i + m] == ram[j + m]:
            m += 1
        k = 0
        while i - k - 1 >= 0 and j - k - 1 >= 0 and o[i - k - 1] == ram[j - k - 1]:
            k += 1
        res.append((m + k, mode, add, ri, rp0, i, o))
    res.sort(reverse=True, key=lambda t: t[0])
    out = ['11비트 가설 — 정답지 연속 상위']
    for sc, mode, add, ri, rp0, i, o in res[:6]:
        out.append('  연속 %5d B  %-5s len+%d ring=0x%02X rp0=0x%X  (출력 %d B)'
                   % (sc, mode, add, ri, rp0, len(o)))
    if res:
        sc, mode, add, ri, rp0, i, o = res[0]
        out.append('--- 출력 ---')
        out.append(o[max(0, i - 300):i + 300].decode('cp932', 'replace').replace('\n', ' | '))
    io.open(os.path.join(ROOT, 'work', 'lz11.txt'), 'w', encoding='utf-8').write('\n'.join(out))
    print('\n'.join(out[:7]))
