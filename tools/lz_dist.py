# -*- coding: utf-8 -*-
"""거리 공식을 역산한다.

정렬 확정: 블록 = SOUL.BNS 0xF8D80 -> RAM 0x130576 (리터럴 181/181 일치)
길이 확정: len = v >> 11
남은 것: 거리. 정답지에서 «그 길이만큼 되돌이 복사가 되는 거리»를 찾아 v 와 대조한다.
"""
import io, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
START, RSTART = 0xF8D80, 0x130576

if __name__ == '__main__':
    d = open(os.path.join(ROOT, 'work', 'iso', 'SOUL.BNS'), 'rb').read()
    ram = open(os.path.join(ROOT, 'work', 'ram_3.bin'), 'rb').read()
    i, p = START, RSTART
    rows = []
    n = 0
    while n < 400 and i < START + 0x1000:
        fl = d[i]; i += 1
        for _ in range(7):
            n += 1
            if n > 400:
                break
            if fl & 1:
                i += 1
                p += 1
            else:
                v = (d[i] << 8) | d[i + 1]; i += 2
                ln = v >> 11
                exp = ram[p:p + ln]
                cands = []
                for dist in range(1, 2049):
                    if p - dist < RSTART - 4096:
                        break
                    buf = bytearray(ram[p - dist:p])
                    if len(buf) < 1:
                        continue
                    good = True
                    for k in range(ln):
                        c = buf[k] if dist > k else buf[len(buf) - dist + k % dist]
                        if c != exp[k]:
                            good = False
                            break
                    if good:
                        cands.append(dist)
                        if len(cands) >= 3:
                            break
                rows.append((v, ln, cands, p - RSTART))
                p += ln
            fl >>= 1
    lines = ['매치 %d건 — v / len / 가능한 거리 / 출력위치' % len(rows)]
    lines.append('%-6s %-4s %-18s %-6s %-6s %-6s' % ('v', 'len', 'dist후보', 'v&7FF', 'v&FFF', 'pos'))
    for v, ln, c, pos in rows[:28]:
        lines.append('%04X   %-4d %-18s %-6d %-6d %d'
                     % (v, ln, str(c[:3]), v & 0x7FF, v & 0xFFF, pos))
    io.open(os.path.join(ROOT, 'work', 'dist.txt'), 'w', encoding='utf-8').write('\n'.join(lines))
    print('\n'.join(lines[:22]))
