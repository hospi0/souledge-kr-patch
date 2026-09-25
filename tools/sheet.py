# -*- coding: utf-8 -*-
"""번역용 원문 시트 — 캐릭터 하나치를 «최소 토큰» 으로 뽑는다.

  python tools/sheet.py 타키 [항목]

- 줄마다 «바이트 예산» 을 붙인다. 번역 줄은 그 이하여야 화면에 들어간다.
  (한글·한자 모두 2 B, ASCII 1 B)
- 제어코드는 ASCII 라 그대로 둔다: W<n> · BW1…EW0 · +y<n> · h<n>
"""
import io, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TSV = os.path.join(ROOT, 'my files', '추출', '01_스토리.tsv')

NAME = {'미츠루기': '0xCA800', '성미나': '0xDF000', '타키': '0xF4000',
        '이룡': '0x107800', '볼도': '0x11A000', '소피티아': '0x131000',
        '지크프리트': '0x14A800', '록': '0x160000', '황성경': '0x177800',
        '세르반테스': '0x18B800'}


def rows(member, entry):
    out = []
    for ln in io.open(TSV, encoding='utf-8').read().split('\n')[1:]:
        c = ln.split('\t')
        if len(c) >= 8 and c[1] == member and c[2] == entry:
            out.append(c)
    return out


def unesc(s):
    return s.replace('\\t', '\t').replace('\\n', '\n').replace('\\\\', '\\')


if __name__ == '__main__':
    who = sys.argv[1]
    entry = sys.argv[2] if len(sys.argv) > 2 else '2'
    m = NAME[who]
    rs = rows(m, entry)
    print('== %s  멤버 %s  항목 %s  %d쪽' % (who, m, entry, len(rs)))
    for c in rs:
        t = unesc(c[7])
        lines = t.split('\n')
        bud = [len(x.encode('cp932', 'replace')) for x in lines]
        print('\n[%s] 슬롯 %s B  줄예산 %s' % (c[3], c[6], ','.join(map(str, bud))))
        for x in lines:
            print('  ' + x)
