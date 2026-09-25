# -*- coding: utf-8 -*-
"""압축 해제 루틴을 «상수»로 직접 찾는다.

이 코덱의 지문:
  거리 = v & 0x7FF   -> `andi rX, rY, 0x7FF`
  길이 = v >> 11     -> `srl  rX, rY, 11`
둘이 가까이 있는 곳이 해제 루틴이다.
"""
import io, os, struct, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE, FOFF = 0x80010000, 0x800


def scan(d):
    andi, srl11 = [], []
    for off in range(FOFF, len(d) - 4, 4):
        (w,) = struct.unpack_from('<I', d, off)
        pc = BASE + (off - FOFF)
        if (w >> 26) == 0x0C and (w & 0xFFFF) == 0x07FF:
            andi.append(pc)
        # SPECIAL srl: op=0, funct=2, sa=11
        if (w >> 26) == 0 and (w & 0x3F) == 2 and ((w >> 6) & 0x1F) == 11:
            srl11.append(pc)
    return andi, srl11


if __name__ == '__main__':
    d = open(os.path.join(ROOT, 'work', 'iso', 'SLPS_005.55'), 'rb').read()
    a, s = scan(d)
    lines = ['andi ...,0x7FF  %d곳: %s' % (len(a), [hex(x) for x in a])]
    lines.append('srl  ...,11    %d곳: %s' % (len(s), [hex(x) for x in s[:40]]))
    near = [(x, y) for x in a for y in s if abs(x - y) <= 0x80]
    lines.append('')
    lines.append('★둘이 128 B 안에 같이 있는 곳 %d개:' % len(near))
    for x, y in near:
        lines.append('   andi @0x%08X  /  srl11 @0x%08X' % (x, y))
    txt = '\n'.join(lines)
    io.open(os.path.join(ROOT, 'work', 'mask.txt'), 'w', encoding='utf-8').write(txt)
    print(txt[:2500])
