# -*- coding: utf-8 -*-
"""디스크에 «변환된 형태»로 들어 있는지 본다 — 압축이라 단정하기 전에.

RAM 정답지에서 공백 없는 순수 SJIS 조각을 골라, 흔한 변환을 걸어 디스크에서 찾는다.
"""
import io, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG = ("F:/hospi/roms/ps roms/Soul Edge (Japan) (Rev 1)/"
       "Soul Edge (Japan) (Rev 1)/Soul Edge (Japan) (Rev 1).bin")

SEEDS = ['天賦古砕流', '孤狼剣士', '夢想抜刀流', '妖怪封じ', '能島村上氏']


def variants(b):
    yield '그대로', b
    yield '바이트뒤집기', bytes(b[i ^ 1] for i in range(len(b) // 2 * 2))
    for k in (1, 0xFF, 0x80, 0x20, 0x7F):
        yield 'XOR%02X' % k, bytes(x ^ k for x in b)
    for k in (1, -1, 0x20, -0x20):
        yield 'ADD%+d' % k, bytes((x + k) & 0xFF for x in b)
    yield '니블스왑', bytes(((x << 4) | (x >> 4)) & 0xFF for x in b)
    yield '비트반전', bytes((int('{:08b}'.format(x)[::-1], 2)) for x in b)


if __name__ == '__main__':
    pats = []
    for s in SEEDS:
        b = s.encode('cp932')
        for name, v in variants(b):
            pats.append((s, name, v))
    hit = {}
    with open(IMG, 'rb') as f:
        base, prev = 0, b''
        while True:
            c = f.read(1 << 24)
            if not c:
                break
            buf = prev + c
            for s, name, v in pats:
                i = buf.find(v)
                if i >= 0:
                    hit.setdefault((s, name), []).append(base - len(prev) + i)
            base += len(c)
            prev = c[-32:]
    out = ['변환별 적중']
    for (s, name), offs in sorted(hit.items()):
        out.append('  %-10s %-12s %d건 %s' % (s, name, len(offs), [hex(x) for x in offs[:4]]))
    if not hit:
        out.append('  (전부 0건 — 단순 변환 아님)')
    io.open(os.path.join(ROOT, 'work', 'transform.txt'), 'w', encoding='utf-8').write('\n'.join(out))
    print('\n'.join(out))
