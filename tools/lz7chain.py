# -*- coding: utf-8 -*-
"""항목을 링 버퍼를 «공유»하며 순서대로 푼다 — 7토큰 규칙으로.

항목2 초반의 매치 오프셋(0x9bb)이 그 시점 출력보다 크다 ⇒ 링이 앞 항목에서 채워져 온다.
"""
import io, os, sys, struct, itertools

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
M = 0xF4000


def run(d, entries, upto, *, ring_init, rp0, addlen):
    ring = bytearray([ring_init] * 4096)
    rp = rp0
    outs = []
    for k in range(upto + 1):
        a = entries[k]
        b = entries[k + 1] if k + 1 < len(entries) else a + 0x4000
        src = d[M + a:M + b]
        out = bytearray()
        i, n = 0, len(src)
        while i < n:
            fl = src[i]; i += 1
            for _ in range(7):
                if i >= n:
                    break
                if fl & 1:
                    c = src[i]; i += 1
                    out.append(c); ring[rp] = c; rp = (rp + 1) & 4095
                else:
                    if i + 1 >= n:
                        break
                    v = (src[i] << 8) | src[i + 1]; i += 2
                    ln = (v >> 12) + addlen
                    off = v & 0xFFF
                    for _ in range(ln):
                        c = ring[off & 4095]
                        out.append(c); ring[rp] = c
                        rp = (rp + 1) & 4095; off += 1
                fl >>= 1
        outs.append(bytes(out))
    return outs


if __name__ == '__main__':
    d = open(os.path.join(ROOT, 'work', 'iso', 'SOUL.BNS'), 'rb').read()
    n = struct.unpack_from('<I', d, M)[0]
    entries = list(struct.unpack_from('<%dI' % n, d, M + 4))
    ram = open(os.path.join(ROOT, 'work', 'ram_3.bin'), 'rb').read()
    anchor = '天賦古砕流'.encode('cp932')
    j = ram.find(anchor)
    best = None
    out = []
    for ri, rp0, add in itertools.product((0x20, 0x00), (0xFEE, 0, 0xFFF), (2, 3)):
        outs = run(d, entries, 2, ring_init=ri, rp0=rp0, addlen=add)
        o = outs[2]
        i = o.find(anchor)
        sc = 0
        if i >= 0:
            m = 0
            while i + m < len(o) and j + m < len(ram) and o[i + m] == ram[j + m]:
                m += 1
            k = 0
            while i - k - 1 >= 0 and j - k - 1 >= 0 and o[i - k - 1] == ram[j - k - 1]:
                k += 1
            sc = m + k
        out.append('ring=0x%02X rp0=0x%X len+%d -> 항목2 %6dB  정답지 연속 %d B'
                   % (ri, rp0, add, len(o), sc))
        if best is None or sc > best[0]:
            best = (sc, ri, rp0, add, o, i)
    sc, ri, rp0, add, o, i = best
    out.insert(0, '★ 최고: ring=0x%02X rp0=0x%X len+%d — 연속 %d B' % (ri, rp0, add, sc))
    if i >= 0:
        out.append('--- 출력 ---')
        out.append(o[max(0, i - 250):i + 250].decode('cp932', 'replace').replace('\n', ' | '))
    io.open(os.path.join(ROOT, 'work', 'lz7chain.txt'), 'w', encoding='utf-8').write('\n'.join(out))
    print('\n'.join(out[:6]))
