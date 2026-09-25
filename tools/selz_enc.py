# -*- coding: utf-8 -*-
"""Soul Edge 텍스트 압축기 — 해제기(`selz.py`)의 역.

형식
  · 플래그 1바이트 = 토큰 7개 (비트7 미사용), LSB 우선, 비트 1 = 리터럴
  · 매치 = 빅엔디안 u16 : 길이 = v>>11 (2~31), 거리 = v & 0x7FF (1~2047)
  · 길이 0 = 종단
"""
import io, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAXLEN, MAXDIST = 31, 2047


def find(data, pos, win_start=0):
    """가장 긴 매치 (길이, 거리). 없으면 (0,0)."""
    best_l, best_d = 0, 0
    lo = max(win_start, pos - MAXDIST)
    limit = min(MAXLEN, len(data) - pos)
    if limit < 2:
        return 0, 0
    for start in range(pos - 1, lo - 1, -1):
        l = 0
        while l < limit and data[start + l % (pos - start)] == data[pos + l]:
            l += 1
        if l > best_l:
            best_l, best_d = l, pos - start
            if l == limit:
                break
    return (best_l, best_d) if best_l >= 2 else (0, 0)


def compress(data, terminate=True):
    out = bytearray()
    toks = []
    pos = 0
    while pos < len(data):
        l, dist = find(data, pos)
        if l >= 2:
            toks.append((0, (l << 11) | dist))
            pos += l
        else:
            toks.append((1, data[pos]))
            pos += 1
    if terminate:
        toks.append((0, 0x0001))          # 길이 0 = 종단
    for a in range(0, len(toks), 7):
        grp = toks[a:a + 7]
        fl = 0
        for k, (kind, val) in enumerate(grp):
            if kind:
                fl |= 1 << k
        out.append(fl)
        for kind, val in grp:
            if kind:
                out.append(val)
            else:
                out.append((val >> 8) & 0xFF)
                out.append(val & 0xFF)
    return bytes(out)


if __name__ == '__main__':
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from selz import decompress
    d = open(os.path.join(ROOT, 'work', 'iso', 'SOUL.BNS'), 'rb').read()
    orig = d[0xF8D80:0xF8D80 + 251]
    dec = decompress(orig)
    enc = compress(dec)
    again = decompress(enc)
    print('원본 압축 %d B / 해제 %d B' % (len(orig), len(dec)))
    print('내 압축 %d B  왕복 %s' % (len(enc), '일치 ★' if again == dec else '불일치'))
