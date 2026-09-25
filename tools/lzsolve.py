# -*- coding: utf-8 -*-
"""RAM 정답지에 맞춰 LZ 규칙을 확정한다.

관측으로 확정한 것:
  · 매치 토큰 = 빅엔디안 u16, 상위 4비트 = 길이, 하위 12비트 = 오프셋
    (`1a 1c` -> `83 93 83` = 3바이트)
  · 플래그 `ff` 뒤에 리터럴 8개가 그대로 나온다
남은 것: 플래그 비트 순서·극성, 오프셋 해석(링 색인 / 뒤로 거리), 길이 보정.
"""
import io, os, sys, itertools

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG = ("F:/hospi/roms/ps roms/Soul Edge (Japan) (Rev 1)/"
       "Soul Edge (Japan) (Rev 1)/Soul Edge (Japan) (Rev 1).bin")


def dec(src, *, msb, lit_bit, mode, addlen, limit):
    """mode 'ring' = 4096 링 색인 / 'back' = 현재 위치에서 뒤로 거리."""
    out = bytearray()
    ring = bytearray(4096)
    rp = 0
    i, n = 0, len(src)
    while i < n and len(out) < limit:
        fl = src[i]; i += 1
        for k in range(8):
            if i >= n or len(out) >= limit:
                break
            bit = (fl >> (7 - k)) & 1 if msb else (fl >> k) & 1
            if bit == lit_bit:
                b = src[i]; i += 1
                out.append(b); ring[rp] = b; rp = (rp + 1) & 4095
            else:
                if i + 1 >= n:
                    return bytes(out)
                v = (src[i] << 8) | src[i + 1]; i += 2
                ln = (v >> 12) + addlen
                off = v & 0xFFF
                for _ in range(ln):
                    if mode == 'ring':
                        c = ring[off & 4095]
                        off += 1
                    else:
                        c = out[-off] if 0 < off <= len(out) else 0x20
                    out.append(c); ring[rp] = c; rp = (rp + 1) & 4095
    return bytes(out)


if __name__ == '__main__':
    ram = open(os.path.join(ROOT, 'work', 'ram_3.bin'), 'rb').read()
    key = '妖怪ハンター'.encode('cp932')
    ki = ram.find(key)
    target = ram[ki:ki + 120]
    lo = 0x1B818E00
    with open(IMG, 'rb') as f:
        f.seek(lo)
        blob = f.read(0x3000)
    res = []
    for start in range(0, 0x300):
        for msb, lit, mode, add in itertools.product(
                (True, False), (1, 0), ('ring', 'back'), (2, 3)):
            o = dec(blob[start:], msb=msb, lit_bit=lit, mode=mode,
                    addlen=add, limit=0x1200)
            if target[:40] in o:
                res.append((lo + start, msb, lit, mode, add, o))
                break
        if len(res) >= 2:
            break
    out = ['정답지 %s / 후보 %d개' % (key.decode('cp932'), len(res))]
    for st, msb, lit, mode, add, o in res:
        out.append('★ start=0x%09X msb=%s lit=%d mode=%s len+%d  출력 %d B'
                   % (st, msb, lit, mode, add, len(o)))
        out.append('   ' + o[:300].decode('cp932', 'replace').replace('\n', ' | '))
    io.open(os.path.join(ROOT, 'work', 'lzsolve.txt'), 'w', encoding='utf-8').write('\n'.join(out))
    print(out[0])
