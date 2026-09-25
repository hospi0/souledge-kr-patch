# -*- coding: utf-8 -*-
"""블록 시작이 확정됐으니(0xF8D80) 규칙만 맞춘다.

멤버 0xF4000 = 개수 20 + 오프셋표. 텍스트는 항목2 = 파일 0xF8D80, 12,724 B.
첫 바이트 f7 이 플래그로 보인다.
"""
import io, os, sys, itertools

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

PACKS = {
    'A': lambda a, b: (((a << 8 | b) >> 12) + 2, (a << 8 | b) & 0xFFF),
    'B': lambda a, b: ((b & 0x0F) + 2, a | ((b & 0xF0) << 4)),
    'C': lambda a, b: ((a & 0x0F) + 2, b | ((a & 0xF0) << 4)),
    'D': lambda a, b: (((a << 8 | b) & 0x0F) + 2, (a << 8 | b) >> 4),
    'E': lambda a, b: (((b << 8 | a) >> 12) + 2, (b << 8 | a) & 0xFFF),
}


def dec(src, *, msb, lit, pack, back, limit=0x800):
    out = bytearray()
    f = PACKS[pack]
    i, n = 0, len(src)
    while i < n and len(out) < limit:
        fl = src[i]; i += 1
        for k in range(8):
            if i >= n or len(out) >= limit:
                break
            bit = (fl >> (7 - k)) & 1 if msb else (fl >> k) & 1
            if bit == lit:
                out.append(src[i]); i += 1
            else:
                if i + 1 >= n:
                    return bytes(out)
                ln, off = f(src[i], src[i + 1]); i += 2
                if back:
                    if off == 0 or off > len(out):
                        return bytes(out)
                    for _ in range(ln):
                        out.append(out[-off])
                else:
                    if off >= len(out):
                        return bytes(out)
                    for _ in range(ln):
                        out.append(out[off]); off += 1
    return bytes(out)


def score(b):
    n = ok = i = 0
    while i < len(b) - 1:
        h, l = b[i], b[i + 1]
        if (0x81 <= h <= 0x9f or 0xe0 <= h <= 0xef) and 0x40 <= l <= 0xfc:
            ok += 1; i += 2
        elif b[i] in (0x0a, 0x20) or 0x30 <= b[i] <= 0x7a:
            i += 1
        else:
            i += 1; n += 1
            continue
        n += 1
    return ok / max(1, n)


if __name__ == '__main__':
    A = int(sys.argv[1], 16) if len(sys.argv) > 1 else 0xF8D80
    d = open(os.path.join(ROOT, 'work', 'iso', 'SOUL.BNS'), 'rb').read()
    blob = d[A:A + 0x3400]
    res = []
    for msb, lit, pack, back in itertools.product((True, False), (1, 0), PACKS, (True, False)):
        o = dec(blob, msb=msb, lit=lit, pack=pack, back=back)
        res.append((score(o), len(o), msb, lit, pack, back, o))
    res.sort(reverse=True, key=lambda t: (t[0], t[1]))
    out = []
    for s, ln, msb, lit, pack, back, o in res[:5]:
        out.append('점수 %.2f  %4dB  msb=%s lit=%d pack=%s back=%s'
                   % (s, ln, msb, lit, pack, back))
        out.append('   ' + o[:220].decode('cp932', 'replace').replace('\n', ' | '))
    io.open(os.path.join(ROOT, 'work', 'lzfix.txt'), 'w', encoding='utf-8').write('\n'.join(out))
    print(out[0])
