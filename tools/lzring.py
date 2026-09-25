# -*- coding: utf-8 -*-
"""확정된 규칙 + 4096 링 버퍼로 마무리한다.

여기까지 확정:
  · 블록 = SOUL.BNS 멤버 0xF4000 의 항목표(개수20+오프셋) 중 항목2 = 0xF8D80
  · 플래그 바이트, **LSB 우선**, 비트 1 = 리터럴
  · 매치 = 빅엔디안 u16, 상위 4비트 = 길이-2, 하위 12비트 = 오프셋
남은 것: 링 버퍼 초기값과 쓰기 위치 시작값.
"""
import io, os, sys, itertools

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def dec(src, *, ring_init, rp0, addlen=2, mode='idx', limit=0x3400):
    """mode: idx = ring[off] / back = ring[rp-off] / backm = ring[rp-off-1]"""
    out = bytearray()
    ring = bytearray([ring_init] * 4096)
    rp = rp0
    i, n = 0, len(src)
    while i < n and len(out) < limit:
        fl = src[i]; i += 1
        for k in range(8):
            if i >= n or len(out) >= limit:
                break
            if (fl >> k) & 1:
                b = src[i]; i += 1
                out.append(b); ring[rp] = b; rp = (rp + 1) & 4095
            else:
                if i + 1 >= n:
                    return bytes(out)
                v = (src[i] << 8) | src[i + 1]; i += 2
                ln = (v >> 12) + addlen
                off = v & 0xFFF
                if mode == 'back':
                    off = (rp - off) & 4095
                elif mode == 'backm':
                    off = (rp - off - 1) & 4095
                for _ in range(ln):
                    c = ring[off & 4095]
                    out.append(c); ring[rp] = c
                    rp = (rp + 1) & 4095; off += 1
    return bytes(out)


def score(b):
    n = ok = i = 0
    while i < len(b) - 1:
        h = b[i]
        if (0x81 <= h <= 0x9f or 0xe0 <= h <= 0xef) and 0x40 <= b[i + 1] <= 0xfc:
            ok += 1; i += 2
        else:
            i += 1
        n += 1
    return ok / max(1, n)


if __name__ == '__main__':
    A = int(sys.argv[1], 16) if len(sys.argv) > 1 else 0xF8D80
    d = open(os.path.join(ROOT, 'work', 'iso', 'SOUL.BNS'), 'rb').read()
    blob = d[A:A + 0x3400]
    # ★정답지 대조 — RAM 에서 뽑은 8바이트 조각이 나오면 확정이다
    keys = []
    for t in ('ram_3.bin', 'ram_4.bin'):
        p = os.path.join(ROOT, 'work', t)
        if os.path.exists(p):
            r = open(p, 'rb').read()
            for w in ('生年月日不明', 'センチ', '武器：', '流派：'):
                j = r.find(w.encode('cp932'))
                if j > 0:
                    keys.append(r[j:j + 10])
    res = []
    for ri, rp0, add, mode in itertools.product(
            (0x20, 0x00, 0x81, 0x40), (0, 0xFEE, 0xFF0, 0xFFE, 0xFFF, 1),
            (2, 3), ('idx', 'back', 'backm')):
        o = dec(blob, ring_init=ri, rp0=rp0, addlen=add, mode=mode)
        hit = sum(1 for k in keys if k in o)
        res.append((hit, round(score(o), 3), len(o), ri, rp0, add, mode, o))
    res.sort(reverse=True, key=lambda t: (t[0], t[1], t[2]))
    out = []
    for hit, s, ln, ri, rp0, add, mode, o in res[:5]:
        out.append('정답지적중 %d  점수 %.2f  %5dB  ring=0x%02X rp0=0x%X len+%d %s'
                   % (hit, s, ln, ri, rp0, add, mode))
        out.append('   ' + o[:300].decode('cp932', 'replace').replace('\n', ' | '))
    io.open(os.path.join(ROOT, 'work', 'lzring.txt'), 'w', encoding='utf-8').write('\n'.join(out))
    print(out[0])
