# -*- coding: utf-8 -*-
"""해제 결과가 «어디서부터 깨지는지» 구간별로 잰다.

내 디코더가 뒤로 갈수록 어긋나면 재압축은 반드시 깨진다.
판정: 512 B 창마다 «올바른 SJIS/ASCII 비율».
"""
import io, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from selz_entry import decode

A, B = 0xF8D80, 0xFBF34
WIN = 512


def score(b):
    """텍스트다움: 유효 2바이트 SJIS + 인쇄가능 ASCII 비율"""
    ok, i = 0, 0
    while i < len(b):
        c = b[i]
        if 0x20 <= c < 0x7F or c in (0x0A, 0x00):
            ok += 1; i += 1
        elif (0x81 <= c <= 0x9F or 0xE0 <= c <= 0xEF) and i + 1 < len(b) \
                and 0x40 <= b[i + 1] <= 0xFC and b[i + 1] != 0x7F:
            ok += 2; i += 2
        else:
            i += 1
    return ok / max(1, len(b))


if __name__ == '__main__':
    d = open(os.path.join(ROOT, 'work', 'iso', 'SOUL.BNS'), 'rb').read()
    out, ctrl = decode(d[A:B])
    lines = ['해제 %d B — 512 B 창마다 «텍스트다움» 비율' % len(out)]
    bad = None
    for k in range(0, len(out), WIN):
        s = score(out[k:k + WIN])
        bar = '#' * int(s * 40)
        lines.append('  %6d  %5.1f%%  %s' % (k, s * 100, bar))
        if s < 0.75 and bad is None and k > 0:
            bad = k
    lines.append('')
    lines.append('처음으로 무너지는 구간: %s' % ('없음' if bad is None else '0x%X (%d)' % (bad, bad)))
    txt = '\n'.join(lines)
    io.open(os.path.join(ROOT, 'work', 'quality.txt'), 'w', encoding='utf-8').write(txt)
    print(txt[:4000])
