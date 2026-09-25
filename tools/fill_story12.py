# -*- coding: utf-8 -*-
"""스토리_12.tsv 번역 채우기 (세르반테스 진행 메시지 4행).

32칸 고정 격자 — 낱말 사이는 전각 공백 `　`(2 B), 남는 칸은 `＿`로 채운다.
(반각 공백 1 B 를 쓰면 격자 바이트 수가 홀수가 되어 ＿로 못 맞춘다)
"""
import io, os, struct, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, r"C:\claude\project\tobal2-kr-patch\tools")
import build_bios_kr as K
from merge_plain import enc

P = os.path.join(ROOT, 'my files', '번역분할', '스토리_12.tsv')

TR = {
    '633': '세르반테스는　남하하여　지중해의　작은　섬으로　향했다',
    '634': '세르반테스는　남하하여　그리스로　향했다',
    '635': '세르반테스는　북상하여　독일로　향했다',
    '636': '세르반테스는　그리스로　향했다',
}

if __name__ == '__main__':
    lines = io.open(P, encoding='utf-8').read().split('\n')
    out = [lines[0]]
    for ln in lines[1:]:
        if not ln.strip():
            continue
        c = ln.split('\t')
        kr = TR.get(c[0])
        if kr:
            n = len(enc(kr))
            bud = int(c[7])                       # 본문B
            if n > bud:
                raise SystemExit('★%s 예산 초과 %d > %d' % (c[0], n, bud))
            c[12] = kr + '＿' * ((bud - n) // 2)
            print('%s  %d/%d B  %s' % (c[0], n, bud, c[12]))
        out.append('\t'.join(c))
    io.open(P, 'w', encoding='utf-8').write('\n'.join(out))
    print('-> %s' % P)
