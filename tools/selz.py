# -*- coding: utf-8 -*-
"""Soul Edge (PS1) 텍스트 압축 — 해제기.

★형식 (RAM 정답지와 바이트 대조로 확정, 2026-08-29)
  · 플래그 1바이트 = **토큰 7개** (비트 7 미사용), **LSB 우선**, 비트 1 = 리터럴
  · 매치 = 빅엔디안 u16
        길이 = v >> 11        (5비트)
        거리 = v & 0x07FF     (11비트, 출력 뒤로)
  · 길이 0 = 종단
  · 사전 없음. 순수 슬라이딩 윈도우(2048).

컨테이너
  `.BNS` → 0x800 정렬 멤버(앞에 0x10 널) → `u32 개수 + u32 오프셋표` → 항목별 스트림
  엣지마스터 프로필: SOUL.BNS 멤버 0xF4000 / 항목2 = 0xF8D80
"""
import io, os, struct, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def decompress(src, limit=1 << 22):
    out = bytearray()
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
                    return bytes(out)
                v = (src[i] << 8) | src[i + 1]; i += 2
                ln = v >> 11
                dist = v & 0x7FF
                if ln == 0:
                    return bytes(out)
                for _ in range(ln):
                    out.append(out[-dist] if 0 < dist <= len(out) else 0x20)
            fl >>= 1
    return bytes(out)


def entries(d, member):
    n = struct.unpack_from('<I', d, member)[0]
    offs = list(struct.unpack_from('<%dI' % n, d, member + 4))
    return offs


if __name__ == '__main__':
    d = open(os.path.join(ROOT, 'work', 'iso', 'SOUL.BNS'), 'rb').read()
    M = 0xF4000
    offs = entries(d, M)
    k = int(sys.argv[1]) if len(sys.argv) > 1 else 2
    a = M + offs[k]
    b = M + (offs[k + 1] if k + 1 < len(offs) else offs[k] + 0x4000)
    o = decompress(d[a:b])
    open(os.path.join(ROOT, 'work', 'dec_%d.bin' % k), 'wb').write(o)

    ram = open(os.path.join(ROOT, 'work', 'ram_3.bin'), 'rb').read()
    R = 0x130576
    m = 0
    while m < len(o) and R + m < len(ram) and o[m] == ram[R + m]:
        m += 1
    lines = ['항목%d  압축 %d B -> 해제 %d B' % (k, b - a, len(o)),
             '정답지(RAM 0x%X)와 앞에서부터 %d B 일치 %s'
             % (R, m, '★전부' if m >= min(len(o), len(ram) - R) else '')]
    lines.append('--- 앞부분 ---')
    lines.append(o[:500].decode('cp932', 'replace').replace('\n', ' | '))
    io.open(os.path.join(ROOT, 'work', 'selz.txt'), 'w', encoding='utf-8').write('\n'.join(lines))
    print('\n'.join(lines[:2]))
