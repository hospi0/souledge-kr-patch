# -*- coding: utf-8 -*-
"""스토리_04 #207 — 줄 하나를 줄여 원문 줄 수(14)에 맞춘다.

마지막 줄 「‥‥‥」이 짧은데 앞줄과 합치면 폭을 넘어 자동 병합이 안 됐다.
앞줄을 줄여서 합친다: 「미츠루기만이 아니다」 -> 「미츠루기뿐 아니다」
"""
import io, os, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_se import SPLIT
from glyph_width import px

OLD13 = '미츠루기만이 아니다。{24} 대체、{25} 누가'
OLD14 = '‥‥‥{26}'
NEW = '미츠루기뿐 아니다。{24}대체、{25}누가 ‥‥‥{26}'

if __name__ == '__main__':
    print('새 줄 %d px' % px(NEW))
    done = False
    for dirp in SPLIT:
        p = os.path.join(dirp, '스토리_04.tsv')
        if not os.path.exists(p):
            continue
        lines = io.open(p, encoding='utf-8').read().split('\n')
        head = lines[0].split('\t')
        ti = head.index('번역')
        out = [lines[0]]
        for ln in lines[1:]:
            if not ln.strip():
                continue
            c = ln.split('\t')
            c += [''] * (len(head) - len(c))
            if c[0] == '207' and c[ti].strip():
                parts = c[ti].split('|')
                if OLD13 in parts and OLD14 in parts:
                    i = parts.index(OLD13)
                    parts[i] = NEW
                    del parts[i + 1]
                    c[ti] = '|'.join(parts)
                    done = True
                    print('%d줄 -> %d줄' % (len(parts) + 1, len(parts)))
            out.append('\t'.join(c))
        if done:
            shutil.copy2(p, os.path.join(ROOT, 'work', 'tsv_backup5',
                                         '스토리_04_before207.tsv'))
            io.open(p, 'w', encoding='utf-8').write('\n'.join(out))
            print('-> %s' % p)
            break
    if not done:
        print('★대상 줄을 못 찾음')
