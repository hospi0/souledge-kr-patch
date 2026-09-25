# -*- coding: utf-8 -*-
"""PoC — 블록을 «원본과 정확히 같은 크기»로 채워 넣는다.

★블록이 짧으면 뒤에 이어지는 데이터의 시작점이 밀린다. 게임이 스트림을 죽 따라 읽으면
  그 뒤가 전부 어긋난다(실기 2026-08-29: 글자가 하나도 안 나왔다).
  ⇒ 꼬리에 공백을 덧붙여 «압축 결과 길이 = 원본 길이» 로 맞춘다.
"""
import io, os, struct, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, r"C:\claude\project\tobal2-kr-patch\tools")
from selz import decompress
from selz_enc import compress
from poc_taki import enc_kr, to_kr
import poc_taki2

BLOCKS = [(0xF8D80, 251, 'page1'), (0xF8E95, 382, 'page2')]


def fit(raw, size):
    """꼬리에 공백을 더해 압축 결과를 정확히 size 로 맞춘다."""
    best = None
    for pad in range(0, 400):
        p = compress(raw + b'\x20' * pad)
        if len(p) == size:
            return p, pad
        if len(p) < size and (best is None or len(p) > len(best[0])):
            best = (p, pad)
    return best if best else (compress(raw), 0)


if __name__ == '__main__':
    d = bytearray(open(os.path.join(ROOT, 'work', 'iso', 'SOUL.BNS'), 'rb').read())

    jp1 = decompress(bytes(d[0xF8D80:0xF8D80 + 251])).decode('cp932')
    raw1 = enc_kr(to_kr(jp1))
    raw2 = enc_kr(poc_taki2.KR)

    for (off, size, tag), raw in zip(BLOCKS, (raw1, raw2)):
        p, pad = fit(raw, size)
        ok = len(p) == size
        print('%s  한글 %d B (+공백 %d) -> 압축 %d B / 자리 %d B  %s'
              % (tag, len(raw), pad, len(p), size, '★정확' if ok else '⚠부족'))
        if len(p) <= size:
            d[off:off + size] = p + bytes(size - len(p))
    open(os.path.join(ROOT, 'work', 'SOUL_KR.BNS'), 'wb').write(bytes(d))
    print('-> work/SOUL_KR.BNS')
