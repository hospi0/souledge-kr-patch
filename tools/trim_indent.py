# -*- coding: utf-8 -*-
"""폭이 넘치는 줄의 «반각 들여쓰기»만 한 칸씩 줄인다.

  python tools/trim_indent.py [캐릭터…] [--write]

⛔전각 공백(　)은 손대지 않는다 — 초상화 오른쪽으로 미는 배치다.
   반각 공백은 본문 들여쓰기라 한두 칸 줄여도 티가 안 난다.
그래도 넘치면 «내부 겹공백»을 줄이고, 마지막엔 보고한다.
"""
import io, os, re, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_se import rows_of, SPLIT
from glyph_width import px

LIM = 285   # ★타키(정상 렌더)의 실측 최대폭


def shrink(s):
    """248px 안에 들도록 반각 들여쓰기·겹공백만 줄인다."""
    # ① 줄 앞 반각 공백 (제어코드 뒤 포함) 을 하나씩
    while px(s) > LIM:
        m = re.match(r'^((?:\{\d+\})*)( +)(.*)$', s, re.S)
        if not m or len(m.group(2)) < 1:
            break
        s = m.group(1) + m.group(2)[:-1] + m.group(3)
    # ② 내부 겹공백
    while px(s) > LIM and re.search(r'\S {2,}', s):
        s = re.sub(r'(\S) {2,}', r'\1 ', s, count=1)
    return s


if __name__ == '__main__':
    write = '--write' in sys.argv
    who = [a for a in sys.argv[1:] if not a.startswith('--')]
    per_file, n, left = {}, 0, []
    for dirp in SPLIT:
        if not os.path.isdir(dirp):
            continue
        for fn in sorted(os.listdir(dirp)):
            if not fn.endswith('.tsv'):
                continue
            path = os.path.join(dirp, fn)
            lines = io.open(path, encoding='utf-8').read().split('\n')
            head = lines[0].split('\t')
            if '번역' not in head or '캐릭터' not in head:
                continue
            ti, ci, ki = head.index('번역'), head.index('캐릭터'), head.index('종류')
            out, touched = [lines[0]], False
            for ln in lines[1:]:
                if not ln.strip():
                    continue
                c = ln.split('\t')
                c += [''] * (len(head) - len(c))
                if c[ki] == '책' and c[ti].strip() and (not who or c[ci] in who):
                    parts = c[ti].split('|')
                    for k in range(len(parts)):
                        if px(parts[k]) > LIM:
                            q = shrink(parts[k])
                            if q != parts[k]:
                                parts[k] = q
                                n += 1
                                touched = True
                            if px(parts[k]) > LIM:
                                left.append('%s #%s L%d %dpx %s'
                                            % (fn, c[0], k, px(parts[k]), parts[k]))
                    c[ti] = '|'.join(parts)
                out.append('\t'.join(c))
            if touched:
                per_file[path] = '\n'.join(out)
    print('들여쓰기로 줄인 줄 %d개 / 아직 넘치는 줄 %d개' % (n, len(left)))
    for x in left[:20]:
        print('   ★' + x)
    if write:
        bak = os.path.join(ROOT, 'work', 'tsv_backup_indent')
        os.makedirs(bak, exist_ok=True)
        for p, t in per_file.items():
            shutil.copy2(p, os.path.join(bak, os.path.basename(p)))
            io.open(p, 'w', encoding='utf-8').write(t)
        print('-> 적용 완료 (백업 %s)' % bak)
    else:
        print('\n[미리보기] 적용은 --write')
