# -*- coding: utf-8 -*-
"""디스크 전체에서 «긴 SJIS 문장»만 찾는다 — 짧은 덩어리는 전부 노이즈다.

12자 이상 연속이면 우연일 확률이 사실상 0 이다.
"""
import io, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG = ("F:/hospi/roms/ps roms/Soul Edge (Japan) (Rev 1)/"
       "Soul Edge (Japan) (Rev 1)/Soul Edge (Japan) (Rev 1).bin")
MIN = 12


def lead(b):
    return (0x81 <= b <= 0x9f) or (0xe0 <= b <= 0xef)


def scan(data, base=0):
    out = []
    i, n = 0, len(data) - 1
    cur = start = 0
    while i < n:
        h, l = data[i], data[i + 1]
        if lead(h) and 0x40 <= l <= 0xfc and l != 0x7f:
            if cur == 0:
                start = i
            cur += 1
            i += 2
        else:
            if cur >= MIN:
                out.append((base + start, data[start:i]))
            cur = 0
            i += 1
    if cur >= MIN:
        out.append((base + start, data[start:i]))
    return out


if __name__ == '__main__':
    path = sys.argv[1] if len(sys.argv) > 1 else IMG
    tag = os.path.basename(path)
    res = []
    with open(path, 'rb') as f:
        base = 0
        prev = b''
        while True:
            chunk = f.read(1 << 24)
            if not chunk:
                break
            res += scan(prev + chunk, base - len(prev))
            base += len(chunk)
            prev = chunk[-64:]
    lines = ['%s — 12자 이상 SJIS 구간 %d개' % (tag, len(res))]
    for off, s in res:
        try:
            t = s.decode('cp932')
        except Exception:
            continue
        lines.append('0x%09X  %s' % (off, t))
    io.open(os.path.join(ROOT, 'work', 'longjp.txt'), 'w', encoding='utf-8').write('\n'.join(lines))
    print('%d hits -> work/longjp.txt' % len(res))
