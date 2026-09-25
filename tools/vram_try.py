# -*- coding: utf-8 -*-
"""큰 덩어리 안에서 VRAM(1024x512 16bpp) 자리를 찾아 PNG 로 뽑는다.

  python tools/vram_try.py work/sav/blob_1_3818530.bin
"""
import os, sys
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = 1024, 512
SIZE = W * H * 2


def render(d, off, path):
    im = Image.new('RGB', (W, H))
    px = im.load()
    for y in range(H):
        base = off + y * W * 2
        row = d[base:base + W * 2]
        if len(row) < W * 2:
            break
        for x in range(W):
            w = row[x * 2] | (row[x * 2 + 1] << 8)
            px[x, y] = (((w >> 0) & 31) << 3, ((w >> 5) & 31) << 3, ((w >> 10) & 31) << 3)
    im.save(path)


def score(d, off):
    """VRAM 다움 — 0 이 아닌 바이트 비율이 적당한가"""
    s = d[off:off + SIZE]
    if len(s) < SIZE:
        return 0
    nz = sum(1 for k in range(0, SIZE, 512) if s[k] or s[k + 1])
    return nz / (SIZE // 512)


if __name__ == '__main__':
    d = open(sys.argv[1], 'rb').read()
    out = os.path.join(ROOT, 'work', 'sav')
    os.makedirs(out, exist_ok=True)
    cands = [0, 2 * 1024 * 1024, 2 * 1024 * 1024 + 0x10,
             len(d) - SIZE, len(d) - SIZE - 512 * 1024]
    best = None
    for off in cands:
        if off < 0 or off + SIZE > len(d):
            continue
        s = score(d, off)
        print('오프셋 0x%-8X 채움비율 %.2f' % (off, s))
        if best is None or s > best[1]:
            best = (off, s)
    for off, tag in ((best[0], 'best'), (2 * 1024 * 1024, '2M')):
        if 0 <= off and off + SIZE <= len(d):
            p = os.path.join(out, 'vram_%s.png' % tag)
            render(d, off, p)
            print('-> %s (0x%X)' % (p, off))
