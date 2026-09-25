# -*- coding: utf-8 -*-
"""항목을 «링 버퍼를 공유하며» 순서대로 푼다.

근거: 항목2 초반의 매치 오프셋(0x9bb·0xa1c)이 그 시점 출력 길이보다 크다.
     ⇒ 링이 앞 항목(0·1)에서 이미 채워져 있다는 뜻.
규칙(확정): 플래그 LSB 우선 · 비트1=리터럴 · 매치 BE u16 (상위4=len-add, 하위12=ring 색인)
"""
import io, os, sys, struct, itertools

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
M = 0xF4000


def run(d, entries, *, addlen, ring_init, rp0, want, upto):
    ring = bytearray([ring_init] * 4096)
    rp = rp0
    outs = []
    for k in range(upto + 1):
        a, b = entries[k], entries[k + 1] if k + 1 < len(entries) else len(d)
        src = d[M + a:M + b]
        out = bytearray()
        i, n = 0, len(src)
        while i < n:
            fl = src[i]; i += 1
            for _ in range(8):
                if i >= n:
                    break
                if (fl & 1):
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
    r = open(os.path.join(ROOT, 'work', 'ram_3.bin'), 'rb').read()
    keys = []
    for w in ('生年月日不明', 'センチ', '天賦古砕流', '妖怪ハンター', '氏名', '流派'):
        j = r.find(w.encode('cp932'))
        if j > 0:
            keys.append((w, r[j:j + 10]))
    out = []
    best = None
    for addlen, ri, rp0 in itertools.product((2, 3), (0x20, 0x00, 0xFF), (0, 0xFEE)):
        outs = run(d, entries, addlen=addlen, ring_init=ri, rp0=rp0, want=keys, upto=2)
        blob = b''.join(outs)
        hit = [w for w, k in keys if k in blob]
        out.append('len+%d ring=0x%02X rp0=0x%X -> %s  적중 %s'
                   % (addlen, ri, rp0, [len(x) for x in outs], hit if hit else '-'))
        if hit and (best is None or len(hit) > len(best[0])):
            best = (hit, addlen, ri, rp0, outs)
    if best:
        hit, addlen, ri, rp0, outs = best
        out.append('★ len+%d ring=0x%02X rp0=0x%X  적중 %s' % (addlen, ri, rp0, hit))
        b = outs[2]
        j = b.find(keys[0][1])
        out.append('   ' + b[max(0, j - 80):j + 200].decode('cp932', 'replace').replace('\n', ' | '))
    io.open(os.path.join(ROOT, 'work', 'lzchain.txt'), 'w', encoding='utf-8').write('\n'.join(out))
    print('\n'.join(out[:14]))
