# -*- coding: utf-8 -*-
"""원문의 «줄 중간 마침표» 자리에 「、」를 되살린다.

  python work/addcomma.py [--write]

일본어 마침표를 일괄 삭제하면서 두 문장이 붙어버렸다
(「지리산그 산기슭의」 「사당요괴「맹노탁요」」).
원문에서 «줄 끝이 아닌» 「。」 자리를 찾아, 그 뒤에 곧바로 오는 `{n}` 앞에 「、」를 넣는다.
⛔`{n}` 없이 글자가 이어지는 자리는 위치를 못 잡으니 «목록만» 내고 손으로 처리한다.
"""
import io, os, re, shutil, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from build_se import SPLIT

SEP = '、。！？」』）”’‥・'


def spots(o):
    """원문에서 «줄 끝이 아닌» 。 뒤에 붙는 {n} 들"""
    out = []
    for mm in re.finditer('。', o):
        tail = o[mm.end():]
        if not re.sub(r'\{\d+\}|[\s　]', '', tail):
            continue
        m2 = re.match(r'^[\s　]*(\{\d+\})', tail)
        out.append(m2.group(1) if m2 else None)
    return out


if __name__ == '__main__':
    write = '--write' in sys.argv
    files, done, manual = {}, [], []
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
            out, touched = [lines[0]], False
            for ln in lines[1:]:
                if not ln.strip():
                    continue
                c = (ln.split('\t') + [''] * len(head))[:len(head)]
                if c[ki] == '책' and c[ti].strip():
                    so, dl = c[oi].split('|'), c[ti].split('|')
                    for i, o in enumerate(so):
                        if i >= len(dl):
                            break
                        for ph in spots(o):
                            if ph is None:
                                manual.append((c[0], i, o, dl[i]))
                                continue
                            if ph not in dl[i]:
                                manual.append((c[0], i, o, dl[i]))
                                continue
                            j = dl[i].index(ph)
                            prev = re.sub(r'[\s　]', '', dl[i][:j])[-1:]
                            if not prev or prev in SEP:
                                continue          # 이미 구분돼 있다
                            dl[i] = dl[i][:j] + '、' + dl[i][j:]
                            done.append('%s L%d' % (c[0], i))
                            touched = True
                    c[ti] = '|'.join(dl)
                out.append('\t'.join(c))
            if touched:
                files[path] = '\n'.join(out)
    print('「、」 넣은 자리 %d곳' % len(set(done)))
    print('손으로 봐야 하는 자리 %d곳' % len(manual))
    io.open(os.path.join(ROOT, 'work', 'manual_comma.txt'), 'w', encoding='utf-8').write(
        '\n'.join('#%s L%d\n   원|%s|\n   번|%s|' % x for x in manual))
    if write:
        bak = os.path.join(ROOT, 'work', 'tsv_backup_comma')
        os.makedirs(bak, exist_ok=True)
        for p, t in files.items():
            if not os.path.exists(os.path.join(bak, os.path.basename(p))):
                shutil.copy2(p, os.path.join(bak, os.path.basename(p)))
            io.open(p, 'w', encoding='utf-8').write(t)
        print('-> 적용 완료')
