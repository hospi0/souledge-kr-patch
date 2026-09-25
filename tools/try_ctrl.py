# -*- coding: utf-8 -*-
"""`len=0` 토큰의 의미를 정답지로 가른다.

지금 해석(출력 없는 제어)으로는 1구간(293 B)만 맞고 그 뒤가 전부 어긋난다.
정답지 = RAM 의 page1(0x130576, 293 B) · page2(0x1307D8, 438 B).
page2 조각이 출력에 나오는 해석이 정답이다.
"""
import io, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def dec(src, mode, limit=1 << 20):
    out = bytearray()
    i, n = 0, len(src)
    while i < n and len(out) < limit:
        fl = src[i]; i += 1
        for _ in range(7):
            if i >= n or len(out) >= limit:
                break
            if fl & 1:
                out.append(src[i]); i += 1
            else:
                if i + 1 >= n:
                    return bytes(out)
                v = (src[i] << 8) | src[i + 1]; i += 2
                ln, dist = v >> 11, v & 0x7FF
                if ln == 0:
                    if mode == 'ctrl':
                        pass
                    elif mode == 'longlen':          # 다음 1바이트가 길이
                        if i >= n:
                            return bytes(out)
                        ln2 = src[i]; i += 1
                        for _ in range(ln2):
                            out.append(out[-dist] if 0 < dist <= len(out) else 0x20)
                    elif mode == 'spaces':           # dist 만큼 공백
                        out.extend(b'\x20' * min(dist, 64))
                    elif mode == 'nul':              # 한 바이트 0
                        out.append(0)
                else:
                    for _ in range(ln):
                        out.append(out[-dist] if 0 < dist <= len(out) else 0x20)
            fl >>= 1
    return bytes(out)


if __name__ == '__main__':
    d = open(os.path.join(ROOT, 'work', 'iso', 'SOUL.BNS'), 'rb').read()
    ram = open(os.path.join(ROOT, 'work', 'ram_3.bin'), 'rb').read()
    p1 = ram[0x130576:0x130576 + 40]
    p2 = ram[0x1307D8:0x1307D8 + 40]
    lines = []
    for mode in ('ctrl', 'longlen', 'spaces', 'nul'):
        o = dec(d[0xF8D80:0xFBF34], mode)
        lines.append('%-8s 출력 %6d B  page1 %s  page2 %s'
                     % (mode, len(o),
                        ('0x%X' % o.find(p1)) if p1 in o else '-',
                        ('0x%X' % o.find(p2)) if p2 in o else '-'))
    io.open(os.path.join(ROOT, 'work', 'tryctrl.txt'), 'w', encoding='utf-8').write('\n'.join(lines))
    print('\n'.join(lines))
