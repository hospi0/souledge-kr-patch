# -*- coding: utf-8 -*-
"""줄 «앞» 공백을 원문에서 그대로 옮겨 심는다.

  python tools/fix_indent.py [--write]

★★줄 앞 공백은 «조판»이다 — 초상화를 피해 글을 시작시키고, 삽화 자리를 비운다.
  번역하면서 그게 날아가면 이름이 초상화에 깔린다(사용자 실기 지적, 2026-08-30).
⛔줄 수가 원문과 다른 레코드는 «건너뛴다» — 짝이 안 맞는 줄에 남의 들여쓰기를 심으면 더 망가진다.
"""
import io, os, re, shutil, sys, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_se import SPLIT

# 줄머리 = `{n}` 제어코드들 + 공백. 공백만 갈아끼운다.
HEAD = re.compile(r'^((?:\{\d+\})*)([ 　]*)(.*)$', re.S)


def parts(s):
    m = HEAD.match(s)
    return m.group(1), m.group(2), m.group(3)


def fix_row(src, dst):
    """원문 줄머리 공백을 번역 줄에 옮긴다. 바뀐 줄 수를 함께 반환"""
    so, do = src.split('|'), dst.split('|')
    if len(so) != len(do):
        return dst, 0, True          # 줄 수가 다르면 손대지 않는다
    out, n = [], 0
    for o, d in zip(so, do):
        ph, sp, body = parts(d)
        _, osp, obody = parts(o)
        if not body.strip() or not obody.strip():
            out.append(d)            # 빈 줄은 그대로
            continue
        if sp != osp:
            n += 1
        out.append(ph + osp + body)
    return '|'.join(out), n, False


if __name__ == '__main__':
    write = '--write' in sys.argv
    per, skipped, total = collections.Counter(), [], 0
    files = {}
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
            ti, oi, ki = head.index('번역'), head.index('원문'), head.index('종류')
            ci = head.index('캐릭터') if '캐릭터' in head else None
            out, touched = [lines[0]], False
            for ln in lines[1:]:
                if not ln.strip():
                    continue
                c = ln.split('\t') + [''] * len(head)
                c = c[:len(head)]
                if c[ki] == '책' and c[ti].strip():
                    q, n, skip = fix_row(c[oi], c[ti])
                    if skip:
                        skipped.append('%s #%s' % (fn, c[0]))
                    elif n:
                        ch = c[ci] if ci is not None else '?'
                        per[ch] += n
                        total += n
                        c[ti] = q
                        touched = True
                out.append('\t'.join(c))
            if touched:
                files[path] = '\n'.join(out)
    print('들여쓰기를 원문대로 되돌린 줄 : %d' % total)
    for ch, v in per.most_common():
        print('    %-10s %d' % (ch, v))
    print('\n줄 수가 달라 건너뛴 레코드 %d개 (따로 손봐야 한다):' % len(skipped))
    print('    ' + ', '.join(skipped))
    if write:
        bak = os.path.join(ROOT, 'work', 'tsv_backup_indent2')
        os.makedirs(bak, exist_ok=True)
        for p, t in files.items():
            shutil.copy2(p, os.path.join(bak, os.path.basename(p)))
            io.open(p, 'w', encoding='utf-8').write(t)
        print('\n-> 적용 완료 (백업 %s)' % bak)
    else:
        print('\n[미리보기] 적용은 --write')
