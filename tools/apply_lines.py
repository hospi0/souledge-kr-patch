# -*- coding: utf-8 -*-
"""줄 단위로 번역을 갈아끼운다.

  python tools/apply_lines.py work/rewrite.tsv [--write]

입력 TSV: 번호 \t 줄 \t 새번역      (헤더 없음, `#` 로 시작하면 주석)

⛔`{n}` 제어코드가 하나라도 «빠지거나 순서가 바뀌면» 거부한다 — 그게 죽으면 화면이 깨진다.
⛔줄 «앞» 공백(들여쓰기)은 조판이다. 새 번역에도 그대로 적어 넣을 것.
"""
import io, os, re, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_se import SPLIT

PH = re.compile(r'\{\d+\}')


def cells(s):
    return sum(0 if c.isascii() else 1 for c in PH.sub('', s))


def load(path):
    want = {}
    for ln in io.open(path, encoding='utf-8').read().split('\n'):
        if not ln.strip() or ln.startswith('#'):
            continue
        c = ln.split('\t')
        want[(c[0].strip(), int(c[1]))] = c[2]
    return want


if __name__ == '__main__':
    src = sys.argv[1]
    write = '--write' in sys.argv
    want = load(src)
    files, done, bad, still = {}, [], [], []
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
            ti, ki = head.index('번역'), head.index('종류')
            out, touched = [lines[0]], False
            for ln in lines[1:]:
                if not ln.strip():
                    continue
                c = (ln.split('\t') + [''] * len(head))[:len(head)]
                if c[ki] == '책' and c[ti].strip():
                    seg = c[ti].split('|')
                    for i, s in enumerate(seg):
                        q = want.get((c[0], i))
                        if q is None or q == s:
                            continue
                        if PH.findall(q) != PH.findall(s):
                            bad.append('#%s L%d 제어코드가 달라짐 %s -> %s'
                                       % (c[0], i, PH.findall(s), PH.findall(q)))
                            continue
                        seg[i] = q
                        touched = True
                        done.append((c[0], i))
                        if cells(q) > 15:
                            still.append('#%s L%d  %d칸  %s'
                                         % (c[0], i, cells(q), q.strip()[:40]))
                    q = '|'.join(seg)
                    if q != c[ti]:
                        c[ti] = q
                out.append('\t'.join(c))
            if touched:
                files[path] = '\n'.join(out)
    print('바꾼 줄 %d개 (요청 %d개)' % (len(set(done)), len(want)))
    miss = set(want) - set(done)
    if miss:
        print('★못 찾은 줄 %d개: %s' % (len(miss), sorted(miss)[:10]))
    if bad:
        print('★거부 %d건:' % len(bad))
        for s in bad:
            print('   ' + s)
    if still:
        print('아직 15칸 초과 %d줄:' % len(still))
        for s in still[:12]:
            print('   ' + s)
    if write:
        # ★거부 «한 건» 때문에 성공분 전부를 안 쓰면 안 된다.
        #   거부된 줄은 애초에 seg 에 반영되지 않으니 그대로 남는다
        #   [[feedback_fix_tool_only_edits_existing_rows]].
        bak = os.path.join(ROOT, 'work', 'tsv_backup_rewrite')
        os.makedirs(bak, exist_ok=True)
        for p, t in files.items():
            if not os.path.exists(os.path.join(bak, os.path.basename(p))):
                shutil.copy2(p, os.path.join(bak, os.path.basename(p)))
            io.open(p, 'w', encoding='utf-8').write(t)
        print('-> 적용 완료 (백업 %s)%s'
              % (bak, ' ★거부 %d건은 그대로 남았다' % len(bad) if bad else ''))
    else:
        print('[미리보기] 적용은 --write')
