# -*- coding: utf-8 -*-
"""스트림 시작점을 확정한다 — «플래그가 놓여야 할 자리»로 역산.

손으로 확인한 플래그 위치(파일 절대 오프셋):
    0xF8E95 ef / 0xF8E9E ff / 0xF8EA6 f7 / 0xF8EAF ff
어느 시작점에서 7토큰 규칙으로 읽어야 저 자리에 플래그가 떨어지는지 본다.
"""
import io, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NEED = [0xF8E95, 0xF8E9E, 0xF8EA6, 0xF8EAF]


def flag_positions(d, start, upto):
    """7토큰 규칙으로 읽으며 플래그 바이트의 절대 위치를 모은다."""
    pos = []
    i = start
    while i < upto:
        pos.append(i)
        fl = d[i]; i += 1
        for _ in range(7):
            if i >= upto:
                break
            if fl & 1:
                i += 1
            else:
                i += 2
            fl >>= 1
    return pos


if __name__ == '__main__':
    d = open(os.path.join(ROOT, 'work', 'iso', 'SOUL.BNS'), 'rb').read()
    out = []
    hits = []
    for s in range(0xF8D00, 0xF8E96):
        p = set(flag_positions(d, s, 0xF8EC0))
        n = sum(1 for x in NEED if x in p)
        if n == len(NEED):
            hits.append(s)
    out.append('플래그 4자리를 모두 맞추는 시작점 %d개' % len(hits))
    out.append('  %s' % [hex(x) for x in hits[:20]])
    out.append('항목표가 가리키는 시작 0xF8D80 포함? %s' % (0xF8D80 in hits))
    io.open(os.path.join(ROOT, 'work', 'lz7start.txt'), 'w', encoding='utf-8').write('\n'.join(out))
    print('\n'.join(out))
