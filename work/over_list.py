# -*- coding: utf-8 -*-
"""248px 넘는 책 줄을 캐릭터별로 뽑는다 (원문 함께)."""
import io, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'work'))
from retypeset import px, LIMIT
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from build_se import rows_of, SPLIT

best = {}
for d in SPLIT:
    if not os.path.isdir(d):
        continue
    for f in sorted(os.listdir(d)):
        if f.endswith('.tsv'):
            for r in rows_of(os.path.join(d, f)):
                if r.get('종류') == '책' and r.get('번역', '').strip():
                    best[r['번호']] = r

who = sys.argv[1:] if len(sys.argv) > 1 else None
out = []
for no, r in sorted(best.items(), key=lambda x: int(x[0])):
    ch = r.get('캐릭터', '?')
    if who and ch not in who:
        continue
    so = r['원문'].split('|')
    for i, l in enumerate(r['번역'].split('|')):
        w = px(l)
        if w > LIMIT:
            out.append('%s\t%d\t%dpx(-%d)\t%s' % (no, i, w, w - LIMIT, ch))
            out.append('   원|%s' % (so[i] if i < len(so) else '<줄수다름>'))
            out.append('   번|%s' % l)
print('\n'.join(out))
