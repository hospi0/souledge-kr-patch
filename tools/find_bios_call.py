# -*- coding: utf-8 -*-
"""BIOS 한자 ROM 을 쓰는지 판정 — `Krom2RawAdd` = B(0x51) 호출을 찾는다.

PS1 BIOS 호출 관용구 (MIPS, little-endian):
    li   $t2, 0xB0      -> 24 0A 00 B0  (0x240A00B0)
    li   $t1, 0x51      -> 24 09 00 51  (0x24090051)
    jr   $t2            -> 01 40 00 08  (0x01400008)
글꼴 관련 B 함수: 0x51 Krom2RawAdd / 0x52 Krom2Offset
→ [[reference_ps1_korean_bios_font]]
"""
import io, os, re, sys, glob, struct

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LI_T2_B0 = struct.pack('<I', 0x240A00B0)
JR_T2 = struct.pack('<I', 0x01400008)


def li_t1(n):
    return struct.pack('<I', 0x24090000 | n)


if __name__ == '__main__':
    out = []
    for p in sorted(glob.glob(os.path.join(ROOT, 'work', 'iso', '*'))):
        d = open(p, 'rb').read()
        nb0 = d.count(LI_T2_B0)
        njr = d.count(JR_T2)
        hits = []
        for fn in (0x51, 0x52):
            pat = li_t1(fn)
            for m in re.finditer(re.escape(pat), d):
                o = m.start()
                # 앞뒤 6워드 안에 li $t2,0xB0 와 jr $t2 가 같이 있으면 진짜 호출
                w = d[max(0, o - 24):o + 28]
                if LI_T2_B0 in w and JR_T2 in w:
                    hits.append((fn, o))
        out.append('%-14s  li$t2,0xB0 %4d개 / jr$t2 %4d개 / **Krom2 호출 %d개**'
                   % (os.path.basename(p), nb0, njr, len(hits)))
        for fn, o in hits[:10]:
            out.append('    B(0x%02X) @0x%08X' % (fn, o))
    txt = '\n'.join(out)
    io.open(os.path.join(ROOT, 'work', 'bioscall.txt'), 'w', encoding='utf-8').write(txt)
    print(txt)
