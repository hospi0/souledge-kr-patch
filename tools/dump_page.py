# -*- coding: utf-8 -*-
"""한 페이지의 «구조»를 원본과 나란히 본다.

  python tools/dump_page.py 0x177800 2 0 1

줄 수·NUL 개수·제어코드·슬롯 채움을 함께 보여준다.
"""
import io, os, re, struct, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from selz_entry import decode
from pages import split
from diff_ctrl import codes

ISO = os.path.join(ROOT, 'work', 'iso')
OUT = os.path.join(ROOT, 'work', 'out')


def entry(path, M, ei):
    d = open(path, 'rb').read()
    n = struct.unpack_from('<I', d, M)[0]
    offs = [struct.unpack_from('<I', d, M + 4 + i * 4)[0] for i in range(n)]
    a = M + offs[ei]
    b = M + offs[ei + 1] if ei + 1 < n else None
    return decode(bytes(d[a:b]))


def show(raw):
    t, i = [], 0
    while i < len(raw):
        c = raw[i]
        if c == 0x0A:
            t.append('\\n'); i += 1
        elif c == 0x00:
            t.append('<NUL>'); i += 1
        elif 0x81 <= c <= 0x9F or 0xE0 <= c <= 0xEF:
            t.append(bytes(raw[i:i + 2]).decode('cp932', 'replace')); i += 2
        else:
            t.append(chr(c) if 0x20 <= c < 0x7F else '<%02X>' % c); i += 1
    return ''.join(t)


if __name__ == '__main__':
    M = int(sys.argv[1], 16)
    ei = int(sys.argv[2])
    pages = [int(x) for x in sys.argv[3:]] or [0]
    o = entry(os.path.join(ISO, 'SOUL.BNS'), M, ei)
    n = entry(os.path.join(OUT, 'SOUL.BNS'), M, ei)
    po, pn = split(o), split(n)
    out = []
    for p in pages:
        so, bo, do = po[p]
        sn, bn, dn = pn[p]
        ro, rn = o[so:so + bo], n[sn:sn + bn]
        out.append('=== 쪽 %d' % p)
        out.append('  원본  시작 %6d 본문 %4d 패딩 %4d  \\n %2d  NUL %d'
                   % (so, bo, do, ro.count(0x0A), ro.count(0)))
        out.append('  빌드  시작 %6d 본문 %4d 패딩 %4d  \\n %2d  NUL %d'
                   % (sn, bn, dn, rn.count(0x0A), rn.count(0)))
        out.append('  원본 코드: %s' % ' '.join(codes(ro)))
        out.append('  빌드 코드: %s' % ' '.join(codes(rn)))
        out.append('  ---- 원본 ----')
        for ln in show(ro).split('\\n'):
            out.append('    ' + ln)
        out.append('  ---- 빌드 ----')
        for ln in show(rn).split('\\n'):
            out.append('    ' + ln)
    txt = '\n'.join(out)
    io.open(os.path.join(ROOT, 'work', 'pagedump.txt'), 'w',
            encoding='utf-8').write(txt)
    print(txt)
