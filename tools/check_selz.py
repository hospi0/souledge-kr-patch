# -*- coding: utf-8 -*-
"""압축 항목 전수 검사 — 게임의 실제 해제 루틴(0x800982F0)을 unicorn 으로 돌려 원본과 풀린 크기를 비교한다.
끝 표시가 빠지거나 크기가 1바이트라도 다르면 실패. 이어서 대전 적재 자리(1P 끝 → 2P)를 모든 조합으로 계산한다.
  python -P tools/check_selz.py [원본 폴더] [한글판 폴더]"""
import os, struct, sys
from unicorn import Uc, UC_ARCH_MIPS, UC_MODE_MIPS32, UC_MODE_LITTLE_ENDIAN
from unicorn.mips_const import *
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = sys.argv[1] if len(sys.argv) > 1 else ROOT + '/work/iso'
B = sys.argv[2] if len(sys.argv) > 2 else ROOT + '/work/out'
rd = lambda d, n: open(os.path.join(d, n), 'rb').read()
ex = rd(A, 'SLPS_005.55'); code = ex[0x982F0 - 0x10000 + 0x800:][:0x9C]
assert rd(B, 'SLPS_005.55')[0x982F0 - 0x10000 + 0x800:][:0x9C] == code
u = Uc(UC_ARCH_MIPS, UC_MODE_MIPS32 | UC_MODE_LITTLE_ENDIAN); u.mem_map(0, 0x800000); u.mem_write(0x1000, code)
# 절대 점프(j)가 0x80098xxx 를 가리키므로 같은 자리에 둔다
u.mem_write(0x982F0, code); SRC, DST, END = 0x200000, 0x400000, 0x1000


def run(blob, lim):
    """blob = 항목부터 멤버 끝까지. (푼 크기, 읽은 크기, 푼 내용)"""
    u.mem_write(SRC, blob); u.reg_write(UC_MIPS_REG_A0, SRC); u.reg_write(UC_MIPS_REG_A1, DST); u.reg_write(UC_MIPS_REG_RA, END)
    try: u.emu_start(0x982F0, END, count=30000000)
    except Exception: return -1, -1, b''
    n = u.reg_read(UC_MIPS_REG_V0); return n, u.reg_read(UC_MIPS_REG_A0) - SRC, bytes(u.mem_read(DST, min(n, 0x200000)))


def main():
    sys.stdout.reconfigure(encoding='utf-8'); bad = cnt = 0; size = {}
    for name in ('SOUL.BNS', 'SOULOVL.BNS'):
        a, b = rd(A, name), rd(B, name)
        for m in range(0x800, len(a), 0x800):
            c = struct.unpack_from('<I', a, m)[0]
            if not 2 <= c <= 64: continue
            of = struct.unpack_from('<%dI' % c, a, m + 4)
            if not 4 + 4 * c <= of[0] <= 68 + 4 * c or any(y < x for x, y in zip(of, of[1:])): continue
            ob = struct.unpack_from('<%dI' % c, b, m + 4); end = a.find(b'\0' * 64, m + of[-1])
            end = min(end if end > 0 else len(a), m + 0x60000); moved = ob != of
            if moved: print('머리표 옮김 %s %X' % (name, m))
            for i in range(c):
                e = of[i + 1] if i + 1 < c else end - m; f = ob[i + 1] if i + 1 < c else ob[i] + e - of[i]
                if a[m + of[i]:m + e] == b[m + ob[i]:m + f]: continue
                x, l, _ = run(a[m + of[i]:m + of[i] + 0x40000], 0); y, k, _ = run(b[m + ob[i]:m + ob[i] + 0x40000], 0); cnt += 1
                if not (0 < x == y and k <= f - ob[i]):
                    bad += 1; print('⛔ %s %X #%d 풀린 크기 원본 %d / 한글 %d · 읽은 크기 %d / 칸 %d' % (name, m, i, x, y, k, f - ob[i]))
                if name == 'SOUL.BNS': size.setdefault(m, {})[i] = (x, y)
    print('바뀐 압축 항목 %d개 · 실패 %d' % (cnt, bad))
    # 대전: 1P 자료가 원본보다 더 풀리는 만큼 2P 자리가 밀린다
    push = {m: sum(max(y, 0) - x for x, y in s.values()) for m, s in size.items()}
    w = sorted(push.items(), key=lambda t: -t[1])
    print('캐릭터 자료가 원본보다 더 차지하는 크기: %s' % ', '.join('%X +%d' % t for t in w if t[1]) if any(push.values()) else '캐릭터 자료가 차지하는 크기 = 모두 원본과 같음')
    return bad


if __name__ == '__main__': sys.exit(1 if main() else 0)
