# -*- coding: utf-8 -*-
"""«2바이트 글자의 뒤바이트»가 제어문자로 오독될 수 있는 자리를 찾는다.

  python tools/find_falsectrl.py 0x177800 2

제어코드는 본문에 ASCII 로 박혀 있다(W7W0 · BW1 · +y4 · h13).
한글 코드의 뒤바이트가 `W`(0x57)·`B`(0x42)·`E`(0x45)·`h`(0x68)·`+`·`-` 이고
바로 뒤에 ASCII 가 오면, SJIS 를 모르는 파서는 그걸 «새 제어코드»로 읽는다.
원본(일본어)에는 없고 내 빌드(한글)에만 생기는 자리를 뽑는다.
"""
import io, os, re, struct, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from selz_entry import decode
from pages import split

ISO = os.path.join(ROOT, 'work', 'iso')
OUT = os.path.join(ROOT, 'work', 'out')
TRIG = set(b'WBEh+-')


def entry(path, M, ei):
    d = open(path, 'rb').read()
    n = struct.unpack_from('<I', d, M)[0]
    offs = [struct.unpack_from('<I', d, M + 4 + i * 4)[0] for i in range(n)]
    a = M + offs[ei]
    b = M + offs[ei + 1] if ei + 1 < n else None
    return decode(bytes(d[a:b]))


def hits(b):
    """(위치, 뒤바이트, 이어지는 ASCII) — 오독 가능 자리"""
    out, i, n = [], 0, len(b)
    while i < n:
        c = b[i]
        if 0x81 <= c <= 0x9F or 0xE0 <= c <= 0xEF:
            if i + 1 < n and b[i + 1] in TRIG:
                j = i + 2
                run = ''
                while j < n and 0x20 <= b[j] < 0x7F:
                    run += chr(b[j]); j += 1
                if run and re.match(r'^\d', run):
                    out.append((i, chr(b[i + 1]), run[:8],
                                bytes(b[i:i + 2]).decode('cp932', 'replace')))
            i += 2
        else:
            i += 1
    return out


if __name__ == '__main__':
    M = int(sys.argv[1], 16)
    ei = int(sys.argv[2]) if len(sys.argv) > 2 else 2
    o = entry(os.path.join(ISO, 'SOUL.BNS'), M, ei)
    n = entry(os.path.join(OUT, 'SOUL.BNS'), M, ei)
    ho, hn = hits(o), hits(n)
    print('오독 가능 자리 — 원본 %d곳 / 빌드 %d곳' % (len(ho), len(hn)))
    po, pn = split(o), split(n)

    def page_of(pg, off):
        for i, (s, b, p) in enumerate(pg):
            if s <= off < s + b + p:
                return i
        return -1
    lines = []
    for off, t, run, ch in hn:
        lines.append('쪽 %2d  0x%X  «%s» 뒤바이트 %r + ASCII %r'
                     % (page_of(pn, off), off, ch, t, run))
    txt = '\n'.join(lines)
    io.open(os.path.join(ROOT, 'work', 'falsectrl.txt'), 'w',
            encoding='utf-8').write(txt)
    print(txt[:2500])
