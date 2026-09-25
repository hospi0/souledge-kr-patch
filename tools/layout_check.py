# -*- coding: utf-8 -*-
"""책 본문의 «조판»만 본다 — 폭 / 들여쓰기 / 빈 줄.

  python tools/layout_check.py [--fix]

보는 것은 셋뿐이다.
  ①폭   : 모든 줄이 책 글자상자 폭(259 게임픽셀) 안에 드는가
  ②들여쓰기 : 줄 «앞» 공백 = 초상화를 피하는 배치다. 원문과 같아야 한다
  ③빈 줄 : 삽화 자리다. 원문이 빈 줄이면 번역도 빈 줄이어야 한다

⛔줄 앞 공백을 「정리」하면 이름이 초상화에 깔린다 — 그건 조판이지 군더더기가 아니다.
⛔`{n}` 제어코드는 폭을 차지하지 않는다(커서 이동·대기).
"""
import io, os, re, sys, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_se import rows_of, SPLIT
from glyph_width import px

# 책 글자상자 폭 — 스샷 실측 259 게임픽셀(배율 2.45).
# ★폭을 넘긴 줄은 «잘리지 않고 자동 줄바꿈»된다. 그래서 폭 자체보다
#   «줄바꿈 뒤 총 줄 수»가 페이지 칸(15)을 넘느냐가 진짜 제약이다 —
#   그게 넘치면 페이지 맨 밑 글자가 묻힌다(사용자 실기 지적).
LIMIT = 259
SLOTS = 15           # 한 레코드(=한 페이지)의 줄 칸
PH = re.compile(r'\{\d+\}')
LEAD = re.compile(r'^[ 　]*')


def sheets():
    for dirp in SPLIT:
        if not os.path.isdir(dirp):
            continue
        for fn in sorted(os.listdir(dirp)):
            if fn.endswith('.tsv'):
                yield os.path.join(dirp, fn)


def lead_px(s):
    """줄 앞 공백의 폭(반각 6 / 전각 16)"""
    return sum(16 if c == '　' else 6 for c in LEAD.match(s).group(0))


def audit():
    wide, indent, blank = [], [], []
    n = 0
    per = collections.Counter()
    for path in sheets():
        fn = os.path.basename(path)
        for r in rows_of(path):
            if r.get('종류') != '책':
                continue
            t = r.get('번역', '')
            if not t.strip():
                continue
            ch = r.get('캐릭터', '?')
            src = PH.sub('', r['원문']).split('|')
            dst = PH.sub('', t).split('|')
            for k, ln in enumerate(dst):
                n += 1
                w = px(ln)
                if w > LIMIT:
                    per[ch] += 1
                    wide.append((w, fn, r['번호'], k, ch, ln))
                if k < len(src):
                    o = src[k]
                    if not o.strip() and ln.strip():
                        blank.append((fn, r['번호'], k, ch, ln[:40]))
                    elif o.strip() and lead_px(o) != lead_px(ln):
                        indent.append((fn, r['번호'], k, ch,
                                       lead_px(o), lead_px(ln), ln[:34]))
    return n, wide, indent, blank, per


if __name__ == '__main__':
    n, wide, indent, blank, per = audit()
    print('책 본문 %d줄' % n)
    print('\n①폭 %dpx 초과 : %d줄' % (LIMIT, len(wide)))
    for ch, c in per.most_common():
        print('    %-10s %d' % (ch, c))
    for w, fn, no, k, ch, ln in sorted(wide, reverse=True)[:12]:
        print('    %3dpx %s #%s L%-2d %s' % (w, fn, no, k, ln[:46]))
    print('\n②들여쓰기가 원문과 다른 줄 : %d줄  (초상화·삽화 배치)' % len(indent))
    for fn, no, k, ch, a, b, ln in indent[:12]:
        print('    %s #%s L%-2d 원 %3dpx -> 번 %3dpx  %s' % (fn, no, k, a, b, ln))
    print('\n③원문이 빈 줄인데 번역이 채운 줄 : %d줄  (삽화 자리)' % len(blank))
    for fn, no, k, ch, ln in blank[:12]:
        print('    %s #%s L%-2d %s' % (fn, no, k, ln))
    io.open(os.path.join(ROOT, 'work', 'layout.txt'), 'w', encoding='utf-8').write(
        '\n'.join('%dpx\t%s\t#%s\tL%d\t%s\t%s' % (w, f, no, k, c, l)
                  for w, f, no, k, c, l in sorted(wide, reverse=True)))
