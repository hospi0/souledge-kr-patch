# -*- coding: utf-8 -*-
"""SLPS 실행파일 디스어셈블 (Tobal 2 의 mips.dis 재사용).

  python tools/dis.py <RAM주소16진> [명령수]
PS-X EXE: 파일 0x800 -> RAM 0x80010000
"""
import io, os, sys, struct
sys.path.insert(0, r"C:\claude\project\tobal2-kr-patch\tools")
import mips

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE, FOFF = 0x80010000, 0x800

if __name__ == '__main__':
    pc = int(sys.argv[1], 16)
    cnt = int(sys.argv[2]) if len(sys.argv) > 2 else 64
    d = open(os.path.join(ROOT, 'work', 'iso', 'SLPS_005.55'), 'rb').read()
    off = FOFF + (pc - BASE)
    out = []
    for k in range(cnt):
        (w,) = struct.unpack_from('<I', d, off + k * 4)
        out.append('%08X  %08X  %s' % (pc + k * 4, w, mips.dis(w, pc + k * 4)))
    io.open(os.path.join(ROOT, 'work', 'dis.txt'), 'w', encoding='utf-8').write('\n'.join(out))
    print('\n'.join(out))
