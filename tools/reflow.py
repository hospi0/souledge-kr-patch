# -*- coding: utf-8 -*-
"""줄이 화면 폭을 넘으면 «뒤 낱말을 다음 줄로» 흘려보낸다.

  python tools/reflow.py [--write]

★이 게임 폰트는 비례 배치라 «글자 수»가 아니라 «픽셀»로 재야 한다.
  한글 글리프가 일본어보다 넓어 글자 수로 맞춰도 넘친다(2026-08-30 실기).
  실측: 245px 는 들어가고 268px 는 잘렸다 → 상한 248px.
⛔제어코드 `{n}` 은 «붙어 있던 낱말과 함께» 옮긴다 — 순서가 바뀌면 조판이 깨진다.
"""
import io, os, re, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_se import rows_of, SPLIT
from glyph_width import px

LIM = 248


def words(line):
    """공백으로 자르되 `{n}` 은 뒤 낱말에 붙여 둔다."""
    return [w for w in re.split(r'(?<=[ 　])', line) if w != '']


def join(ws):
    return ''.join(ws)


def reflow(lines):
    """넘치는 줄의 꼬리 낱말을 다음 줄 앞으로 민다(연쇄)."""
    out = [list(words(l)) for l in lines]
    i = 0
    while i < len(out):
        while px(join(out[i])) > LIM and len(out[i]) > 1:
            tail = out[i].pop()
            if i + 1 < len(out):
                out[i + 1].insert(0, tail)
            else:
                out.append([tail])
        i += 1
    return [join(w).rstrip() for w in out]


if __name__ == '__main__':
    write = '--write' in sys.argv
    per_file, moved, over, grew = {}, 0, [], []
    for dirp in SPLIT:
        if not os.path.isdir(dirp):
            continue
        for fn in sorted(os.listdir(dirp)):
            if not fn.endswith('.tsv'):
                continue
            path = os.path.join(dirp, fn)
            lines = io.open(path, encoding='utf-8').read().split('\n')
            head = lines[0].split('\t')
            if '번역' not in head or '원문' not in head:
                continue
            ti, oi, ki = head.index('번역'), head.index('원문'), head.index('종류')
            out, touched = [lines[0]], False
            for ln in lines[1:]:
                if not ln.strip():
                    continue
                c = ln.split('\t')
                c += [''] * (len(head) - len(c))
                if c[ki] == '책' and c[ti].strip():
                    src = c[oi].split('|')
                    dst = c[ti].split('|')
                    new = reflow(dst)
                    if new != dst:
                        moved += 1
                        touched = True
                    if len(new) > len(src):
                        grew.append('%s #%s %d->%d줄' % (fn, c[0], len(src), len(new)))
                    for p in new:
                        if px(p) > LIM:
                            over.append('%s #%s %dpx %s' % (fn, c[0], px(p), p))
                    c[ti] = '|'.join(new)
                out.append('\t'.join(c))
            if touched:
                per_file[path] = '\n'.join(out)
    print('재조판한 페이지 %d개' % moved)
    print('아직 폭 초과 %d줄 / 원문보다 줄이 는 페이지 %d개' % (len(over), len(grew)))
    for x in over[:8]:
        print('   ★' + x)
    for x in grew[:8]:
        print('   ▲' + x)
    if write:
        bak = os.path.join(ROOT, 'work', 'tsv_backup4')
        os.makedirs(bak, exist_ok=True)
        for p, t in per_file.items():
            shutil.copy2(p, os.path.join(bak, os.path.basename(p)))
            io.open(p, 'w', encoding='utf-8').write(t)
        print('-> 적용 완료 (백업 %s)' % bak)
    else:
        print('\n[미리보기] 적용은 --write')
