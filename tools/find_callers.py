# -*- coding: utf-8 -*-
"""주어진 RAM 주소를 `jal` 하는 곳을 전부 찾는다.

  python tools/find_callers.py 80010E1C
"""
import io, os, struct, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE, FOFF = 0x80010000, 0x800


def callers(d, target):
    w = 0x0C000000 | ((target >> 2) & 0x03FFFFFF)
    pat = struct.pack('<I', w)
    hits, i = [], 0
    while True:
        i = d.find(pat, i)
        if i < 0:
            break
        if i % 4 == FOFF % 4:
            hits.append(BASE + (i - FOFF))
        i += 1
    return hits


if __name__ == '__main__':
    t = int(sys.argv[1], 16)
    d = open(os.path.join(ROOT, 'work', 'iso', 'SLPS_005.55'), 'rb').read()
    h = callers(d, t)
    print('0x%08X 를 jal 하는 곳 %d개' % (t, len(h)))
    for a in h:
        print('   0x%08X' % a)
