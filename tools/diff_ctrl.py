# -*- coding: utf-8 -*-
"""빌드된 바이트의 «제어코드 열»을 원본과 정확히 대조한다.

  python tools/diff_ctrl.py 0x177800 2

제어코드는 본문 안에 ASCII 로 박혀 있다(W7W0 · BW1 · +y4 · h13 …).
번역문 바로 뒤에 ASCII 숫자가 오면 `W10` 이 `W101…` 로 읽힐 수 있다 —
그런 «붙어버린» 자리를 찾는다.
"""
import io, os, re, struct, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from selz_entry import decode
from pages import split

ISO = os.path.join(ROOT, 'work', 'iso')
OUT = os.path.join(ROOT, 'work', 'out')


def entry(path, M, ei):
    d = open(path, 'rb').read()
    n = struct.unpack_from('<I', d, M)[0]
    offs = [struct.unpack_from('<I', d, M + 4 + i * 4)[0] for i in range(n)]
    a = M + offs[ei]
    b = M + offs[ei + 1] if ei + 1 < n else None
    return decode(bytes(d[a:b]))


CTRL = re.compile(r'[BE]?W\d+|[+-][xy]\d+|h\d+')


def codes(b):
    """본문 안의 «진짜» 제어코드만.

    ⛔바이트를 그냥 ASCII 로 훑으면 2바이트 글자의 «뒤바이트»까지 주워 잡음이 된다.
      SJIS 를 건너뛰며 ASCII 구간만 모은 뒤 제어코드 문법으로 걸러야 한다.
    """
    out, run, i, n = [], '', 0, len(b)
    while i < n:
        c = b[i]
        if 0x81 <= c <= 0x9F or 0xE0 <= c <= 0xEF:
            if run:
                out += CTRL.findall(run); run = ''
            i += 2
        elif 0x20 <= c < 0x7F:
            run += chr(c); i += 1
        else:
            if run:
                out += CTRL.findall(run); run = ''
            i += 1
    if run:
        out += CTRL.findall(run)
    return out


if __name__ == '__main__':
    M = int(sys.argv[1], 16)
    ei = int(sys.argv[2]) if len(sys.argv) > 2 else 2
    o = entry(os.path.join(ISO, 'SOUL.BNS'), M, ei)
    n = entry(os.path.join(OUT, 'SOUL.BNS'), M, ei)
    po, pn = split(o), split(n)
    print('원본 %d B / 빌드 %d B  페이지 %d / %d' % (len(o), len(n), len(po), len(pn)))
    lines = []
    bad = 0
    for i in range(min(len(po), len(pn))):
        so, bo, _ = po[i]
        sn, bn, _ = pn[i]
        co, cn = codes(o[so:so + bo]), codes(n[sn:sn + bn])
        if co != cn:
            bad += 1
            lines.append('★쪽 %d  원본 %d개 / 빌드 %d개' % (i, len(co), len(cn)))
            lines.append('   원본: %s' % ' '.join(co))
            lines.append('   빌드: %s' % ' '.join(cn))
    txt = '\n'.join(lines) if lines else '제어코드 열 전부 일치'
    io.open(os.path.join(ROOT, 'work', 'ctrldiff.txt'), 'w',
            encoding='utf-8').write(txt)
    print('제어코드가 다른 쪽: %d개' % bad)
    print(txt[:3000])
