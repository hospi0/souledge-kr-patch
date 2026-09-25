# -*- coding: utf-8 -*-
"""해제 결과를 RAM 정답지와 «바이트 단위»로 대조해 오프셋 기준점을 확정한다."""
import io, os, sys, itertools

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lz7 import dec


def align_score(o, ram, anchor):
    """정답지의 anchor 를 기준으로 앞뒤를 맞춰 «일치 바이트 수»를 센다."""
    i = o.find(anchor)
    j = ram.find(anchor)
    if i < 0 or j < 0:
        return 0, -1, -1
    # 뒤로 얼마나 이어지나
    n = 0
    while i + n < len(o) and j + n < len(ram) and o[i + n] == ram[j + n]:
        n += 1
    # 앞으로
    m = 0
    while i - m - 1 >= 0 and j - m - 1 >= 0 and o[i - m - 1] == ram[j - m - 1]:
        m += 1
    return m + n, i, j


if __name__ == '__main__':
    d = open(os.path.join(ROOT, 'work', 'iso', 'SOUL.BNS'), 'rb').read()
    blob = d[0xF8D80:0xF8D80 + 0x3400]
    ram = open(os.path.join(ROOT, 'work', 'ram_3.bin'), 'rb').read()
    anchor = '天賦古砕流'.encode('cp932')
    res = []
    for mode, ri, rp0, add in itertools.product(
            ('ring', 'ringback', 'back'), (0x20, 0x00, 0xFF),
            (0xFEE, 0xFF0, 0xFFF, 0, 1, 0xFEF), (2, 3)):
        o = dec(blob, mode=mode, ring_init=ri, rp0=rp0, addlen=add)
        sc, i, j = align_score(o, ram, anchor)
        if sc:
            res.append((sc, mode, ri, rp0, add, i, j, o))
    res.sort(reverse=True, key=lambda t: t[0])
    out = ['조합 %d개 중 정답지와 이어지는 길이 상위' % len(res)]
    for sc, mode, ri, rp0, add, i, j, o in res[:6]:
        out.append('  연속 %5d B  %-8s ring=0x%02X rp0=0x%X len+%d' % (sc, mode, ri, rp0, add))
    if res:
        sc, mode, ri, rp0, add, i, j, o = res[0]
        out.append('--- 최고 조합 출력 (정답지 기준 앞뒤) ---')
        out.append(o[max(0, i - 200):i + 300].decode('cp932', 'replace').replace('\n', ' | '))
        out.append('--- 정답지 ---')
        out.append(ram[max(0, j - 200):j + 300].decode('cp932', 'replace').replace('\n', ' | '))
    io.open(os.path.join(ROOT, 'work', 'lz7tune.txt'), 'w', encoding='utf-8').write('\n'.join(out))
    print('\n'.join(out[:8]))
