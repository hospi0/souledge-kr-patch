# -*- coding: utf-8 -*-
"""줄 폭 계산 — 사용자 확정 기준 (2026-08-30).

  글자 폭(게임px):  한글·전각 16 / 「 」 、 。 8 / ‥ 16 / 반각 4
  줄 상한: 248px — 실기 확정. 248 들어감(#8 L6 마침표 뺀 부분) / 252 넘침(#5 L3)

  python work/width236.py            캐릭터별 현황
  python work/width236.py <캐릭터>    초과 줄 + 원문
"""
import io, os, re, sys, collections
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools'))
from build_se import rows_of, SPLIT

PH = re.compile(r'\{\d+\}')
LIMIT = 248
W = {'。': 8, '、': 8, '「': 8, '」': 8}

# ★★대전상대 카드의 `{n}歳` 는 «제어코드가 아니다» — 게임이 그 자리에 나이 2자를
#   찍는다(전각 2자 = 32px). 0 으로 세면 84줄이 통째로 32px 과소평가된다.
#   지문: 「３５세１２월１４일」 뒤의 「생」만 다음 줄로 넘어간다(2026-08-30 실기).
CARD = re.compile(r'\{\d+\}歳')
AGE = 32


def px(s):
    return sum(W.get(c, 4 if c.isascii() else 16) for c in PH.sub('', s))


def book():
    best = {}
    for d in SPLIT:
        if not os.path.isdir(d):
            continue
        for f in sorted(os.listdir(d)):
            if not f.endswith('.tsv'):
                continue
            for r in rows_of(os.path.join(d, f)):
                if r.get('종류') == '책' and r.get('번역', '').strip():
                    best[r['번호']] = r
    return best


if __name__ == '__main__':
    best = book()
    who = sys.argv[1] if len(sys.argv) > 1 else None
    per, tot, out = collections.Counter(), collections.Counter(), []
    for no, r in sorted(best.items(), key=lambda x: int(x[0])):
        ch = r.get('캐릭터', '?')
        so = r['원문'].split('|')
        for i, l in enumerate(r['번역'].split('|')):
            tot[ch] += 1
            w = px(l) + (AGE if i < len(so) and CARD.search(so[i]) else 0)
            if w > LIMIT:
                per[ch] += 1
                if who and ch == who:
                    out.append('%s\t%d\t%dpx (-%d)' % (no, i, w, w - LIMIT))
                    out.append('   원|%s' % (so[i] if i < len(so) else '<줄수다름>'))
                    out.append('   번|%s' % l)
    if who:
        print('\n'.join(out))
        print('\n%s : %d줄 초과' % (who, per[who]))
    else:
        for c in sorted(tot, key=lambda x: -per[x]):
            print('  %-10s %3d / %3d' % (c, per[c], tot[c]))
        print('  합계 %d줄' % sum(per.values()))
