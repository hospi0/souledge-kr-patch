# -*- coding: utf-8 -*-
"""띄어쓰기를 «몇 개까지» 뺄 때 248px 초과가 몇 줄인지 — 백업본으로 시뮬레이션."""
import io, os, re, sys, collections
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'work'))
from retypeset import px, restore_indent, drop_space, LIMIT

BAK = os.path.join(ROOT, 'work', 'tsv_backup_retype')

rows = []
for fn in sorted(os.listdir(BAK)):
    if not fn.endswith('.tsv'):
        continue
    lines = io.open(os.path.join(BAK, fn), encoding='utf-8').read().split('\n')
    head = lines[0].split('\t')
    if '번역' not in head:
        continue
    oi, ti, ki = head.index('원문'), head.index('번역'), head.index('종류')
    ci = head.index('캐릭터') if '캐릭터' in head else None
    for ln in lines[1:]:
        if not ln.strip():
            continue
        c = (ln.split('\t') + [''] * len(head))[:len(head)]
        if c[ki] == '책' and c[ti].strip():
            rows.append((c[ci] if ci is not None else '?', c[oi], c[ti]))

for maxsp in (0, 1, 2, 3):
    over = collections.Counter(); tot = 0
    for ch, o, d in rows:
        so, dl = o.split('|'), d.split('|')
        same = len(so) == len(dl)
        for i, s in enumerate(dl):
            if not s.strip():
                continue
            if same:
                s = restore_indent(so[i], s)
            s = s.replace('。', '')
            for _ in range(maxsp):
                if px(s) <= LIMIT:
                    break
                q = drop_space(s)
                if q == s:
                    break
                s = q
            tot += 1
            if px(s) > LIMIT:
                over[ch] += 1
    print('띄어쓰기 %d개까지 제거 -> 초과 %3d줄 / %d줄' % (maxsp, sum(over.values()), tot))
    if maxsp <= 1:
        print('     ' + '  '.join('%s %d' % (k, v) for k, v in over.most_common()))
