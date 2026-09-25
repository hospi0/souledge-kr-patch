# -*- coding: utf-8 -*-
"""주어진 RAM 주소를 «만드는» 코드(lui + addiu 짝)를 찾는다.

  python tools/find_ref.py 8002C558

MIPS 는 32비트 상수를 `lui rX,hi` + `addiu rX,rX,lo` 로 만든다.
lo 가 음수면 hi 를 1 올린다 — 그 보정을 감안해 찾는다.
"""
import io, os, struct, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE, FOFF = 0x80010000, 0x800


def parts(addr):
    lo = addr & 0xFFFF
    hi = (addr >> 16) & 0xFFFF
    if lo >= 0x8000:
        hi = (hi + 1) & 0xFFFF
    return hi, lo


if __name__ == '__main__':
    addr = int(sys.argv[1], 16)
    hi, lo = parts(addr)
    d = open(os.path.join(ROOT, 'work', 'iso', 'SLPS_005.55'), 'rb').read()
    luis = []
    for off in range(FOFF, len(d) - 4, 4):
        (w,) = struct.unpack_from('<I', d, off)
        if (w >> 26) == 0x0F and (w & 0xFFFF) == hi:        # lui rt, hi
            luis.append((off, (w >> 16) & 0x1F))
    hits = []
    for off, rt in luis:
        for k in range(1, 12):                              # 근처에서 addiu 를 찾는다
            o = off + k * 4
            if o + 4 > len(d):
                break
            (w,) = struct.unpack_from('<I', d, o)
            if (w >> 26) == 0x09 and ((w >> 21) & 0x1F) == rt and (w & 0xFFFF) == lo:
                hits.append((BASE + (off - FOFF), BASE + (o - FOFF)))
                break
    print('0x%08X (hi=0x%04X lo=0x%04X) 를 만드는 곳 %d개'
          % (addr, hi, lo, len(hits)))
    for a, b in hits:
        print('   lui @0x%08X  addiu @0x%08X' % (a, b))
