# -*- coding: utf-8 -*-
"""블록을 풀어서 «글자별 SJIS 코드 + 한글 BIOS 가 그 코드로 그리는 글자»를 나란히 본다.

목적: 화면의 「新뎬닫」·「위틱」이 어디서 온 글자인지, 그리고
      한글 BIOS 가 일본어 코드를 어떻게 그리는지(빈칸인지 엉뚱한 한글인지) 확정.
"""
import io, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, r"C:\claude\project\tobal2-kr-patch\tools")
from selz_entry import decode
import build_bios_kr as K

# 한글 BIOS 의 코드 -> 글자 역표
REV = {}
try:
    for ch in K.CHARS if hasattr(K, 'CHARS') else []:
        REV[K.code_of(ch)] = ch
except Exception:
    pass
if not REV:
    # KS X 1001 순서로 «가»=0x889F 부터 11172 자가 아니라 2350 자 완성형
    import codecs
    for c in range(0xB0A1, 0xC9FF):
        hi, lo = c >> 8, c & 0xFF
        if not (0xA1 <= lo <= 0xFE):
            continue
        try:
            ch = bytes([hi, lo]).decode('euc-kr')
        except Exception:
            continue
        try:
            REV[K.code_of(ch)] = ch
        except Exception:
            pass


def show(off, size, label):
    d = open(os.path.join(ROOT, 'work', 'iso', 'SOUL.BNS'), 'rb').read()
    out, ctrl = decode(bytes(d[off:off + size]))
    lines = ['== %s  압축 %d B -> %d B, 제어 %d개' % (label, size, len(out), len(ctrl))]
    lines.append('[원문 cp932] ' + repr(out.decode('cp932', 'replace')))
    row = []
    i = 0
    while i < len(out):
        b = out[i]
        if b < 0x20:
            row.append('<%02X>' % b); i += 1; continue
        if 0x81 <= b <= 0x9F or 0xE0 <= b <= 0xEF:
            c = (b << 8) | out[i + 1]
            jp = bytes(out[i:i + 2]).decode('cp932', 'replace')
            kr = REV.get(c, '·빈칸·')
            row.append('%04X %s→%s' % (c, jp, kr)); i += 2
        else:
            row.append('%02X %s' % (b, chr(b) if 0x20 <= b < 0x7F else '?')); i += 1
    lines.append('[코드별] ' + ' | '.join(row[:40]))
    return '\n'.join(lines)


if __name__ == '__main__':
    txt = show(0xF8D80, 251, '블록 0xF8D80')
    io.open(os.path.join(ROOT, 'work', 'dumpblock.txt'), 'w', encoding='utf-8').write(txt)
    print(txt)
