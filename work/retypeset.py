# -*- coding: utf-8 -*-
"""책 본문 재조판 — 사용자 지시 (2026-08-30).

  ①들여쓰기를 «원문 그대로» 되돌린다  ⛔줄 앞 공백은 조판이다. 여기서 폭을 빼지 않는다.
  ②일본어 마침표 「。」를 전부 뺀다.
  ③그래도 248px 을 넘으면 «본문의 띄어쓰기»를 최대 2개까지 뺀다.
     뺄 순서: {n} 옆 공백 -> 부호 옆 공백 -> 줄 뒤쪽 공백

  python work/retypeset.py [--write]

폭: 한글·전각 16 / 「 」 、 8 / 반각 4 / 상한 248px (실기 확정)
"""
import io, os, re, shutil, sys, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from build_se import SPLIT

PH = re.compile(r'\{\d+\}')
LIMIT = 248
W = {'、': 8, '「': 8, '」': 8}
HEAD = re.compile(r'^((?:\{\d+\})*)([ 　]*)(.*)$', re.S)


def px(s):
    return sum(W.get(c, 4 if c.isascii() else 16) for c in PH.sub('', s))


def restore_indent(o, d):
    """원문 줄머리 공백을 번역 줄에 옮긴다"""
    mo, md = HEAD.match(o), HEAD.match(d)
    if not md.group(3).strip() or not mo.group(3).strip():
        return d
    return md.group(1) + mo.group(2) + md.group(3)


def drop_space(s):
    """본문 공백 하나를 뺀다. 줄머리는 절대 건드리지 않는다."""
    m = HEAD.match(s)
    head, body = m.group(1) + m.group(2), m.group(3)
    for pat in (r'(\{\d+\}) ', r' (\{\d+\})',      # 제어코드 옆
                r'([「」、“”（）]) ', r' ([「」、“”（）])'):   # 부호 옆
        n = re.search(pat, body)
        if n:
            return head + body[:n.start()] + n.group(1) + body[n.end():]
    i = body.rfind(' ')                              # 마지막 낱말 사이
    return head + body[:i] + body[i + 1:] if i > 0 else s


if __name__ == '__main__':
    write = '--write' in sys.argv
    files = {}
    n_ind = n_dot = n_sp = 0
    over = collections.Counter()
    tot = collections.Counter()
    left = []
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
            oi, ti, ki = head.index('원문'), head.index('번역'), head.index('종류')
            ci = head.index('캐릭터') if '캐릭터' in head else None
            out, touched = [lines[0]], False
            for ln in lines[1:]:
                if not ln.strip():
                    continue
                c = (ln.split('\t') + [''] * len(head))[:len(head)]
                if c[ki] == '책' and c[ti].strip():
                    ch = c[ci] if ci is not None else '?'
                    so, dl = c[oi].split('|'), c[ti].split('|')
                    same = len(so) == len(dl)
                    for i, s in enumerate(dl):
                        if not s.strip():
                            continue
                        if same:
                            q = restore_indent(so[i], s)
                            if q != s:
                                n_ind += 1
                                s = q
                        if '。' in s:
                            n_dot += s.count('。')
                            s = s.replace('。', '')
                        for _ in range(2):
                            if px(s) <= LIMIT:
                                break
                            q = drop_space(s)
                            if q == s:
                                break
                            n_sp += 1
                            s = q
                        dl[i] = s
                        tot[ch] += 1
                        if px(s) > LIMIT:
                            over[ch] += 1
                            left.append((px(s) - LIMIT, ch, c[0], i, s))
                    q = '|'.join(dl)
                    if q != c[ti]:
                        c[ti] = q
                        touched = True
                out.append('\t'.join(c))
            if touched:
                files[path] = '\n'.join(out)
    print('들여쓰기 복구 %d줄 · 마침表 제거 %d개 · 띄어쓰기 제거 %d개'
          % (n_ind, n_dot, n_sp))
    print()
    print('%-10s %s' % ('캐릭터', '248px 초과'))
    for ch in sorted(tot, key=lambda x: -over[x]):
        print('  %-10s %3d / %3d' % (ch, over[ch], tot[ch]))
    print('  합계 %d줄' % sum(over.values()))
    io.open(os.path.join(ROOT, 'work', 'left248.txt'), 'w', encoding='utf-8').write(
        '\n'.join('%d\t%s\t%s\t%d\t%s' % x for x in sorted(left, reverse=True)))
    if write:
        bak = os.path.join(ROOT, 'work', 'tsv_backup_retype')
        os.makedirs(bak, exist_ok=True)
        for p, t in files.items():
            if not os.path.exists(os.path.join(bak, os.path.basename(p))):
                shutil.copy2(p, os.path.join(bak, os.path.basename(p)))
            io.open(p, 'w', encoding='utf-8').write(t)
        print('-> 적용 완료 (백업 %s)' % bak)
    else:
        print('\n[미리보기] 적용은 --write')
