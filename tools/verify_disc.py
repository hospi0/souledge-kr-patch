# -*- coding: utf-8 -*-
"""구운 디스크에서 SOUL.BNS 를 되읽어 «내가 넣은 한글»이 그대로인지 확인한다."""
import io, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from selz import decompress

IMG = ("F:/hospi/roms/ps roms/Soul Edge (Japan) (Rev 1)/"
       "Soul Edge (Japan) (Rev 1).bin")
SEC, USER, HDR = 2352, 2048, 24
LBA = 195708


def read_file(img, lba, size):
    out = bytearray()
    with open(img, 'rb') as f:
        while len(out) < size:
            f.seek(lba * SEC + HDR)
            out += f.read(USER)
            lba += 1
    return bytes(out[:size])


if __name__ == '__main__':
    d = read_file(IMG, LBA, 0x120000)
    mine = open(os.path.join(ROOT, 'work', 'SOUL_KR.BNS'), 'rb').read()
    lines = []
    same = d[:0x120000] == mine[:0x120000]
    lines.append('디스크 되읽기 == 내 SOUL_KR.BNS : %s' % ('일치' if same else '★불일치'))
    for off, size, tag in ((0xF8D80, 251, 'page1'), (0xF8E95, 382, 'page2')):
        o = decompress(d[off:off + size])
        lines.append('--- %s : 해제 %d B' % (tag, len(o)))
        lines.append(o.decode('cp932', 'replace')[:200])
    io.open(os.path.join(ROOT, 'work', 'verify.txt'), 'w', encoding='utf-8').write('\n'.join(lines))
    print(lines[0])
