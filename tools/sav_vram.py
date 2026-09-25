# -*- coding: utf-8 -*-
"""DuckStation 세이브스테이트에서 «모든» zstd 덩어리를 꺼내 크기별로 나눈다.

  python tools/sav_vram.py "my files/미츠루기/1.sav"

PS1: RAM 2 MB · VRAM 1 MB(1024x512 16bpp) · SPU 512 KB.
VRAM 을 PNG 로 뽑아 «화면 글자가 텍스처인지» 눈으로 판정한다.
"""
import io, os, re, sys
import zstandard as zstd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def blobs(path):
    raw = open(path, 'rb').read()
    out = []
    for m in re.finditer(re.escape(b'\x28\xb5\x2f\xfd'), raw):
        try:
            d = zstd.ZstdDecompressor().decompressobj().decompress(raw[m.start():])
        except Exception:
            continue
        out.append((m.start(), d))
    return out


def vram_png(v, path):
    from PIL import Image
    im = Image.new('RGB', (1024, 512))
    px = im.load()
    for y in range(512):
        row = v[y * 2048:(y + 1) * 2048]
        for x in range(1024):
            w = row[x * 2] | (row[x * 2 + 1] << 8)
            px[x, y] = (((w >> 0) & 31) << 3, ((w >> 5) & 31) << 3, ((w >> 10) & 31) << 3)
    im.save(path)


if __name__ == '__main__':
    p = sys.argv[1]
    tag = os.path.splitext(os.path.basename(p))[0]
    os.makedirs(os.path.join(ROOT, 'work', 'sav'), exist_ok=True)
    seen = set()
    for off, d in blobs(p):
        if len(d) in seen:
            continue
        seen.add(len(d))
        name = 'blob_%s_%d.bin' % (tag, len(d))
        open(os.path.join(ROOT, 'work', 'sav', name), 'wb').write(d)
        print('0x%-8X %8d B -> %s' % (off, len(d), name))
        if len(d) == 1024 * 1024:
            o = os.path.join(ROOT, 'work', 'sav', 'vram_%s.png' % tag)
            vram_png(d, o)
            print('   ★VRAM -> %s' % o)
