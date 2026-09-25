# -*- coding: utf-8 -*-
"""번역용 TSV 를 30 KB 씩 쪼갠다.

  python tools/split_trsheet.py [KB]

- 파일마다 **머리글 줄을 넣는다** — 따로 열어도 열 이름이 보이게.
- 행을 쪼개지 않는다.
- 되돌릴 때는 「번호」 열로 원본과 맞춘다.
"""
import io, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'my files', '추출', '03_번역용.tsv')
DST = os.path.join(ROOT, 'my files', '번역분할')

if __name__ == '__main__':
    kb = int(sys.argv[1]) if len(sys.argv) > 1 else 30
    cap = kb * 1024
    lines = io.open(SRC, encoding='utf-8').read().split('\n')
    head, rows = lines[0], [l for l in lines[1:] if l.strip()]
    os.makedirs(DST, exist_ok=True)
    for f in os.listdir(DST):
        if f.startswith('스토리_') and f.endswith('.tsv'):
            os.remove(os.path.join(DST, f))

    hb = len(head.encode('utf-8')) + 1
    chunks, cur, size = [], [], hb
    for r in rows:
        b = len(r.encode('utf-8')) + 1
        if cur and size + b > cap:
            chunks.append(cur); cur, size = [], hb
        cur.append(r); size += b
    if cur:
        chunks.append(cur)

    print('%d KB 기준 — %d개 파일' % (kb, len(chunks)))
    for i, c in enumerate(chunks, 1):
        p = os.path.join(DST, '스토리_%02d.tsv' % i)
        io.open(p, 'w', encoding='utf-8').write('\n'.join([head] + c))
        f = [x.split('\t') for x in c]
        who = sorted({x[1] for x in f})
        print('  스토리_%02d.tsv  %3d행  %5.1f KB  번호 %s~%s  | %s'
              % (i, len(c), os.path.getsize(p) / 1024, f[0][0], f[-1][0],
                 ', '.join(who)))
    print('-> %s' % DST)
