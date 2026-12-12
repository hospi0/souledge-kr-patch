# -*- coding: utf-8 -*-
r"""여러 DuckStation 스테이트에서 «모든 화면에서 늘 0» 인 RAM 구간 찾기 (2026-12-11 BIOS 글꼴 내장 조사)
  RAM 시작 = 실행 파일 코드 조각(0x80010E1C 64B)을 덩어리에서 찾아 맞춤.
  python tools/free_ram_states.py [최소 크기 B=2048]"""
import os, sys, glob
import numpy as np           # tools/dis.py 가 표준 dis 를 가리므로 numpy 를 먼저
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from sav_ram import ram as sav_blob
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    need = int(sys.argv[1]) if len(sys.argv) > 1 else 2048
    ex = open(os.path.join(ROOT, 'work', 'out', 'SLPS_005.55'), 'rb').read()
    key = ex[0x161C:0x161C + 64]
    paths = sorted(glob.glob(os.path.join(ROOT, 'my files', '**', '*.sav'), recursive=True)) + [os.path.join(ROOT, 'work', 'states', 'user_1210', 'movelist.sav')]
    nz = bytearray(0x200000)            # 한 번이라도 0 아닌 곳 표시
    used = 0
    for p in paths:
        b = sav_blob(p)
        i = b.find(key)
        if i < 0: print('코드 못 찾음', p); continue
        r = b[i - 0x0E1C - 0x10000 + 0x0: i - 0x0E1C - 0x10000 + 0x200000]   # 0x80010E1C → RAM 오프셋 0x10E1C
        base = i - 0x10E1C
        r = b[base:base + 0x200000]
        for k in range(0, len(r), 1):
            pass
        import numpy as np
        a = np.frombuffer(r, np.uint8)
        m = np.frombuffer(bytes(nz), np.uint8) | (a != 0)
        nz = bytearray(m.tobytes()); used += 1
        print('%-40s RAM 시작 %X' % (os.path.relpath(p, ROOT), base))
    import numpy as np
    z = np.frombuffer(bytes(nz), np.uint8) == 0
    # 연속 0 구간
    runs = []; s = None
    for k in range(0x10000, 0x200000):
        if z[k]:
            if s is None: s = k
        elif s is not None:
            if k - s >= need: runs.append((s, k - s))
            s = None
    print('스테이트 %d개 모두 0 인 구간(%dB 이상):' % (used, need))
    for s, n in sorted(runs, key=lambda x: -x[1])[:20]:
        print('  %08X ~ %08X  %6d B' % (0x80000000 + s, 0x80000000 + s + n, n))


if __name__ == '__main__':
    main()
