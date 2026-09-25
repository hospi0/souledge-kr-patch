# -*- coding: utf-8 -*-
"""원본이 «절대 안 쓰는» 토큰 조합을 내 압축기가 쓰는지 찾는다.

원문 그대로 재압축해도 깨진다 ⇒ 게임의 해제기가 내 스트림을 다르게 읽는다.
원본이 회피하는 조합을 찾아 금지하면 된다.
"""
import io, os, sys, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from selz_entry import decode, fit_exact

A, B = 0xF8D80, 0xFBF34


def toks(src):
    out, res = bytearray(), []
    i, n = 0, len(src)
    while i < n:
        fl = src[i]; i += 1
        for _ in range(7):
            if i >= n:
                break
            if fl & 1:
                out.append(src[i]); i += 1
            else:
                if i + 1 >= n:
                    break
                v = (src[i] << 8) | src[i + 1]; i += 2
                ln, dist = v >> 11 or 32, v & 0x7FF
                res.append((ln, dist, len(out)))
                for _ in range(ln):
                    out.append(out[-dist] if 0 < dist <= len(out) else 0x20)
            fl >>= 1
    return res


def stat(t, label):
    ln = collections.Counter(x[0] for x in t)
    di = collections.Counter(x[1] for x in t)
    ov = [x for x in t if x[1] < x[0]]
    return {
        'label': label, 'n': len(t),
        'len_min': min(ln), 'len_max': max(ln),
        'dist_min': min(di), 'dist_max': max(di),
        'overlap': len(ov),
        'ov_dists': sorted({x[1] for x in ov}),
        'lens': sorted(ln),
    }


if __name__ == '__main__':
    d = open(os.path.join(ROOT, 'work', 'iso', 'SOUL.BNS'), 'rb').read()
    src = d[A:B]
    out = decode(src)
    mine, _ = fit_exact(out, len(src))
    a, b = stat(toks(src), '원본'), stat(toks(mine), '내 압축')
    lines = []
    for s in (a, b):
        lines.append('%s: 매치 %d개  길이 %d~%d  거리 %d~%d  겹침 %d개  겹침거리 %s'
                     % (s['label'], s['n'], s['len_min'], s['len_max'],
                        s['dist_min'], s['dist_max'], s['overlap'], s['ov_dists'][:12]))
        lines.append('   쓰는 길이: %s' % s['lens'])
    lines.append('')
    lines.append('원본이 안 쓰는데 내가 쓰는 길이: %s'
                 % sorted(set(b['lens']) - set(a['lens'])))
    lines.append('원본이 안 쓰는데 내가 쓰는 «겹침 거리»: %s'
                 % sorted(set(b['ov_dists']) - set(a['ov_dists'])))
    txt = '\n'.join(lines)
    io.open(os.path.join(ROOT, 'work', 'cmptok.txt'), 'w', encoding='utf-8').write(txt)
    print(txt)
