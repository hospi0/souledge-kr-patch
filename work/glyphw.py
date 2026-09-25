# -*- coding: utf-8 -*-
"""BIOS 글리프에서 «전진 폭»을 뽑는다.

실측(스샷): 한글 잉크 13~15 -> 전진 16 / 「 잉크 6 -> 8 / 、 잉크 4 -> 8
=> 잉크가 «왼쪽 8칸» 안에 다 들어가면 반각(8px), 아니면 전각(16px).
"""
import functools, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIOS = os.path.join(ROOT, 'dist', 'SCPH1001K_SE.BIN')
FONT_AT, STRIDE = 0x066000, 30
_d = None


def _seq(code):
    lead, tr = code >> 8, code & 0xFF
    return (lead - 0x81) * 188 + (tr - 0x40) - (1 if tr > 0x7F else 0)


def bitmap(code):
    global _d
    if _d is None:
        _d = open(BIOS, 'rb').read()
    i = _seq(code) - 886
    off = FONT_AT + i * STRIDE
    if i < 0 or off + STRIDE > len(_d):
        return None
    return [(_d[off + r * 2] << 8) | _d[off + r * 2 + 1] for r in range(15)]


def dump(ch):
    b = ch.encode('cp932', 'replace')
    if len(b) != 2:
        return
    code = (b[0] << 8) | b[1]
    rows = bitmap(code)
    print('%s 0x%04X' % (ch, code))
    if rows is None:
        print('   범위밖')
        return
    for v in rows:
        print('   ' + ''.join('#' if v >> (15 - k) & 1 else '.' for k in range(16)))


if __name__ == '__main__':
    import sys
    for ch in (sys.argv[1] if len(sys.argv) > 1 else '「、。▼『가'):
        dump(ch)
