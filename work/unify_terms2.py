# -*- coding: utf-8 -*-
"""고유명사 표기 통일 — 사용자 확정 (2026-09-02): 다수형으로.

  안드레->앙드레 · 스테판->슈테판 · 볼드->볼도 · 벨치->베르티에

⛔[[feedback_term_substitution_pitfalls]]
  ①조사 — 넷 다 앞뒤 조사가 안 바뀐다(모음/ㄴ 종성 유지) ②띄어쓴 변형도 같이
  ③줄 경계 쪼개짐 — 사전 검사에서 0건 확인
★벨치(2자)->베르티에(4자)는 줄이 32px 늘어난다. 뒤에 폭 검사를 반드시 다시 돌 것.
"""
import io, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from build_se import SPLIT

PAIRS = [('벨 치', '베르티에'), ('볼 드', '볼 도'),
         ('안드레', '앙드레'), ('스테판', '슈테판'),
         ('볼드', '볼도'), ('벨치', '베르티에')]

if __name__ == '__main__':
    write = '--write' in sys.argv
    tot = {}
    for dirp in SPLIT:
        if not os.path.isdir(dirp):
            continue
        for fn in sorted(os.listdir(dirp)):
            if not fn.endswith('.tsv'):
                continue
            path = os.path.join(dirp, fn)
            lines = io.open(path, encoding='utf-8').read().split('\n')
            head = lines[0].split('\t')
            if '번역' not in head:
                continue
            ti = head.index('번역')
            out, hit = [lines[0]], 0
            for ln in lines[1:]:
                if not ln.strip():
                    continue
                c = ln.split('\t')
                c += [''] * (len(head) - len(c))
                s = c[ti]
                for a, b in PAIRS:
                    if a in s:
                        tot[a] = tot.get(a, 0) + s.count(a)
                        s = s.replace(a, b)
                if s != c[ti]:
                    c[ti] = s; hit += 1
                out.append('\t'.join(c))
            if hit and write:
                io.open(path, 'w', encoding='utf-8', newline='').write('\n'.join(out) + '\n')
            if hit:
                print('%-10s %s  %d행' % (os.path.basename(dirp), fn, hit))
    print(' 치환:', ' '.join('%s->%d' % (k, v) for k, v in sorted(tot.items())))
    if not write:
        print('[미리보기] 적용은 --write')
