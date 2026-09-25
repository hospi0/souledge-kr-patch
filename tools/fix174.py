# -*- coding: utf-8 -*-
"""타키 #174 — 번역이 원문 L4·L5 를 한 줄로 합쳐 이후가 한 칸씩 밀렸다. 통째로 되맞춘다."""
import io, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_se import SPLIT

NEW = '|'.join([
    '',
    '   ▼ 타키의 칼은 전에 없던 파동을',
    '   받고、{1} 비명을 지르고 있다。',
    '{2} 「아무래도 이번에야말로 {3}진짜{4} 가',
    '        　　　나올 것 같아 ‥。」',
    '{5}   ▼ 배에 올라탄 타키。',
    '{6}   그곳에는 수상한 빛을 뿜는',
    '  {7} 검 두 자루{8}와 그것을 양손에 쥔',
    '   한 사람의 남자가 있었다。',
    '{9} 「크크{10}큭‥ {11}기다리고 있었다‥。',
    '{12}     네 놈 의 R{13} 강 한 영 혼{14} 을、',
    ' {15}       이 세르반테스 의',
    '   　　{16} 성스러운 검{17} 에 바쳐라！」',
    '   {18}',
])

PH = re.compile(r'\{\d+\}')

if __name__ == '__main__':
    write = '--write' in sys.argv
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
            out, hit = [lines[0]], False
            for ln in lines[1:]:
                if not ln.strip():
                    continue
                c = (ln.split('\t') + [''] * len(head))[:len(head)]
                if c[0] == '174' and c[ti].strip():
                    so = c[oi].split('|')
                    if len(NEW.split('|')) != len(so):
                        print('★줄 수 안 맞음 %d vs 원문 %d'
                              % (len(NEW.split('|')), len(so)))
                        sys.exit(1)
                    if PH.findall(NEW) != PH.findall(c[oi]):
                        print('★제어코드 열이 원문과 다름')
                        print('  원문:', PH.findall(c[oi]))
                        print('  새것:', PH.findall(NEW))
                        sys.exit(1)
                    c[ti] = NEW
                    hit = True
                out.append('\t'.join(c))
            if hit:
                print('%s  14줄·제어코드 %d개 일치'
                      % (fn, len(PH.findall(NEW))))
                if write:
                    io.open(path, 'w', encoding='utf-8').write('\n'.join(out))
    print('적용됨' if write else '[미리보기] 적용은 --write')
