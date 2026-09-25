# -*- coding: utf-8 -*-
"""RAM 과 디스크의 «같은 바이트열»을 찾는다.

게임이 CD 에서 읽어온 «압축 블록»이 RAM 에 남아 있으면, 그 짝으로 코덱을 읽을 수 있다.
디스크는 엣지마스터 텍스트가 있는 구간(SOUL.BNS 뒷부분)만 색인한다.
"""
import io, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG = ("F:/hospi/roms/ps roms/Soul Edge (Japan) (Rev 1)/"
       "Soul Edge (Japan) (Rev 1)/Soul Edge (Japan) (Rev 1).bin")
LO, HI = 0x1B700000, 0x1B900000        # 텍스트 근처 2MB
W, STEP = 32, 8


def build_index():
    with open(IMG, 'rb') as f:
        f.seek(LO)
        d = f.read(HI - LO)
    idx = {}
    for i in range(0, len(d) - W, STEP):
        w = d[i:i + W]
        if len(set(w)) < 14:            # ⛔0 채움·반복 구간은 잡음이다
            continue
        idx.setdefault(w, i)
    return d, idx


if __name__ == '__main__':
    ramp = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'work', 'ram_3.bin')
    d, idx = build_index()
    ram = open(ramp, 'rb').read()[:0x200000]         # 메인 RAM 2MB 만
    hits = []
    for i in range(0, len(ram) - W):
        w = ram[i:i + W]
        if len(set(w)) < 14:
            continue
        j = idx.get(w)
        if j is not None:
            hits.append((i, LO + j))
    # 연속 구간으로 묶기
    runs = []
    for i, j in hits:
        if runs and i - runs[-1][1] <= W and (j - runs[-1][3]) == (i - runs[-1][1]):
            runs[-1][1], runs[-1][3] = i, j
        else:
            runs.append([i, i, j, j])
    runs.sort(key=lambda r: r[1] - r[0], reverse=True)
    out = ['%s ↔ 디스크 0x%X~0x%X : 일치 구간 %d개 (긴 순)'
           % (os.path.basename(ramp), LO, HI, len(runs))]
    for a, b, c, e in runs[:25]:
        out.append('  RAM 0x%06X~0x%06X (%d B)  ←  디스크 0x%09X' % (a, b + W, b + W - a, c))
    io.open(os.path.join(ROOT, 'work', 'match.txt'), 'w', encoding='utf-8').write('\n'.join(out))
    print(out[0])
