# -*- coding: utf-8 -*-
"""리터럴로 «정렬»을 검증한다.

매치 공식이 아직 없어도, 길이만 맞으면 출력 위치는 정확히 진행한다.
  · 길이 = v >> 11 (5비트) 로 고정
  · 리터럴은 반드시 정답지(RAM)와 같아야 한다
RAM 시작점을 훑어 «리터럴 일치율 100%» 인 자리를 찾는다.
"""
import io, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
START = 0xF8D80


def walk(d, ram, s, ntok=400):
    """리터럴 일치 개수 / 전체 리터럴 수"""
    i = START
    p = s
    ok = tot = 0
    n = 0
    while n < ntok and i < START + 0x1000 and p < len(ram) - 40:
        fl = d[i]; i += 1
        for _ in range(7):
            n += 1
            if n > ntok:
                break
            if fl & 1:
                tot += 1
                if d[i] == ram[p]:
                    ok += 1
                i += 1
                p += 1
            else:
                v = (d[i] << 8) | d[i + 1]; i += 2
                p += (v >> 11)
            fl >>= 1
    return ok, tot


if __name__ == '__main__':
    d = open(os.path.join(ROOT, 'work', 'iso', 'SOUL.BNS'), 'rb').read()
    ram = open(os.path.join(ROOT, 'work', 'ram_3.bin'), 'rb').read()
    best = []
    for s in range(0x12F000, 0x131800):
        ok, tot = walk(d, ram, s, ntok=200)
        if tot and ok / tot > 0.55:
            best.append((ok / tot, ok, tot, s))
    best.sort(reverse=True)
    out = ['리터럴 일치율 상위 (길이 = v>>11 가정)']
    for r, ok, tot, s in best[:8]:
        out.append('  %5.1f%%  %3d/%3d   RAM 시작 0x%X' % (r * 100, ok, tot, s))
    if not best:
        out.append('  55% 넘는 자리 없음 — 길이 가정이 틀렸을 수 있다')
    io.open(os.path.join(ROOT, 'work', 'align2.txt'), 'w', encoding='utf-8').write('\n'.join(out))
    print('\n'.join(out[:10]))
