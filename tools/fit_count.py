# -*- coding: utf-8 -*-
"""번역 줄 수가 원문보다 많은 페이지를 «짧은 두 줄 합치기»로 맞춘다.

  python tools/fit_count.py [--write]

줄 수가 늘면 페이지 상자를 넘쳐 뒤 내용이 밀린다.
합칠 때도 20칸을 넘지 않는 쌍만 고른다.
"""
import io, os, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_se import rows_of, SPLIT
from glyph_width import px

LIM = 248          # ★칸 수가 아니라 «픽셀» — 비례 배치 폰트다


def merge_to(parts, target):
    """가장 짧게 합쳐지는 이웃 쌍부터 합쳐 target 줄로 만든다."""
    p = list(parts)
    while len(p) > target:
        best, bw = None, None
        for i in range(len(p) - 1):
            a, b = p[i].rstrip(), p[i + 1].lstrip()
            j = (a + ' ' + b) if a and b else (a + b)
            w = px(j)
            if w <= LIM and (bw is None or w < bw):
                best, bw = i, w
        if best is None:
            return None
        a, b = p[best].rstrip(), p[best + 1].lstrip()
        p[best] = (a + ' ' + b) if a and b else (a + b)
        del p[best + 1]
    return p


if __name__ == '__main__':
    write = '--write' in sys.argv
    per_file, done, fail = {}, 0, []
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
                    if len(dst) > len(src):
                        m = merge_to(dst, len(src))
                        if m is None:
                            fail.append('%s #%s %d->%d 합칠 쌍이 없다'
                                        % (fn, c[0], len(dst), len(src)))
                        else:
                            c[ti] = '|'.join(m)
                            done += 1
                            touched = True
                            print('%s #%s  %d줄 -> %d줄' % (fn, c[0], len(dst), len(m)))
                out.append('\t'.join(c))
            if touched:
                per_file[path] = '\n'.join(out)
    print('맞춘 페이지 %d개 / 실패 %d개' % (done, len(fail)))
    for f in fail:
        print('   ★' + f)
    if write and not fail:
        bak = os.path.join(ROOT, 'work', 'tsv_backup3')
        os.makedirs(bak, exist_ok=True)
        for p, t in per_file.items():
            shutil.copy2(p, os.path.join(bak, os.path.basename(p)))
            io.open(p, 'w', encoding='utf-8').write(t)
        print('-> 적용 완료 (백업 %s)' % bak)
    elif not write:
        print('\n[미리보기] 적용은 --write')
