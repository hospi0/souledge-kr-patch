# -*- coding: utf-8 -*-
"""토큰 구조를 안 건드리고 «바꿀 수 있는 글자»가 몇 %인지 페이지별로 실측한다.

재압축은 실기에서 전멸했다(원문 그대로 재압축해도 빈칸+크래시).
남은 방식은 «토큰 자리·크기는 그대로, 값만 교체»뿐이다:
  리터럴 1B  -> 값 자유
  매치  2B  -> 길이 고정, 거리는 자유 (그 L바이트가 앞에 있으면)
가장 안전한 하한 = «두 바이트가 모두 리터럴인 글자» 비율.
"""
import io, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from selz_entry import decode
from retarget import parse
from pages import split

A, B = 0xF8D80, 0xFBF34


def lit_positions(src):
    toks, n = parse(src)
    lit = bytearray(n)
    for kind, ip, op, ln in toks:
        if kind == 'L':
            lit[op] = 1
    return lit


if __name__ == '__main__':
    d = open(os.path.join(ROOT, 'work', 'iso', 'SOUL.BNS'), 'rb').read()
    src = d[A:B]
    out = decode(src)
    lit = lit_positions(src)
    pg = split(out)

    tot_c = tot_free = 0
    rows = []
    for i, (s, body, pad) in enumerate(pg):
        if body < 40:
            continue
        c = free = 0
        p = s
        while p < s + body:
            b = out[p]
            if 0x81 <= b <= 0x9F or 0xE0 <= b <= 0xEF:
                c += 1
                if lit[p] and lit[p + 1]:
                    free += 1
                p += 2
            else:
                p += 1
        tot_c += c; tot_free += free
        rows.append((i, body, c, free, 100.0 * free / max(1, c)))

    lines = ['페이지별 «두 바이트 모두 리터럴» 글자 비율 (본문 40B 이상만)']
    lines.append('페이지  본문B  글자수  바꿀수있음   비율')
    for r in rows:
        lines.append('  %3d %6d %7d %10d  %5.1f%%' % r)
    lines.append('')
    lines.append('합계: 글자 %d개 중 %d개 (%.1f%%)'
                 % (tot_c, tot_free, 100.0 * tot_free / max(1, tot_c)))
    lo = [r for r in rows if r[4] < 70]
    lines.append('70%% 미만 페이지: %d개 / %d개' % (len(lo), len(rows)))
    txt = '\n'.join(lines)
    io.open(os.path.join(ROOT, 'work', 'freeratio.txt'), 'w', encoding='utf-8').write(txt)
    print(txt[:2600])
