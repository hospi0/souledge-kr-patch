# -*- coding: utf-8 -*-
"""파일별 SJIS 문자열 분포 — 모집단이 어디 있는지 먼저 본다."""
import io, os, sys, glob, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def is_sjis_lead(b):
    return (0x81 <= b <= 0x9f) or (0xe0 <= b <= 0xef)


def runs(data, minlen=4):
    """SJIS 2바이트 문자가 minlen 자 이상 이어지는 구간."""
    out, i, n = [], 0, len(data)
    cur, start = 0, 0
    while i < n - 1:
        h, l = data[i], data[i + 1]
        if is_sjis_lead(h) and 0x40 <= l <= 0xfc and l != 0x7f:
            if cur == 0:
                start = i
            cur += 1
            i += 2
        else:
            if cur >= minlen:
                out.append((start, data[start:i]))
            cur = 0
            i += 1
    if cur >= minlen:
        out.append((start, data[start:i]))
    return out


if __name__ == '__main__':
    lines = []
    for p in sorted(glob.glob(os.path.join(ROOT, 'work', 'iso', '*'))):
        d = open(p, 'rb').read()
        r = runs(d)
        tot = sum(len(x[1]) for x in r)
        lines.append('=== %-14s %9d B  SJIS 덩어리 %5d개 / %7d B (%.2f%%)'
                     % (os.path.basename(p), len(d), len(r), tot, 100 * tot / max(1, len(d))))
        for off, s in r[:12]:
            try:
                t = s.decode('cp932')
            except Exception:
                t = repr(s[:40])
            lines.append('   0x%08X  %s' % (off, t[:70]))
    io.open(os.path.join(ROOT, 'work', 'sjis.txt'), 'w', encoding='utf-8').write('\n'.join(lines))
    print('ok -> work/sjis.txt')
