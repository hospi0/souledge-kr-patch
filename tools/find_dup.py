# -*- coding: utf-8 -*-
"""내가 고친 블록이 «디스크에 몇 벌» 있는지 센다.

게임이 다른 사본을 읽고 있으면 아무리 정확히 고쳐도 화면은 안 바뀐다.
"""
import os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIN = r"F:\hospi\roms\ps roms\Soul Edge (Japan) (Rev 1)\Soul Edge (Japan) (Rev 1)" \
      r"\Soul Edge (Japan) (Rev 1).bin"
OFF, SIZE = 0xF8D80, 251


def count(data, pat, label):
    hits, i = [], 0
    while True:
        i = data.find(pat, i)
        if i < 0:
            break
        hits.append(i); i += 1
        if len(hits) > 20:
            break
    print('%-28s %d벌  %s' % (label, len(hits), [hex(x) for x in hits[:8]]))
    return hits


if __name__ == '__main__':
    bns = open(os.path.join(ROOT, 'work', 'iso', 'SOUL.BNS'), 'rb').read()
    pat = bns[OFF:OFF + 48]
    print('찾는 패턴 = 블록 앞 48 B  %s' % pat[:12].hex())
    count(bns, pat, 'SOUL.BNS 안')
    for f in ('SOULOVL.BNS', 'SOULSYS.BNS', 'SLPS_005.55'):
        p = os.path.join(ROOT, 'work', 'iso', f)
        if os.path.exists(p):
            count(open(p, 'rb').read(), pat, f)
    if os.path.exists(BIN):
        raw = open(BIN, 'rb').read()
        print('원본 .bin %d B' % len(raw))
        count(raw, pat, '원본 디스크 이미지 전체')
    else:
        print('★원본 .bin 을 못 찾음: %s' % BIN)
