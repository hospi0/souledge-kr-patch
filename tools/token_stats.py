# -*- coding: utf-8 -*-
"""원본 스트림이 «실제로 쓰는» 토큰 범위를 뽑는다.

대조 실험(원문 그대로 재압축)도 깨졌다 ⇒ 내 압축기가 게임이 못 읽는 형태를 낸다.
원본이 안 쓰는 형태를 찾아 금지하면 된다.
"""
import io, os, sys, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def tokens(src):
    out, toks = bytearray(), []
    i, n = 0, len(src)
    while i < n:
        fl = src[i]; i += 1
        for _ in range(7):
            if i >= n:
                break
            if fl & 1:
                out.append(src[i]); i += 1
                toks.append(('L', src[i - 1], len(out)))
            else:
                if i + 1 >= n:
                    break
                v = (src[i] << 8) | src[i + 1]; i += 2
                ln, dist = v >> 11, v & 0x7FF
                toks.append(('C' if ln == 0 else 'M', (ln, dist), len(out)))
                if ln:
                    for _ in range(ln):
                        out.append(out[-dist] if 0 < dist <= len(out) else 0x20)
            fl >>= 1
    return toks, bytes(out)


if __name__ == '__main__':
    d = open(os.path.join(ROOT, 'work', 'iso', 'SOUL.BNS'), 'rb').read()
    toks, out = tokens(d[0xF8D80:0xFBF34])
    ln_c = collections.Counter()
    di_c = collections.Counter()
    overlap = 0
    dist_gt_pos = 0
    ctrl = collections.Counter()
    for t, val, pos in toks:
        if t == 'M':
            ln, dist = val
            ln_c[ln] += 1
            di_c[dist // 128] += 1
            if dist < ln:
                overlap += 1
            if dist > pos - ln:
                dist_gt_pos += 1
        elif t == 'C':
            ctrl[val[1]] += 1
    lines = ['토큰 %d개 (해제 %d B)' % (len(toks), len(out))]
    lines.append('길이 분포: %s' % sorted(ln_c.items()))
    lines.append('길이 최대 %d / 최소 %d' % (max(ln_c), min(ln_c)))
    lines.append('거리 128단위 분포: %s' % sorted(di_c.items()))
    lines.append('거리 최대 %d' % max(dist for t, val, p in toks
                                    if t == 'M' for dist in [val[1]]))
    lines.append('겹치는 매치(거리<길이) %d개' % overlap)
    lines.append('제어 값 상위: %s' % ctrl.most_common(12))
    io.open(os.path.join(ROOT, 'work', 'tokstat.txt'), 'w', encoding='utf-8').write('\n'.join(lines))
    print('\n'.join(lines))
