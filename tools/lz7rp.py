# -*- coding: utf-8 -*-
"""링 쓰기 시작 위치(rp0)를 훑는다.

단서: 앞선 매치 오프셋이 «출력 위치 + 약 2048» 을 따라간다
      (24->2052, 96->2076, 117->2100, 136->2122)
  ⇒ 링 쓰기 포인터가 0 이 아니라 2048 근처에서 시작한다.
"""
import io, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lz7 import dec

if __name__ == '__main__':
    d = open(os.path.join(ROOT, 'work', 'iso', 'SOUL.BNS'), 'rb').read()
    blob = d[0xF8D80:0xF8D80 + 0x3400]
    ram = open(os.path.join(ROOT, 'work', 'ram_3.bin'), 'rb').read()
    anchor = '天賦古砕流'.encode('cp932')
    j = ram.find(anchor)
    best = []
    for rp0 in range(0x7C0, 0x840):
        for add in (2, 3):
            o = dec(blob, mode='ring', ring_init=0x20, rp0=rp0, addlen=add)
            i = o.find(anchor)
            if i < 0:
                continue
            m = 0
            while i + m < len(o) and j + m < len(ram) and o[i + m] == ram[j + m]:
                m += 1
            k = 0
            while i - k - 1 >= 0 and j - k - 1 >= 0 and o[i - k - 1] == ram[j - k - 1]:
                k += 1
            best.append((m + k, rp0, add, i, o))
    best.sort(reverse=True, key=lambda t: t[0])
    out = ['rp0 훑기 결과 상위']
    for sc, rp0, add, i, o in best[:6]:
        out.append('  연속 %5d B   rp0=0x%03X len+%d  (출력 %d B)' % (sc, rp0, add, len(o)))
    if best:
        sc, rp0, add, i, o = best[0]
        out.append('--- 출력 ---')
        out.append(o[max(0, i - 300):i + 300].decode('cp932', 'replace').replace('\n', ' | '))
    io.open(os.path.join(ROOT, 'work', 'lz7rp.txt'), 'w', encoding='utf-8').write('\n'.join(out))
    print('\n'.join(out[:7]))
