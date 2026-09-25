# -*- coding: utf-8 -*-
"""평문 번역표를 TSV 에 채우고 «바이트 예산»을 검산한다.

  python tools/merge_plain.py

- 한글은 BIOS 폰트 자리의 SJIS 코드로 인코딩해 길이를 잰다(2 B).
- 원문이 `＿`로 끝나면 고정 격자 → 번역 뒤를 `＿`로 채워 **정확히** 같은 길이로.
- 넘치면 그 행을 보고하고 채우지 않는다.
"""
import io, os, struct, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, r"C:\claude\project\tobal2-kr-patch\tools")
import build_bios_kr as K
import tr_plain

TSV = os.path.join(ROOT, 'my files', '추출',
                   sys.argv[1] if len(sys.argv) > 1 else '02_평문.tsv')
LO, HI = 0x8140, 0x9872


def enc(s):
    """번역문 -> 게임 바이트 (한글은 BIOS 폰트 자리의 SJIS 코드)"""
    out = bytearray()
    for ch in s:
        if ch.isascii():
            out.append(ord(ch))
        elif ch in K.KS:
            out += struct.pack('>H', K.code_of(ch))
        else:
            b = ch.encode('cp932')
            if len(b) != 2:
                raise SystemExit('★2바이트가 아닌 글자: %r' % ch)
            code = (b[0] << 8) | b[1]
            if not (LO <= code <= HI):
                raise SystemExit('★게임이 못 그리는 글자: %r (0x%04X)' % (ch, code))
            out += b
    return bytes(out)


if __name__ == '__main__':
    lines = io.open(TSV, encoding='utf-8').read().split('\n')
    head, rows = lines[0], [l for l in lines[1:] if l.strip()]
    out, done, over, skip = [head], 0, [], 0
    for ln in rows:
        c = ln.split('\t')
        key = (c[0], int(c[1], 16))
        kr = tr_plain.TR.get(key)
        if key in tr_plain.SKIP:
            skip += 1
        if kr:
            n = len(enc(kr))
            bud = int(c[2])
            grid = c[3].endswith('＿')
            if n > bud:
                over.append('%s %s  %d B > %d B  %s' % (c[0], c[1], n, bud, kr))
                kr = ''
            elif grid:
                pad = (bud - n) // 2
                if n + pad * 2 != bud:
                    over.append('%s %s  격자 %d B 를 ＿로 못 맞춘다 (%d B)'
                                % (c[0], c[1], bud, n))
                    kr = ''
                else:
                    kr = kr + '＿' * pad
                    done += 1
            else:
                done += 1
        c[4] = kr or ''
        out.append('\t'.join(c))
    io.open(TSV, 'w', encoding='utf-8').write('\n'.join(out))
    print('번역 채움 %d행 / 전체 %d행 (일부러 건너뜀 %d)' % (done, len(rows), skip))
    if over:
        print('★예산 초과 %d건:' % len(over))
        for o in over:
            print('   ' + o)
    else:
        print('예산 초과 없음 ✓')
