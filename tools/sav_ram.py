# -*- coding: utf-8 -*-
"""DuckStation 세이브스테이트(`DUCKCV`)에서 RAM 덩어리를 꺼낸다.

본체는 zstd 로 눌려 있다. 0x28B52FFD 자리를 찾아 풀고, 1MB 넘는 것만 남긴다.
"""
import io, os, re, sys
import zstandard as zstd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def ram(path):
    raw = open(path, 'rb').read()
    best = b''
    for m in re.finditer(re.escape(b'\x28\xb5\x2f\xfd'), raw):
        try:
            d = zstd.ZstdDecompressor().decompressobj().decompress(raw[m.start():])
        except Exception:
            continue
        if len(d) > len(best):
            best = d
    return best


if __name__ == '__main__':
    for p in sys.argv[1:]:
        d = ram(p)
        tag = os.path.splitext(os.path.basename(p))[0]
        out = os.path.join(ROOT, 'work', 'ram_%s.bin' % tag)
        open(out, 'wb').write(d)
        print('%s -> %s  %d B' % (os.path.basename(p), os.path.basename(out), len(d)))
