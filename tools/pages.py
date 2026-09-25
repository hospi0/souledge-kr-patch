# -*- coding: utf-8 -*-
"""항목을 «페이지 슬롯»으로 자른다.

페이지는 본문 뒤를 NUL 로 채운 고정 슬롯이다.
슬롯 크기를 알면 번역문 예산이 정해진다.
"""
import io, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from selz_entry import decode

A, B = 0xF8D80, 0xFBF34


def split(out, minrun=16):
    """NUL 이 minrun 개 이상 이어지면 슬롯 경계로 본다."""
    pages, i, n = [], 0, len(out)
    while i < n:
        j = i
        while j < n:
            if out[j] == 0:
                k = j
                while k < n and out[k] == 0:
                    k += 1
                if k - j >= minrun:
                    break
                j = k
            else:
                j += 1
        body = out[i:j]
        k = j
        while k < n and out[k] == 0:
            k += 1
        pages.append((i, len(body), k - j))      # 시작, 본문길이, 패딩길이
        i = k
    return pages


if __name__ == '__main__':
    d = open(os.path.join(ROOT, 'work', 'iso', 'SOUL.BNS'), 'rb').read()
    out = decode(d[A:B])
    pg = split(out)
    lines = ['해제 %d B / 페이지 %d개' % (len(out), len(pg))]
    lines.append('번호   시작   본문   패딩   슬롯 | 본문 첫줄')
    for i, (s, b, p) in enumerate(pg):
        head = out[s:s + b].decode('cp932', 'replace').strip().split('\n')[0][:44]
        lines.append('%3d %6d %6d %6d %6d | %s' % (i, s, b, p, b + p, head))
    txt = '\n'.join(lines)
    io.open(os.path.join(ROOT, 'work', 'pages.txt'), 'w', encoding='utf-8').write(txt)
    print(txt[:3000])
