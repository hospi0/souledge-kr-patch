# -*- coding: utf-8 -*-
"""매치 한 건을 현미경으로 본다.

파일 0xF8E9A 의 매치 `19 bb` 는 `82 a2 82` (3B) 를 만든다(정답지 대조로 확인).
그 시점까지 디코드한 뒤, 출력에서 `82 a2 82` 가 실제로 어디 있는지 찾아
오프셋 0x9bb 와의 관계를 읽는다.
"""
import io, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
START = 0xF8D80
MATCH_AT = 0xF8E9A          # `19 bb`
WANT = bytes.fromhex('82a282')

if __name__ == '__main__':
    d = open(os.path.join(ROOT, 'work', 'iso', 'SOUL.BNS'), 'rb').read()
    out = bytearray()
    ring = bytearray([0x20] * 4096)
    rp = 0xFEE
    i = START
    log = []
    while i < MATCH_AT:
        fl = d[i]; i += 1
        for _ in range(7):
            if i >= MATCH_AT:
                break
            if fl & 1:
                c = d[i]; i += 1
                out.append(c); ring[rp] = c; rp = (rp + 1) & 4095
            else:
                v = (d[i] << 8) | d[i + 1]; i += 2
                ln = (v >> 12) + 2
                off = v & 0xFFF
                log.append((len(out), off, ln))
                for _ in range(ln):
                    c = ring[off & 4095]
                    out.append(c); ring[rp] = c
                    rp = (rp + 1) & 4095; off += 1
            fl >>= 1

    lines = ['매치 직전: 출력 %d B, rp=0x%X' % (len(out), rp)]
    lines.append('출력 꼬리 48B: ' + out[-48:].hex(' '))
    pos = []
    k = 0
    while True:
        k = out.find(WANT, k)
        if k < 0:
            break
        pos.append(k)
        k += 1
    lines.append('출력에서 `82 a2 82` 위치: %s' % pos)
    lines.append('오프셋 필드 0x9BB = %d' % 0x9BB)
    for p in pos:
        lines.append('   위치 %d -> 뒤로거리 %d / rp-p = %d / 4096-거리 = %d'
                     % (p, len(out) - p, (rp - p) & 4095, 4096 - (len(out) - p)))
    lines.append('앞선 매치들 (출력위치, 오프셋, 길이): %s' % log[:12])
    io.open(os.path.join(ROOT, 'work', 'probe.txt'), 'w', encoding='utf-8').write('\n'.join(lines))
    print('\n'.join(lines[:10]))
