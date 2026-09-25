# -*- coding: utf-8 -*-
"""한글 BIOS 의 «해당 SJIS 코드 자리»에 실제로 무슨 글리프가 있는지 찍어본다.

  python tools/bios_glyph.py 90CA 8CA5 9357 8E81 96BC 835E

BIOS 0x066000 부터 30B 스트라이드(16x15 1bpp), SJIS 유효코드 순서
  인덱스 = (lead-0x81)*188 + (trail-0x40) - (trail>0x7F)
"""
import os, sys

BIOS_KR = r"D:\hospi\duckstation\bios\SCPH1001K.BIN"
BIOS_JP = r"D:\hospi\duckstation\bios\SCPH1001.BIN"
FONT_AT, STRIDE = 0x066000, 30


HAN_AT = 524                 # ★토발2 실기 검증: 「가」= SJIS 0x889F = 폰트 색인 524


def index(code):
    """SJIS 코드 -> BIOS 폰트 색인.
    ⛔0x8140 부터 «유효코드»를 세는 식은 틀린다(기호·가나 구간에서 BIOS 가 더 건너뛴다).
      한자 구간(0x889F~)만 필요하므로 검증된 기준점에서 센다."""
    lead, tr = code >> 8, code & 0xFF
    n = (lead - 0x88) * 188 + (tr - 0x40) - (1 if tr > 0x7F else 0)
    return HAN_AT + n - 94       # 0x889F 의 n 이 94


def render(path, code):
    d = open(path, 'rb').read()
    off = FONT_AT + index(code) * STRIDE
    g = d[off:off + STRIDE]
    rows = []
    for r in range(15):
        v = (g[r * 2] << 8) | g[r * 2 + 1]
        rows.append(''.join('#' if v & (0x8000 >> c) else '.' for c in range(16)))
    return rows


if __name__ == '__main__':
    codes = [int(x, 16) for x in sys.argv[1:]] or [0x90CA, 0x8CA5, 0x9357]
    for c in codes:
        try:
            jp = bytes([c >> 8, c & 0xFF]).decode('cp932')
        except Exception:
            jp = '?'
        a, b = render(BIOS_KR, c), render(BIOS_JP, c)
        print('== 0x%04X (일본어 원문자 %s)  색인 %d   [왼쪽=한글BIOS  오른쪽=일본BIOS]'
              % (c, jp, index(c)))
        for x, y in zip(a, b):
            print('   %s   %s' % (x, y))
