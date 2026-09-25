# -*- coding: utf-8 -*-
"""줄 수가 원문과 어긋난 레코드를 «통째로» 되맞춘다.

  python work/fixrows.py <정의파일> [--write]

정의파일: `# <번호>` 로 시작하는 줄 뒤에 그 레코드의 번역 줄을 원문 줄 수만큼 나열.
빈 줄은 `.` 한 글자로 적는다(TSV 파싱과 헷갈리지 않게).

⛔줄 수와 «제어코드 열»이 원문과 다르면 거부한다.
"""
import io, os, re, shutil, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from build_se import SPLIT

PH = re.compile(r'\{\d+\}')


def load(path):
    recs, cur = {}, None
    for ln in io.open(path, encoding='utf-8').read().split('\n'):
        if ln.startswith('# '):
            cur = ln[2:].strip()
            recs[cur] = []
        elif cur is not None and ln.strip():
            recs[cur].append('' if ln == '.' else ln)
    return recs


if __name__ == '__main__':
    recs = load(sys.argv[1])
    write = '--write' in sys.argv
    files, ok, bad = {}, [], []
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
            oi, ti = head.index('원문'), head.index('번역')
            out, touched = [lines[0]], False
            for ln in lines[1:]:
                if not ln.strip():
                    continue
                c = (ln.split('\t') + [''] * len(head))[:len(head)]
                new = recs.get(c[0])
                if new is not None and c[ti].strip():
                    so = c[oi].split('|')
                    q = '|'.join(new)
                    if len(new) != len(so):
                        bad.append('#%s 줄 수 %d vs 원문 %d' % (c[0], len(new), len(so)))
                    elif PH.findall(q) != PH.findall(c[oi]):
                        bad.append('#%s 제어코드 열 다름\n     원문:%s\n     새것:%s'
                                   % (c[0], PH.findall(c[oi]), PH.findall(q)))
                    else:
                        c[ti] = q
                        touched = True
                        ok.append(c[0])
                out.append('\t'.join(c))
            if touched:
                files[path] = '\n'.join(out)
    print('되맞춘 레코드 %d개: %s' % (len(set(ok)), ' '.join(sorted(set(ok), key=int))))
    for b in bad:
        print('★' + b)
    if write and not bad:
        bak = os.path.join(ROOT, 'work', 'tsv_backup_rows')
        os.makedirs(bak, exist_ok=True)
        for p, t in files.items():
            if not os.path.exists(os.path.join(bak, os.path.basename(p))):
                shutil.copy2(p, os.path.join(bak, os.path.basename(p)))
            io.open(p, 'w', encoding='utf-8').write(t)
        print('-> 적용 완료')
    elif write:
        print('-> 거부 건이 있어 안 썼다')
