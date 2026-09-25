# -*- coding: utf-8 -*-
"""«스트림 시작보다 앞을 참조하는» 매치를 전부 찾는다.

내 디코더는 그런 자리를 0x20 으로 때운다 → 실기 화면과 달라진다.
그런 매치가 있다면 해제 버퍼가 «이 항목 전에 이미 채워져 있다»는 뜻이다.
"""
import io, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A, B = 0xF8D80, 0xFBF34


def walk(src):
    out, under = bytearray(), []
    i, n = 0, len(src)
    while i < n:
        fl = src[i]; i += 1
        for _ in range(7):
            if i >= n:
                break
            if fl & 1:
                out.append(src[i]); i += 1
            else:
                if i + 1 >= n:
                    break
                v = (src[i] << 8) | src[i + 1]; i += 2
                ln, dist = v >> 11, v & 0x7FF
                if ln:
                    if dist > len(out):
                        under.append((len(out), dist, ln, dist - len(out)))
                    for _ in range(ln):
                        out.append(out[-dist] if 0 < dist <= len(out) else 0x20)
            fl >>= 1
    return bytes(out), under


if __name__ == '__main__':
    d = open(os.path.join(ROOT, 'work', 'iso', 'SOUL.BNS'), 'rb').read()
    out, under = walk(d[A:B])
    lines = ['해제 %d B / ★시작보다 앞을 참조하는 매치 %d개' % (len(out), len(under))]
    if under:
        lines.append('마지막으로 그런 매치가 나오는 출력 위치: %d' % under[-1][0])
        lines.append('필요한 «앞쪽 여유» 최대: %d B' % max(u[3] for u in under))
        lines.append('')
        lines.append('출력위치  거리  길이  모자란양')
        for u in under[:30]:
            lines.append('  %6d %5d %5d %8d' % u)
    txt = '\n'.join(lines)
    io.open(os.path.join(ROOT, 'work', 'underflow.txt'), 'w', encoding='utf-8').write(txt)
    print(txt)
