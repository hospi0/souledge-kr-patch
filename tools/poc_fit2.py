# -*- coding: utf-8 -*-
"""PoC — «해제 길이»와 «압축 길이»를 둘 다 원본에 맞춘다.

★실패 이력
  1) 압축만 짧게 넣음(236/251) -> 글자 전무. 뒤 데이터 시작점이 밀린 듯.
  2) 꼬리 공백으로 압축 길이만 맞춤 -> 해제가 445 B (원본 293 B). 버퍼 넘침.
  ⇒ **해제 길이 = 원본 해제 길이**, **압축 길이 = 원본 압축 길이** 둘 다 맞춘다.

압축 길이를 늘릴 땐 매치를 리터럴로 «되돌려» 크기를 키운다(내용은 그대로).
"""
import io, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, r"C:\claude\project\tobal2-kr-patch\tools")
from selz import decompress
from selz_enc import find, MAXLEN
from poc_taki import enc_kr, to_kr
import poc_taki2


def tokens(data, downgrade=0):
    """토큰 열. downgrade 개수만큼 매치를 리터럴로 되돌려 크기를 키운다."""
    toks, pos, n = [], 0, 0
    while pos < len(data):
        l, dist = find(data, pos)
        if l >= 2 and n >= downgrade:
            toks.append((0, (l << 11) | dist)); pos += l
        else:
            if l >= 2:
                n += 1
            toks.append((1, data[pos])); pos += 1
    toks.append((0, 0x0001))
    return toks


def pack(toks):
    out = bytearray()
    for a in range(0, len(toks), 7):
        grp = toks[a:a + 7]
        fl = 0
        for k, (kind, _) in enumerate(grp):
            if kind:
                fl |= 1 << k
        out.append(fl)
        for kind, val in grp:
            if kind:
                out.append(val)
            else:
                out.append((val >> 8) & 0xFF); out.append(val & 0xFF)
    return bytes(out)


def fit(raw, size):
    lo, hi = 0, 400
    best = None
    for dg in range(0, 400):
        p = pack(tokens(raw, dg))
        if len(p) == size:
            return p
        if len(p) < size and (best is None or len(p) > len(best)):
            best = p
        if len(p) > size:
            break
    return best


if __name__ == '__main__':
    d = bytearray(open(os.path.join(ROOT, 'work', 'iso', 'SOUL.BNS'), 'rb').read())
    jobs = []
    jp1 = decompress(bytes(d[0xF8D80:0xF8D80 + 251]))
    jobs.append((0xF8D80, 251, len(jp1), enc_kr(to_kr(jp1.decode('cp932'))), 'page1'))
    jobs.append((0xF8E95, 382, 438, enc_kr(poc_taki2.KR), 'page2'))

    for off, csize, dsize, raw, tag in jobs:
        raw = raw[:dsize] + b'\x20' * max(0, dsize - len(raw))   # 해제 길이 맞춤
        p = fit(raw, csize)
        print('%s  해제 %d B (원본 %d) / 압축 %d B (자리 %d) %s'
              % (tag, len(raw), dsize, len(p), csize,
                 '★정확' if len(p) == csize else '⚠'))
        d[off:off + csize] = p + bytes(csize - len(p))
    open(os.path.join(ROOT, 'work', 'SOUL_KR.BNS'), 'wb').write(bytes(d))
    print('-> work/SOUL_KR.BNS')
