# -*- coding: utf-8 -*-
"""번역문에서 «게임이 못 쓰는 글자»를 전부 찾는다.

  python tools/check_chars.py

- 한글(완성형 2350자) 밖의 음절
- cp932 로 인코딩 안 되는 기호
- 인코딩은 되지만 렌더러 범위(0x8140~0x9872) 밖인 기호
"""
import io, os, sys, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, r"C:\claude\project\tobal2-kr-patch\tools")
import build_bios_kr as K
from build_se import rows_of, SPLIT, PLAIN, restore, LO, HI

if __name__ == '__main__':
    bad = collections.Counter()
    where = {}
    rows = []
    for dirp in SPLIT:
        if not os.path.isdir(dirp):
            continue
        for fn in sorted(os.listdir(dirp)):
            if fn.endswith('.tsv'):
                for r in rows_of(os.path.join(dirp, fn)):
                    if r.get('번역', '').strip() and '제어코드' in r:
                        rows.append((fn, r['번호'],
                                     restore(r['번역'].strip(), r['제어코드'])))
    for p in PLAIN:
        if os.path.exists(p):
            for r in rows_of(p):
                if r['번역'].strip():
                    rows.append((os.path.basename(p), r['오프셋'], r['번역']))

    for fn, no, t in rows:
        for ch in t:
            if ch == '\n' or ch.isascii() or ch in K.KS:
                continue
            try:
                b = ch.encode('cp932')
                code = (b[0] << 8) | b[1] if len(b) == 2 else -1
                if LO <= code <= HI:
                    continue
                why = '렌더 범위 밖 0x%04X' % code
            except UnicodeEncodeError:
                why = 'cp932 에 없음'
            bad[(ch, why)] += 1
            where.setdefault((ch, why), '%s #%s' % (fn, no))
    print('못 쓰는 글자 %d종 / 검사 %d행' % (len(bad), len(rows)))
    for (ch, why), n in bad.most_common():
        print('   %r  U+%04X  %-20s %4d회   예: %s'
              % (ch, ord(ch), why, n, where[(ch, why)]))
