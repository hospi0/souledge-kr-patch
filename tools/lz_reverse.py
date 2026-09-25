# -*- coding: utf-8 -*-
"""매치 공식을 «역산»한다.

정답지(RAM)가 있으니, 매치를 만날 때마다 «정답이 요구하는 바이트»를 이미 만든 출력에서
찾아 실제 거리·길이를 구한다. 그걸 토큰 값 v 와 나란히 놓으면 공식이 드러난다.

정렬: 출력 304번째 바이트 = RAM 0x1307D8 (`0a 81 a5 20 8c bb ...`)
"""
import io, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
START = 0xF8D80
RAM_ANCHOR = 0x1307D8
OUT_ANCHOR = 304

if __name__ == '__main__':
    d = open(os.path.join(ROOT, 'work', 'iso', 'SOUL.BNS'), 'rb').read()
    ram = open(os.path.join(ROOT, 'work', 'ram_3.bin'), 'rb').read()
    base = RAM_ANCHOR - OUT_ANCHOR          # 출력 인덱스 -> RAM 주소

    out = bytearray()
    i = START
    rows = []
    bad = 0
    while len(out) < 900 and i < START + 0x800:
        fl = d[i]; i += 1
        for _ in range(7):
            if len(out) >= 900:
                break
            if fl & 1:
                out.append(d[i]); i += 1
            else:
                v = (d[i] << 8) | d[i + 1]; i += 2
                pos = len(out)
                # 정답이 요구하는 바이트열 — 길이를 1~34 로 훑어 가장 긴 «되돌이 복사» 찾기
                bestln, bestd = 0, 0
                for ln in range(1, 35):
                    exp = ram[base + pos:base + pos + ln]
                    if len(exp) < ln:
                        break
                    ok = False
                    for dist in range(1, min(len(out), 2048) + 1):
                        j = len(out) - dist
                        buf = bytearray(out)
                        good = True
                        for k in range(ln):
                            if buf[j + k] != exp[k]:
                                good = False
                                break
                            buf.append(buf[j + k])
                        if good:
                            ok = True
                            if ln > bestln:
                                bestln, bestd = ln, dist
                            break
                    if not ok:
                        break
                rows.append((v, bestln, bestd, pos))
                if bestln == 0:
                    bad += 1
                # 정답지 그대로 이어붙여 진행 (누적 오류 방지)
                take = max(bestln, 1)
                out.extend(ram[base + pos:base + pos + take])
            fl >>= 1

    lines = ['매치 %d건 (실패 %d)  — v / 정답길이 / 정답거리' % (len(rows), bad)]
    lines.append('%-6s %-6s %-6s  v>>11  v>>12  v&0x7FF  v&0xFFF' % ('v', 'len', 'dist'))
    for v, ln, dist, pos in rows[:30]:
        lines.append('%04X   %-6d %-6d  %-6d %-6d %-8d %d'
                     % (v, ln, dist, v >> 11, v >> 12, v & 0x7FF, v & 0xFFF))
    io.open(os.path.join(ROOT, 'work', 'reverse.txt'), 'w', encoding='utf-8').write('\n'.join(lines))
    print('\n'.join(lines[:22]))
