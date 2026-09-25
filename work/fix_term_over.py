# -*- coding: utf-8 -*-
"""벨치->베르티에(2자->4자, +32px) 로 넘친 9줄 재조판. 2026-09-02."""
import io, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools')); sys.path.insert(0, os.path.join(ROOT, 'work'))
from build_se import SPLIT
from retypeset import px

NEW = {
 ('103', 7): '  부호{4}베르티에의 재보{5}를 숨긴 창고',
 ('105', 5): '{7}     {8}▼ 죽은 주인、{9}베르티에의 유지를',
 ('144', 5): '{7}{8}  ▼ 주인 베르티에의 유지를 이어、',
 ('165', 7): '{4}  부호 베르티에의 재보{5}를 숨긴 창고',
 ('356', 7): '  부호{4}베르티에의 재보{5}를 숨긴 창고',
 ('548', 8): '  부호{3}베르티에{4}의 재보를 숨긴 창고',
 ('550', 5): '{7} {8} ▼ 죽은 주인、{9}베르티에의 유지를',
 ('607', 6): '{3}  ▼ 한때 대부호、{4}베르티에의 보물',
 ('609', 5): ' {7} {8}▼ 주인 베르티에의 유지를 이어',
}

if __name__ == '__main__':
    write = '--write' in sys.argv
    used, bad = set(), []
    for dirp in SPLIT:
        for fn in sorted(os.listdir(dirp)):
            if not fn.endswith('.tsv'):
                continue
            path = os.path.join(dirp, fn)
            lines = io.open(path, encoding='utf-8').read().split('\n')
            head = lines[0].split('\t')
            if '번역' not in head:
                continue
            ti, oi = head.index('번역'), head.index('원문')
            out, hit = [lines[0]], 0
            for ln in lines[1:]:
                if not ln.strip():
                    continue
                c = ln.split('\t'); c += [''] * (len(head) - len(c))
                if c[ti].strip() and any(k[0] == c[0] for k in NEW):
                    lt = c[ti].split('|'); lo = c[oi].split('|')
                    for j in range(len(lt)):
                        if (c[0], j) in NEW:
                            lt[j] = NEW[(c[0], j)]; used.add((c[0], j)); hit += 1
                    c[ti] = '|'.join(lt)
                    po = re.findall(r'\{(\d+)\}', c[oi]); pt = re.findall(r'\{(\d+)\}', c[ti])
                    mo = re.findall(r'[RBE]', re.sub(r'\{\d+\}', '', c[oi]))
                    mt = re.findall(r'[RBE]', re.sub(r'\{\d+\}', '', c[ti]))
                    if po != pt: bad.append('#%s 제어코드 %s != %s' % (c[0], po, pt))
                    if mo != mt: bad.append('#%s R/B/E %s != %s' % (c[0], mo, mt))
                    if len(lo) != len(lt): bad.append('#%s 줄수' % c[0])
                    for j, x in enumerate(lt):
                        if px(x) > 248: bad.append('#%s L%d %dpx %s' % (c[0], j, px(x), x))
                out.append('\t'.join(c))
            if hit and write:
                io.open(path, 'w', encoding='utf-8', newline='').write('\n'.join(out) + '\n')
    for q in sorted(NEW):
        if q not in used: bad.append('★안 쓰임 %s' % (q,))
    print('\n'.join(bad) if bad else '검사 통과')
