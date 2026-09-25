# -*- coding: utf-8 -*-
"""«페이지별 압축 오프셋 표» 를 올바른 코덱으로 다시 찾는다.

★앞선 탐색은 «길이0=제어» 라는 틀린 코덱으로 계산한 값을 뒤졌다 — 못 찾은 게 당연.
지금은 길이0=32 로 고쳤으므로 페이지 경계의 «압축 바이트 위치» 를 정확히 뽑을 수 있다.
"""
import io, os, struct, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pages import split

A, B = 0xF8D80, 0xFBF34
MEMBER = 0xF4000


def trace(src):
    """출력위치 -> 그 바이트를 만든 토큰이 시작하는 입력위치"""
    out, at = bytearray(), {}
    i, n = 0, len(src)
    while i < n:
        fl = src[i]; i += 1
        for _ in range(7):
            if i >= n:
                break
            tok = i
            if fl & 1:
                at.setdefault(len(out), tok)
                out.append(src[i]); i += 1
            else:
                if i + 1 >= n:
                    break
                v = (src[i] << 8) | src[i + 1]; i += 2
                ln, dist = v >> 11, v & 0x7FF
                if ln == 0:
                    ln = 32
                at.setdefault(len(out), tok)
                for _ in range(ln):
                    out.append(out[-dist] if 0 < dist <= len(out) else 0x20)
            fl >>= 1
    return bytes(out), at


def hunt(data, seq, label, base=0, need=3):
    got = []
    for w, endian in ((2, '<H'), (2, '>H'), (4, '<I'), (4, '>I')):
        vals = seq[:need]
        if any(v >= (1 << (8 * w)) for v in vals):
            continue
        pat = b''.join(struct.pack(endian, v) for v in vals)
        i = 0
        while True:
            i = data.find(pat, i)
            if i < 0:
                break
            got.append('   %s  %s @0x%X' % (label, endian, base + i))
            i += 1
            if len(got) > 8:
                return got
    return got


if __name__ == '__main__':
    d = open(os.path.join(ROOT, 'work', 'iso', 'SOUL.BNS'), 'rb').read()
    out, at = trace(d[A:B])
    pg = split(out)
    starts = [p[0] for p in pg]
    ins = [at.get(s, -1) for s in starts]
    print('페이지 %d개' % len(pg))
    print('출력 시작 앞10: %s' % starts[:10])
    print('압축 시작 앞10: %s' % ins[:10])

    cand = {
        '압축(항목기준)': ins,
        '압축(멤버기준)': [(A - MEMBER) + x for x in ins],
        '압축(파일기준)': [A + x for x in ins],
        '출력 오프셋': starts,
        '출력/2': [x // 2 for x in starts],
    }
    exe = open(os.path.join(ROOT, 'work', 'iso', 'SLPS_005.55'), 'rb').read()
    res = []
    for lab, seq in cand.items():
        if any(v < 0 for v in seq[:3]):
            continue
        res += hunt(d, seq, lab + ' @SOUL.BNS')
        res += hunt(exe, seq, lab + ' @SLPS')
    txt = '\n'.join(res) if res else '★배열로는 못 찾음'
    print(txt)
    io.open(os.path.join(ROOT, 'work', 'pagetab2.txt'), 'w', encoding='utf-8').write(
        '출력 %s\n압축 %s\n\n%s' % (starts[:20], ins[:20], txt))
