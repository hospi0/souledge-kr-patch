# -*- coding: utf-8 -*-
"""사람이 직접 번역할 TSV — 본문에서 제어코드를 빼낸다.

  python tools/make_trsheet.py

원문에 `W9W0` `BW1` `EW0` `+y4` `h15` 같은 제어코드가 본문 사이에 섞여 있어
그대로는 번역하기 어렵다. 이걸 `{1}` `{2}` … 로 바꾸고 무슨 코드인지는 별도 열에 둔다.

- 줄바꿈은 `|` 한 글자로 (셀 안에서 눈에 잘 보이게)
- 고정 격자 채움 `＿` 는 지우고, 원래 칸 수는 «격자» 열에 적는다
- 번역할 때 `{1}` 같은 표시는 **그 자리에 그대로 두면** 된다. 위치는 옮겨도 된다.

되돌리기는 `merge_trsheet.py` 가 한다.
"""
import io, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'my files', '추출')
SRC = os.path.join(OUT, '01_스토리.tsv')
DST = os.path.join(OUT, '03_번역용.tsv')

# 제어코드: W<n> · BW<n> · EW<n> · +y<n> · -x<n> · h<n>  (붙어 있으면 한 덩어리)
CTRL = re.compile(r'(?:[BE]?W\d+|[+-][xy]\d+|h\d+)+')

NAME = {'0xCA800': '미츠루기', '0xDF000': '성미나', '0xF4000': '타키',
        '0x107800': '이룡', '0x11A000': '볼도', '0x131000': '소피티아',
        '0x14A800': '지크프리트', '0x160000': '록', '0x177800': '황성경',
        '0x18B800': '세르반테스'}


def unesc(s):
    return s.replace('\\t', '\t').replace('\\n', '\n').replace('\\\\', '\\')


if __name__ == '__main__':
    src = [l.split('\t') for l in
           io.open(SRC, encoding='utf-8').read().split('\n')[1:] if l.strip()]
    out = ['\t'.join(['번호', '캐릭터', '종류', '멤버', '항목', '페이지',
                      '오프셋', '본문B', '슬롯B', '격자',
                      '원문', '제어코드', '번역'])]
    n = 0
    for c in src:
        who = NAME.get(c[1])
        if not who:
            continue                       # 캐릭터 책·메시지만
        kind = '책' if c[2] == '2' else '진행메시지'
        t = unesc(c[7])
        grid = ''
        if '＿' in t:
            grid = str(len(t))             # 고정 격자 — 원래 칸 수
            t = t.replace('＿', '')
        codes = []

        def sub(m):
            codes.append(m.group(0))
            return '{%d}' % len(codes)

        body = CTRL.sub(sub, t).replace('\n', '|')
        n += 1
        out.append('\t'.join([
            str(n), who, kind, c[1], c[2], c[3], c[4], c[5], c[6], grid,
            body, ' '.join('{%d}=%s' % (i + 1, v) for i, v in enumerate(codes)),
            '']))
    io.open(DST, 'w', encoding='utf-8').write('\n'.join(out))
    print('%s — %d행' % (os.path.basename(DST), n))
    print()
    print('열: 번호 캐릭터 종류 멤버 항목 페이지 오프셋 본문B 슬롯B 격자 원문 제어코드 번역')
    print('  · 줄바꿈 = |     · 제어코드 = {1} {2} … (그 자리에 그대로 두면 됨)')
    print()
    for r in out[1:4]:
        f = r.split('\t')
        print('[%s] %s %s p%s' % (f[0], f[1], f[2], f[5]))
        print('   원문: %s' % f[10][:150])
        print('   코드: %s' % f[11])
