# -*- coding: utf-8 -*-
"""`.BNS` 아카이브를 «오프셋표»로 쪼갠다.

머리말 452B ASCII 배너 뒤, **0x800 부터** 데이터가 시작한다.
SOULSYS.BNS 는 0x800 에 오름차순 u32 오프셋표가 있다(값은 0x800 기준 상대).
"""
import io, os, struct, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = 0x800


def table(d, base=BASE, limit=4096):
    """오름차순 u32 를 읽어 오프셋표 길이를 정한다."""
    offs = []
    prev = -1
    for i in range(limit):
        (v,) = struct.unpack_from('<I', d, base + i * 4)
        if v <= prev or base + v > len(d):
            break
        offs.append(v)
        prev = v
    # 표 자체가 첫 항목 앞까지여야 말이 된다
    while offs and base + offs[0] < base + len(offs) * 4:
        offs.pop()
    return offs


def split(name):
    p = os.path.join(ROOT, 'work', 'iso', name)
    d = open(p, 'rb').read()
    offs = table(d)
    out = os.path.join(ROOT, 'work', os.path.splitext(name)[0])
    os.makedirs(out, exist_ok=True)
    ends = offs[1:] + [len(d) - BASE]
    info = []
    for i, (a, b) in enumerate(zip(offs, ends)):
        blob = d[BASE + a:BASE + b]
        open(os.path.join(out, '%04d.bin' % i), 'wb').write(blob)
        info.append((i, a, len(blob), blob[:4].hex(' ')))
    return offs, info


if __name__ == '__main__':
    for n in sys.argv[1:] or ['SOULSYS.BNS']:
        offs, info = split(n)
        print('%s: 멤버 %d개' % (n, len(offs)))
        for i, a, sz, h in info[:24]:
            print('   %3d off=0x%08X size=%8d  head %s' % (i, a, sz, h))
