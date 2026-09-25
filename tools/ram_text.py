# -*- coding: utf-8 -*-
"""RAM 이미지에서 «일본어 본문»을 전부 긁는다.

디스크엔 압축돼 있지만 RAM 엔 평문 SJIS 다. 본문은 `W<n>` 제어와 0x20 자간,
0x0A 개행이 섞이므로 «SJIS 2바이트 + 그 부속 ASCII»를 한 덩어리로 본다.
"""
import io, os, sys, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def lead(b):
    return (0x81 <= b <= 0x9f) or (0xe0 <= b <= 0xef)


def blocks(d, min_jp=6):
    """일본어 글자가 min_jp 자 이상 든 덩어리를 뽑는다."""
    out = []
    i, n = 0, len(d) - 1
    start, jp, run = None, 0, 0
    while i < n:
        b = d[i]
        if lead(b) and 0x40 <= d[i + 1] <= 0xfc and d[i + 1] != 0x7f:
            if start is None:
                start = i
            jp += 1
            run = 0
            i += 2
        elif b in (0x0a, 0x20) or 0x21 <= b <= 0x7e:
            if start is None:
                i += 1
                continue
            run += 1
            if run > 12:                      # 한참 ASCII 만 나오면 끝
                if jp >= min_jp:
                    out.append((start, d[start:i - run]))
                start, jp, run = None, 0, 0
            i += 1
        else:
            if start is not None and jp >= min_jp:
                out.append((start, d[start:i]))
            start, jp, run = None, 0, 0
            i += 1
    if start is not None and jp >= min_jp:
        out.append((start, d[start:]))
    return out


if __name__ == '__main__':
    p = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'work', 'ram_6D04.bin')
    d = open(p, 'rb').read()
    bs = blocks(d)
    lines = ['%s — 본문 덩어리 %d개' % (os.path.basename(p), len(bs))]
    tot = 0
    for off, s in bs:
        t = s.decode('cp932', 'replace')
        tot += len(s)
        lines.append('0x%08X (%4dB) %s' % (off, len(s), t.replace('\n', ' | ')))
    lines.insert(1, '총 %d B' % tot)
    io.open(os.path.join(ROOT, 'work', 'ram_text.txt'), 'w', encoding='utf-8').write('\n'.join(lines))
    print('덩어리 %d개 / %d B -> work/ram_text.txt' % (len(bs), tot))
