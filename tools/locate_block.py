# -*- coding: utf-8 -*-
"""압축 블록의 «위치»를 특정한다.

해제 결과에서 2글자 조각을 잔뜩 뽑아 디스크에서 찾고, 적중이 몰린 구간을 고른다.
LZ 라도 리터럴은 남으므로 «밀집 구간»이 곧 그 블록이다.
"""
import io, os, sys, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG = ("F:/hospi/roms/ps roms/Soul Edge (Japan) (Rev 1)/"
       "Soul Edge (Japan) (Rev 1)/Soul Edge (Japan) (Rev 1).bin")


def lead(b):
    return (0x81 <= b <= 0x9f) or (0xe0 <= b <= 0xef)


if __name__ == '__main__':
    ramp = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'work', 'ram_3.bin')
    a = int(sys.argv[2], 16) if len(sys.argv) > 2 else 0x130A3A
    n = int(sys.argv[3], 16) if len(sys.argv) > 3 else 0xD20
    ram = open(ramp, 'rb').read()
    txt = ram[a:a + n]

    frags = set()
    i = 0
    while i < len(txt) - 3:
        if lead(txt[i]) and lead(txt[i + 2]):
            frags.add(txt[i:i + 4])          # 한자 2글자 연속
            i += 2
        else:
            i += 1
    frags = [f for f in frags if len(set(f)) >= 3]
    print('조각 %d개' % len(frags))

    cnt = collections.Counter()
    with open(IMG, 'rb') as f:
        base, prev = 0, b''
        while True:
            c = f.read(1 << 24)
            if not c:
                break
            buf = prev + c
            for fr in frags:
                j = 0
                while True:
                    j = buf.find(fr, j)
                    if j < 0:
                        break
                    cnt[(base - len(prev) + j) >> 12] += 1     # 4KB 통
                    j += 1
            base += len(c)
            prev = c[-8:]
    out = ['조각 %d개 / 4KB 통별 적중 상위' % len(frags)]
    for k, v in cnt.most_common(20):
        out.append('  0x%09X  %d건' % (k << 12, v))
    io.open(os.path.join(ROOT, 'work', 'locate.txt'), 'w', encoding='utf-8').write('\n'.join(out))
    print('\n'.join(out[:12]))
