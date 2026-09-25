# -*- coding: utf-8 -*-
"""연속 해제 — len=0 은 «종단이 아니라 구분 표시»라는 가설.

근거(실기 2026-08-29): page1 블록을 «내용·크기 모두 동일»하게 되썼는데도 화면이 깨졌다.
        내 압축기는 그 자리에 종단 토큰을 박는데, 원본은 거기서 끝나지 않고
        곧바로 2페이지 본문이 이어진다(연속 해제 때 확인).
  ⇒ 항목 전체가 «끊기지 않는 한 스트림». 되참조 윈도도 계속 이어진다.
"""
import io, os, sys, struct

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def decode(src, limit=1 << 20):
    """연속 해제. (출력, len0 이 나온 출력위치 목록)"""
    out = bytearray()
    marks = []
    i, n = 0, len(src)
    while i < n and len(out) < limit:
        fl = src[i]; i += 1
        for _ in range(7):
            if i >= n or len(out) >= limit:
                break
            if fl & 1:
                out.append(src[i]); i += 1
            else:
                if i + 1 >= n:
                    return bytes(out), marks
                v = (src[i] << 8) | src[i + 1]; i += 2
                ln, dist = v >> 11, v & 0x7FF
                if ln == 0:
                    marks.append((len(out), v))
                    continue
                for _ in range(ln):
                    out.append(out[-dist] if 0 < dist <= len(out) else 0x20)
            fl >>= 1
    return bytes(out), marks


if __name__ == '__main__':
    d = open(os.path.join(ROOT, 'work', 'iso', 'SOUL.BNS'), 'rb').read()
    o, marks = decode(d[0xF8D80:0xFBF34])
    ram = open(os.path.join(ROOT, 'work', 'ram_3.bin'), 'rb').read()
    R = 0x130576
    m = 0
    while m < len(o) and R + m < len(ram) and o[m] == ram[R + m]:
        m += 1
    lines = ['연속 해제 %d B / len0 표시 %d개' % (len(o), len(marks)),
             '정답지(RAM 0x%X)와 앞에서부터 %d B 일치' % (R, m),
             'len0 위치 앞 10: %s' % [(p, hex(v)) for p, v in marks[:10]],
             '--- 앞 700자 ---',
             o[:1400].decode('cp932', 'replace')]
    io.open(os.path.join(ROOT, 'work', 'cont2.txt'), 'w', encoding='utf-8').write('\n'.join(lines))
    print('\n'.join(lines[:3]))
