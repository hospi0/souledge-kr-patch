# -*- coding: utf-8 -*-
"""`len=0` 토큰 327개를 «출력위치·입력위치·값» 으로 전부 늘어놓는다.

관측: 출력 293 자리에 9개가 연달아(값 1,33,65,…,257 = 32k+1),
      출력 760 자리에 값 756,788,820(역시 32 간격).
⇒ 무리를 지어 나타난다. 값의 규칙을 찾으면 정체가 나온다.
"""
import io, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A, B = 0xF8D80, 0xFBF34


def walk(src):
    out, ctrl = bytearray(), []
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
                v = (src[i] << 8) | src[i + 1]
                ln, dist = v >> 11, v & 0x7FF
                if ln == 0:
                    ctrl.append((len(out), i, v))
                else:
                    for _ in range(ln):
                        out.append(out[-dist] if 0 < dist <= len(out) else 0x20)
                i += 2
            fl >>= 1
    return bytes(out), ctrl


if __name__ == '__main__':
    d = open(os.path.join(ROOT, 'work', 'iso', 'SOUL.BNS'), 'rb').read()
    out, ctrl = walk(d[A:B])
    # 출력위치별로 묶는다
    groups = []
    for o, i, v in ctrl:
        if groups and groups[-1][0] == o:
            groups[-1][1].append((i, v))
        else:
            groups.append((o, [(i, v)]))
    lines = ['제어 %d개 / 무리 %d개 / 해제 %d B' % (len(ctrl), len(groups), len(out))]
    prev = 0
    for gi, (o, items) in enumerate(groups[:40]):
        vs = [v for _, v in items]
        step = sorted({vs[k + 1] - vs[k] for k in range(len(vs) - 1)}) if len(vs) > 1 else []
        lines.append('무리%2d 출력 %6d (앞무리와 %5d B)  개수 %2d  값 %s  간격 %s'
                     % (gi, o, o - prev, len(vs),
                        [hex(v) for v in vs[:10]], step))
        prev = o
    txt = '\n'.join(lines)
    io.open(os.path.join(ROOT, 'work', 'ctrlmap.txt'), 'w', encoding='utf-8').write(txt)
    print(txt)
