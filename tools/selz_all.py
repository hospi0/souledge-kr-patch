# -*- coding: utf-8 -*-
"""항목 안의 «블록들»을 순서대로 전부 푼다.

블록은 길이 0 매치로 끝난다. 그 뒤에 다음 블록이 이어진다.
"""
import io, os, struct, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def one(src, i):
    """i 에서 블록 하나를 푼다. (출력, 다음 i) 반환."""
    out = bytearray()
    n = len(src)
    while i < n:
        fl = src[i]; i += 1
        for _ in range(7):
            if i >= n:
                return bytes(out), i
            if fl & 1:
                out.append(src[i]); i += 1
            else:
                if i + 1 >= n:
                    return bytes(out), i
                v = (src[i] << 8) | src[i + 1]; i += 2
                ln = v >> 11
                dist = v & 0x7FF
                if ln == 0:
                    return bytes(out), i
                for _ in range(ln):
                    out.append(out[-dist] if 0 < dist <= len(out) else 0x20)
            fl >>= 1
    return bytes(out), i


def blocks(src, cap=400):
    res, i = [], 0
    while i < len(src) and len(res) < cap:
        st = i
        o, i = one(src, i)
        if i <= st:
            break
        res.append((st, i - st, o))
        if not o:
            break
    return res


if __name__ == '__main__':
    d = open(os.path.join(ROOT, 'work', 'iso', 'SOUL.BNS'), 'rb').read()
    M = 0xF4000
    n = struct.unpack_from('<I', d, M)[0]
    offs = list(struct.unpack_from('<%dI' % n, d, M + 4))
    k = int(sys.argv[1]) if len(sys.argv) > 1 else 2
    a = M + offs[k]
    b = M + (offs[k + 1] if k + 1 < len(offs) else offs[k] + 0x4000)
    bs = blocks(d[a:b])
    lines = ['항목%d (0x%X~0x%X) 블록 %d개' % (k, a, b, len(bs))]
    for j, (st, sz, o) in enumerate(bs):
        t = o.decode('cp932', 'replace').replace('\n', ' | ')
        lines.append('[%02d] 0x%05X +%-5d -> %5dB  %s' % (j, a + st, sz, len(o), t[:150]))
    io.open(os.path.join(ROOT, 'work', 'blocks_%d.txt' % k), 'w', encoding='utf-8').write('\n'.join(lines))
    print(lines[0])
