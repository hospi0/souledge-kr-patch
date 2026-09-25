# -*- coding: utf-8 -*-
"""해제 루틴 후보를 찾는다 — LZ 특유의 명령 조합으로.

찾는 지문
  · `andi rX, rY, 0x0FFF` / `0x00FF` / `0x000F`  (오프셋·길이 마스크)
  · `srl rX, rY, 4` / `8`                        (니블·바이트 쪼개기)
  · `lbu` + `sb` 가 한 루프 안에 몰려 있음        (바이트 복사)
PS-X EXE: 파일 0x800 -> RAM 0x80010000
"""
import io, os, sys, struct, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, r"C:\claude\project\tobal2-kr-patch\tools")
import mips

BASE, FOFF = 0x80010000, 0x800


def load():
    d = open(os.path.join(ROOT, 'work', 'iso', 'SLPS_005.55'), 'rb').read()
    return d


def op(w):
    return (w >> 26) & 0x3F


if __name__ == '__main__':
    d = load()
    n = (len(d) - FOFF) // 4
    words = struct.unpack_from('<%dI' % n, d, FOFF)
    # 후보: andi ...,0x0FFF
    seeds = [i for i, w in enumerate(words)
             if op(w) == 0x0C and (w & 0xFFFF) in (0x0FFF, 0x07FF, 0x00FF)]
    out = ['andi 마스크 후보 %d개' % len(seeds)]
    # 주변 64명령 안에 lbu·sb 가 몇 개인지로 점수
    ranked = []
    for i in seeds:
        a, b = max(0, i - 48), min(n, i + 48)
        seg = words[a:b]
        lbu = sum(1 for w in seg if op(w) == 0x24)
        sb = sum(1 for w in seg if op(w) == 0x28)
        srl = sum(1 for w in seg if (w >> 26) == 0 and (w & 0x3F) == 0x02)
        ranked.append((lbu + sb + srl, lbu, sb, srl, i))
    ranked.sort(reverse=True)
    for sc, lbu, sb, srl, i in ranked[:12]:
        out.append('  RAM 0x%08X (파일 0x%06X)  점수 %d (lbu %d sb %d srl %d)'
                   % (BASE + i * 4, FOFF + i * 4, sc, lbu, sb, srl))
    io.open(os.path.join(ROOT, 'work', 'decomp.txt'), 'w', encoding='utf-8').write('\n'.join(out))
    print('\n'.join(out[:8]))
