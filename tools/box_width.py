# -*- coding: utf-8 -*-
"""원문 줄의 «진짜» 폭을 일본어 BIOS 글리프로 재서 상자 폭을 확정한다.

  python tools/box_width.py

★한글 BIOS 로 일본어 글리프 폭을 재면 안 된다 — 한자 구간이 한글로 바뀌어 있다.
  원문은 «일본 BIOS»(SCPH1001.BIN)로 재야 실제 폭이 나온다.
"""
import io, os, sys, collections, functools

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_se import rows_of, SPLIT
from glyph_width import index

JP_BIOS = r"D:\hospi\duckstation\bios\SCPH1001.BIN"
FONT_AT, STRIDE = 0x066000, 30
_d = open(JP_BIOS, 'rb').read()


@functools.lru_cache(maxsize=None)
def ink_jp(code):
    i = index(code)
    if i < 0 or FONT_AT + (i + 1) * STRIDE > len(_d):
        return 8
    off = FONT_AT + i * STRIDE
    m = 0
    for r in range(15):
        v = (_d[off + r * 2] << 8) | _d[off + r * 2 + 1]
        if v:
            m = max(m, 16 - (v & -v).bit_length() + 1)
    return m + 1 if m else 6


def px_jp(t):
    import re
    t = re.sub(r'\{\d+\}', '', t)
    w = 0
    for ch in t:
        if ch == '\n':
            continue
        if ch.isascii():
            w += 8 if ch != ' ' else 6
            continue
        b = ch.encode('cp932', 'replace')
        w += ink_jp((b[0] << 8) | b[1]) if len(b) == 2 else 16
    return w


if __name__ == '__main__':
    h = collections.Counter()
    top = []
    for dirp in SPLIT:
        if not os.path.isdir(dirp):
            continue
        for fn in sorted(os.listdir(dirp)):
            if not fn.endswith('.tsv'):
                continue
            for r in rows_of(os.path.join(dirp, fn)):
                if r.get('종류') != '책':
                    continue
                for k, ln in enumerate(r['원문'].split('|')):
                    if ln.strip():
                        w = px_jp(ln)
                        h[w] += 1
                        top.append((w, fn, r['번호'], k, ln))
    tot = sum(h.values())
    top.sort(reverse=True)
    print('원문 책 줄 %d개' % tot)
    print('폭 상위 12줄:')
    for w, fn, no, k, ln in top[:12]:
        print('  %3dpx  %s #%s L%d  %s' % (w, fn, no, k, ln[:44]))
    acc = 0
    for w in sorted(h, reverse=True):
        acc += h[w]
        if acc >= 20:
            print()
            print('★20줄 이상 나타나는 최대 폭 = %d px' % w)
            break
    print('최대 %d px / 상위 1%% 지점 %d px'
          % (max(h), sorted(h, reverse=True)[max(0, int(len(h) * 0.02))]))
