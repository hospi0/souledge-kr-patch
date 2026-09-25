# -*- coding: utf-8 -*-
"""번역 줄이 «원본 페이지 폭»을 넘는지 잰다.

  python tools/check_lines.py

★2026-08-30 실기: 줄이 길어 자동 줄바꿈이 일어나면 줄 수가 늘고,
  넘친 내용이 책 가운데로 밀려나며(「|v|v|v|」) 페이지가 여러 번 끊어 나온다.
폰트는 BIOS 16x15 비례 배치 — 전각은 1칸, 반각(ASCII)은 대략 반칸으로 센다.
"""
import io, os, sys, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_se import rows_of, SPLIT, restore

CTRLCH = set('WBEhxy+-0123456789')


def width(t):
    """제어코드를 뺀 표시 폭 (전각 1 · 반각 0.5)"""
    w = 0.0
    for ch in t:
        if ch == '\n':
            continue
        w += 0.5 if ch.isascii() else 1.0
    return w


def strip_ctrl(t):
    """`{n}` 을 지운 상태로 폭을 잰다 — 제어코드는 안 그려진다"""
    import re
    return re.sub(r'\{\d+\}', '', t)


if __name__ == '__main__':
    rows = []
    for dirp in SPLIT:
        if not os.path.isdir(dirp):
            continue
        for fn in sorted(os.listdir(dirp)):
            if fn.endswith('.tsv'):
                for r in rows_of(os.path.join(dirp, fn)):
                    if '원문' in r and r.get('종류') == '책':
                        rows.append((fn, r))

    # 원본의 «줄 폭» 분포
    hist = collections.Counter()
    for fn, r in rows:
        for ln in strip_ctrl(r['원문']).split('|'):
            if ln.strip():
                hist[round(width(ln))] += 1
    tot = sum(hist.values())
    acc = 0
    lim = 0
    for w in sorted(hist, reverse=True):
        acc += hist[w]
        lim = w
        if acc >= 30:                    # 이상치 몇 줄은 건너뛴다
            break
    print('원본 책 줄 %d개 / 폭 분포 상위: %s'
          % (tot, sorted(hist.items(), reverse=True)[:8]))
    print('★상한(30줄 이상 나타나는 최대 폭) = %d칸' % lim)

    over = []
    for fn, r in rows:
        kr = r.get('번역', '').strip()
        if not kr:
            continue
        for k, ln in enumerate(strip_ctrl(kr).split('|')):
            w = width(ln)
            if w > lim:
                over.append((fn, r['번호'], k, w, ln.strip()))
    print()
    print('★폭 초과 줄 %d개' % len(over))
    txt = '\n'.join('%s\t%s\t%d번째줄\t%.1f칸\t%s' % o for o in over)
    io.open(os.path.join(ROOT, 'work', 'linecheck.txt'), 'w',
            encoding='utf-8').write(txt)
    for o in over[:20]:
        print('   %s #%s %d번째줄 %.1f칸  %s' % o)
