# -*- coding: utf-8 -*-
"""Soul Edge 압축 해제 — ★플래그 바이트는 «7토큰»이다 (비트7 미사용).

확정 근거 (압축 ↔ RAM 정답지 대조, 연속 3개 플래그가 정확히 맞음)
    ff = 1111111 -> 리터럴 7개  57 31 81 67 97 64 89
    f7 = 1110111 -> L L L M L L L :  f6 83 6e [1a1c->83 93 83] 5e 81 5b
    ef = 1101111 -> L L L L M L L :  8d dd 82 c5 [19bb->82 a2 82] a4 42

규칙
  · 플래그 바이트 1개 = 토큰 7개, **LSB 우선**, 비트 1 = 리터럴
  · 매치 = 빅엔디안 u16 : 길이 = (v>>12) + 2, 오프셋 = v & 0x0FFF
  · 오프셋 기준점은 아직 확정 전 — 링/뒤로거리 후보를 돌린다
"""
import io, os, sys, itertools

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def dec(src, *, mode, ring_init=0x20, rp0=0xFEE, addlen=2, limit=1 << 20):
    out = bytearray()
    ring = bytearray([ring_init] * 4096)
    rp = rp0
    i, n = 0, len(src)
    while i < n and len(out) < limit:
        fl = src[i]; i += 1
        for _ in range(7):                    # ★7개
            if i >= n or len(out) >= limit:
                break
            if fl & 1:
                c = src[i]; i += 1
                out.append(c); ring[rp] = c; rp = (rp + 1) & 4095
            else:
                if i + 1 >= n:
                    return bytes(out)
                v = (src[i] << 8) | src[i + 1]; i += 2
                ln = (v >> 12) + addlen
                off = v & 0xFFF
                if mode == 'back':
                    for _ in range(ln):
                        c = out[-off] if 0 < off <= len(out) else ring_init
                        out.append(c); ring[rp] = c; rp = (rp + 1) & 4095
                elif mode == 'ring':
                    for _ in range(ln):
                        c = ring[off & 4095]
                        out.append(c); ring[rp] = c
                        rp = (rp + 1) & 4095; off += 1
                else:                          # ringback : rp 기준 뒤로
                    p = (rp - off) & 4095
                    for _ in range(ln):
                        c = ring[p & 4095]
                        out.append(c); ring[rp] = c
                        rp = (rp + 1) & 4095; p += 1
            fl >>= 1
    return bytes(out)


if __name__ == '__main__':
    d = open(os.path.join(ROOT, 'work', 'iso', 'SOUL.BNS'), 'rb').read()
    A = int(sys.argv[1], 16) if len(sys.argv) > 1 else 0xF8D80
    blob = d[A:A + 0x3400]
    r = open(os.path.join(ROOT, 'work', 'ram_3.bin'), 'rb').read()
    keys = []
    for w in ('妖怪ハンター', '生年月日不明', '天賦古砕流', '流派', '氏名', 'センチ'):
        j = r.find(w.encode('cp932'))
        if j > 0:
            keys.append((w, r[j:j + 10]))
    out = []
    best = None
    for mode, ri, rp0, add in itertools.product(('ring', 'back', 'ringback'),
                                                (0x20, 0x00), (0xFEE, 0), (2, 3)):
        o = dec(blob, mode=mode, ring_init=ri, rp0=rp0, addlen=add)
        hit = [w for w, k in keys if k in o]
        out.append('%-8s ring=0x%02X rp0=0x%X len+%d -> %6dB 적중 %s'
                   % (mode, ri, rp0, add, len(o), hit if hit else '-'))
        if hit and (best is None or len(hit) > len(best[0])):
            best = (hit, mode, ri, rp0, add, o)
    if best:
        hit, mode, ri, rp0, add, o = best
        out.insert(0, '★★ %s ring=0x%02X rp0=0x%X len+%d — 적중 %s' % (mode, ri, rp0, add, hit))
        out.append('--- 앞부분 ---')
        out.append(o[:400].decode('cp932', 'replace').replace('\n', ' | '))
    io.open(os.path.join(ROOT, 'work', 'lz7.txt'), 'w', encoding='utf-8').write('\n'.join(out))
    print('\n'.join(out[:6]))
