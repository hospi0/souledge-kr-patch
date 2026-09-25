# -*- coding: utf-8 -*-
"""이룡 #207 — 번역 L7 이 원문 L7+L8 을 삼켜 이후가 한 줄씩 밀렸다. 14줄로 되맞춘다."""
import io, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from build_se import SPLIT

NEW = '|'.join([
    '{1}  ▼ 이룡이 자리 비운 사이 누군가',
    '나메시야를 습격해、{2}뭐라고！{3}{4}가장',
    '  {5}치에{6}가 {7}흉도{8}에 쓰러진 것이다',
    '  {9}「누구냐、{10}대체 누가 이런짓을‥！」',
    '{11} ‥‥파괴된 나메시야 앞에 쓰러져',
    '  있던 하치베에는 {12}떠돌이 방랑검사',
    '  {13}에게 습격당했다고 말한다{14}',
    ' ▼{15}「미츠루기 헤이시로」{16}라는 검사',
    ' 라면 그도 알았다{17}여러 나라를{18}도는',
    '{19}“고랑검사”{20}로서 이름은 일본',
    ' 전역에 떨쳐져 있다{21}하지만{22}「떠돌이',
    ' 방랑검사」{23}는 그뿐이 아니다',
    '{24} 대체、{25}누가 ‥‥‥',
    '{26}',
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
                if c[0] == '207' and c[ti].strip():
                    so = c[oi].split('|')
                    if len(NEW.split('|')) != len(so):
                        sys.exit('★줄 수 %d vs 원문 %d' % (len(NEW.split('|')), len(so)))
                    if PH.findall(NEW) != PH.findall(c[oi]):
                        print('원문:', PH.findall(c[oi]))
                        print('새것:', PH.findall(NEW))
                        sys.exit('★제어코드 열이 원문과 다름')
                    c[ti] = NEW
                    hit = True
                out.append('\t'.join(c))
            if hit:
                print('%s  14줄·제어코드 %d개 일치' % (fn, len(PH.findall(NEW))))
                if write:
                    io.open(path, 'w', encoding='utf-8').write('\n'.join(out))
    print('적용됨' if write else '[미리보기]')
