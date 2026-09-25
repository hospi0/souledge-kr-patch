# -*- coding: utf-8 -*-
"""문자표(VRAM 에 구울 코드 목록)를 찾는다.

★실기 2026-08-29: 본문을 한글 코드로 바꿨더니 틀·초상·쪽번호는 나오는데 «글자만 전부
  빈 칸». Tobal 2 와 같은 함정 — 목록에 없는 코드는 VRAM 에 안 구워진다.
  → [[reference_ps1_korean_bios_font]]

찾는 법: 본문에 쓰인 «고유 SJIS 코드»들이 RAM 안에 배열로 늘어서 있는 자리를 찾는다.
"""
import io, os, sys, struct, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def codes(b):
    out = []
    i = 0
    while i < len(b) - 1:
        h = b[i]
        if (0x81 <= h <= 0x9f or 0xe0 <= h <= 0xef) and 0x40 <= b[i + 1] <= 0xfc:
            out.append((h << 8) | b[i + 1]); i += 2
        else:
            i += 1
    return out


if __name__ == '__main__':
    ram = open(os.path.join(ROOT, 'work', 'ram_3.bin'), 'rb').read()
    text = ram[0x130576:0x130576 + 293] + ram[0x1307D8:0x1307D8 + 438]
    uniq = sorted(set(codes(text)))
    print('본문 고유 코드 %d개' % len(uniq))

    # RAM 전체에서 «그 코드들이 몰려 있는» 구간을 찾는다
    hits = collections.Counter()
    for c in uniq:
        for pat in (struct.pack('>H', c), struct.pack('<H', c)):
            i = 0
            while True:
                i = ram.find(pat, i)
                if i < 0:
                    break
                hits[i >> 8] += 1        # 256B 통
                i += 1
    out = ['본문 고유 코드 %d개 / 256B 통별 적중 상위' % len(uniq)]
    for k, v in hits.most_common(15):
        out.append('  RAM 0x%06X  %d건' % (k << 8, v))
    io.open(os.path.join(ROOT, 'work', 'chartab.txt'), 'w', encoding='utf-8').write('\n'.join(out))
    print('\n'.join(out[:10]))
