# -*- coding: utf-8 -*-
"""가설: 길이 필드 5비트에서 «0 = 32» 다 (제어 토큰이 아니라 최장 매치).

근거: 페이지 끝마다 값이 «32씩 증가»하는 무리로 나온다
      (0x2F4,0x314,0x334,0x354,0x374 …) — 거리를 32씩 밀며 이어 복사하는 모양.
판정: ①시작보다 앞을 참조하는 매치가 사라지는가
      ②텍스트다움이 유지되는가
"""
import io, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from decode_quality import score

A, B = 0xF8D80, 0xFBF34


def dec(src, zero_is_32):
    out, under = bytearray(), 0
    i, n = 0, len(src)
    while i < n:
        fl = src[i]; i += 1
        for _ in range(7):
            if i >= n:
                break
            if fl & 1:
                out.append(src[i]); i += 1
            else:
                if i + 1 >= n:
                    break
                v = (src[i] << 8) | src[i + 1]; i += 2
                ln, dist = v >> 11, v & 0x7FF
                if ln == 0:
                    if not zero_is_32:
                        fl >>= 1
                        continue
                    ln = 32
                if dist > len(out):
                    under += 1
                for _ in range(ln):
                    out.append(out[-dist] if 0 < dist <= len(out) else 0x20)
            fl >>= 1
    return bytes(out), under


if __name__ == '__main__':
    d = open(os.path.join(ROOT, 'work', 'iso', 'SOUL.BNS'), 'rb').read()
    lines = []
    for z in (False, True):
        out, under = dec(d[A:B], z)
        s = [score(out[k:k + 512]) for k in range(0, len(out), 512)]
        lines.append('0=%-2s  해제 %6d B  시작앞참조 %3d개  텍스트다움 평균 %.1f%% 최저 %.1f%%'
                     % ('32' if z else '무시', len(out), under,
                        100 * sum(s) / len(s), 100 * min(s)))
        if z:
            io.open(os.path.join(ROOT, 'work', 'len32_out.txt'), 'w',
                    encoding='utf-8').write(out.decode('cp932', 'replace'))
            open(os.path.join(ROOT, 'work', 'len32_out.bin'), 'wb').write(out)
    txt = '\n'.join(lines)
    io.open(os.path.join(ROOT, 'work', 'len32.txt'), 'w', encoding='utf-8').write(txt)
    print(txt)
