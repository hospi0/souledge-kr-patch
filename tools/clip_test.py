# -*- coding: utf-8 -*-
"""가설: 화면이 글리프의 «윗줄»을 잘라 먹는다.

판정: 「부」에서 윗 n줄을 지운 모양이 「무」와 같은가?
      (같으면 글자표 매핑은 정상이고, 잘림이 원인이다)
"""
import sys

sys.path.insert(0, r"C:\claude\project\tobal2-kr-patch\tools")
sys.path.insert(0, r"C:\claude\project\souledge-kr-patch\tools")
import build_bios_kr as K
from bios_glyph import render, BIOS_KR

PAIRS = [('부', '무'), ('루', '두'), ('불', '물'), ('본', '몬'),
         ('류', '듀'), ('족', '쪽'), ('발', '말'), ('병', '명')]


def rows(ch):
    return render(BIOS_KR, K.code_of(ch))


if __name__ == '__main__':
    for a, b in PAIRS:
        ra, rb = rows(a), rows(b)
        hit = None
        for n in (1, 2):
            if ra[n:] + ['.' * 16] * n == rb:
                hit = ('윗 %d줄 잘림' % n); break
            if ra[n:] == rb[n:]:
                hit = ('윗 %d줄만 다름' % n); break
        print('%s vs %s : %s' % (a, b, hit or '다름(잘림으로 설명 안 됨)'))
    print()
    a, b = rows('부'), rows('무')
    print('   부              무')
    for x, y in zip(a, b):
        print('   %s   %s' % (x, y))
