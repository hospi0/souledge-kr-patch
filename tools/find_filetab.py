# -*- coding: utf-8 -*-
"""실행파일 안의 «파일 표»를 찾는다.

zenhax 5072: `.BNS` 에는 목차가 없고 이름·오프셋·크기가 **실행파일**에 있다
(US판 SLUS_002.13 기준 0x41B8E). JP판 SLPS_005.55 에서 같은 표를 찾는다.

지문: 짧은 ASCII 이름이 촘촘히 이어지는 구간.
"""
import io, os, re, sys, struct

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAME = re.compile(rb'[A-Za-z0-9_]{3,12}\x00')


if __name__ == '__main__':
    d = open(os.path.join(ROOT, 'work', 'iso', 'SLPS_005.55'), 'rb').read()
    # 4KB 창마다 «이름처럼 생긴 것» 개수
    W = 0x400
    bins = []
    for a in range(0, len(d) - W, W):
        n = len(NAME.findall(d[a:a + W]))
        if n >= 12:
            bins.append((n, a))
    bins.sort(reverse=True)
    out = ['이름 밀집 구간 상위 (창 0x400)']
    for n, a in bins[:12]:
        out.append('  파일 0x%06X (RAM 0x%08X)  이름 %d개' % (a, 0x80010000 + a - 0x800, n))
        names = [m.group().rstrip(b'\x00').decode('ascii') for m in NAME.finditer(d[a:a + W])]
        out.append('     ' + ' '.join(names[:14]))
    io.open(os.path.join(ROOT, 'work', 'filetab.txt'), 'w', encoding='utf-8').write('\n'.join(out))
    print('\n'.join(out[:10]))
