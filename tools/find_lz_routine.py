# -*- coding: utf-8 -*-
"""해제 루틴을 «명령 지문»으로 찾는다.

역산으로 확정한 동작에서 코드가 반드시 하는 일:
  · 플래그 바이트를 LSB 부터 본다        -> `andi rX,rY,1` + `srl rZ,rW,1`
  · 2바이트를 합쳐 토큰을 만든다          -> `sll rX,rY,8` + `or`
  · 바이트를 읽고 쓴다                    -> `lbu` / `sb`
128명령 창마다 이 넷이 모두 있는지 세어 점수를 매긴다.
"""
import io, os, struct

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE, FOFF = 0x80010000, 0x800


def feats(w):
    o = w >> 26
    fn = w & 0x3F
    sh = (w >> 6) & 0x1F
    return {
        'andi1': o == 0x0C and (w & 0xFFFF) == 1,
        'srl1': o == 0 and fn == 0x02 and sh == 1,
        'sll8': o == 0 and fn == 0x00 and sh == 8,
        'srl4': o == 0 and fn == 0x02 and sh == 4,
        'lbu': o == 0x24,
        'sb': o == 0x28,
        'or': o == 0 and fn == 0x25,
    }


if __name__ == '__main__':
    d = open(os.path.join(ROOT, 'work', 'iso', 'SLPS_005.55'), 'rb').read()
    n = (len(d) - FOFF) // 4
    words = struct.unpack_from('<%dI' % n, d, FOFF)
    F = [feats(w) for w in words]
    W = 128
    best = []
    for a in range(0, n - W, 8):
        seg = F[a:a + W]
        c = {k: sum(1 for f in seg if f[k]) for k in seg[0]}
        if c['andi1'] and c['srl1'] and c['lbu'] and c['sb']:
            sc = (min(c['andi1'], 2) * 3 + min(c['srl1'], 2) * 3
                  + c['sll8'] * 2 + c['srl4'] * 2 + min(c['lbu'], 4) + min(c['sb'], 4))
            best.append((sc, a, c))
    best.sort(reverse=True)
    out = ['후보 %d개 (128명령 창)' % len(best)]
    seen = set()
    for sc, a, c in best:
        k = a // 64
        if k in seen:
            continue
        seen.add(k)
        out.append('  RAM 0x%08X  점수 %2d  andi1 %d srl1 %d sll8 %d srl4 %d lbu %d sb %d'
                   % (BASE + a * 4, sc, c['andi1'], c['srl1'], c['sll8'],
                      c['srl4'], c['lbu'], c['sb']))
        if len(seen) >= 10:
            break
    io.open(os.path.join(ROOT, 'work', 'lzroutine.txt'), 'w', encoding='utf-8').write('\n'.join(out))
    print('\n'.join(out))
