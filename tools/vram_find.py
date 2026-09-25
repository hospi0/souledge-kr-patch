# -*- coding: utf-8 -*-
"""VRAM 의 글자 구간 픽셀이 «RAM 어딘가»에 그대로 있는지 찾는다.

  python tools/vram_find.py

있으면 그 그림은 «해제된 채 RAM 에 있는 이미지»다 → 디스크에서 원본을 찾을 수 있다.
없으면 프레임버퍼에 직접 그린 것(폰트·벡터)이라 그림 교체가 훨씬 어렵다.
"""
import os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BLOB = os.path.join(ROOT, 'work', 'sav', 'blob_1_3818530.bin')
VOFF = 0x200000
W = 1024


def vram_row(d, x, y, n):
    base = VOFF + y * W * 2 + x * 2
    return d[base:base + n * 2]


if __name__ == '__main__':
    d = open(BLOB, 'rb').read()
    ram = d[:VOFF]
    print('RAM %d B / VRAM %d B' % (len(ram), len(d) - VOFF))

    # 글자가 굵게 지나가는 줄 몇 개를 뽑아 RAM 에서 찾는다
    tries = [(20, 30), (20, 40), (40, 60), (20, 150), (40, 160)]
    for x, y in tries:
        pat = vram_row(d, x, y, 24)          # 48 B
        if pat.count(0) > 40:
            print('(%d,%d) 거의 검정 — 건너뜀' % (x, y))
            continue
        i = ram.find(pat)
        print('(%3d,%3d) %s  RAM 에서 %s'
              % (x, y, pat[:12].hex(), ('0x%X' % i) if i >= 0 else '없음'))
    # 4bpp/8bpp 로 저장돼 있을 수도 있다 — 검정 아닌 픽셀의 «패턴»만 비교
    print()
    print('VRAM 글자 구간 표본(16bpp) 첫 줄:')
    print('  ', vram_row(d, 16, 32, 16).hex(' '))
