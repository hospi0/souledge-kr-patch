# -*- coding: utf-8 -*-
"""«거리 0» 매치가 실제로 무슨 바이트를 내는지 조사한다.

내 디코더는 거리 0 을 0x20 으로 때운다. 그게 틀리면
 ①해제 결과가 원본과 다르고
 ②재압축은 그 틀린 값을 구워 넣어 화면이 전멸한다 — in-place 는 멀쩡한 이유가 된다.
"""
import io, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A, B = 0xF8D80, 0xFBF34


def walk(src):
    out, zero = bytearray(), []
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
                if dist == 0:
                    zero.append((len(out), ln))
                for _ in range(ln):
                    out.append(out[-dist] if 0 < dist <= len(out) else 0x20)
            fl >>= 1
    return bytes(out), zero


if __name__ == '__main__':
    d = open(os.path.join(ROOT, 'work', 'iso', 'SOUL.BNS'), 'rb').read()
    out, zero = walk(d[A:B])
    lines = ['거리 0 매치 %d개 / 해제 %d B' % (len(zero), len(out))]
    lines.append('총 %d B 를 «내가 0x20 으로 때운» 셈' % sum(l for _, l in zero))
    lines.append('')
    lines.append('앞 12개 — 그 앞뒤 문맥 (내 해제 기준)')
    for op, ln in zero[:12]:
        pre = out[max(0, op - 16):op]
        post = out[op + ln:op + ln + 16]
        lines.append('  출력 %6d 길이 %2d | 앞 %r  뒤 %r'
                     % (op, ln, pre.decode('cp932', 'replace'),
                        post.decode('cp932', 'replace')))
    # 그 자리들이 «본문 안» 인지 «패딩 안» 인지
    inbody = sum(1 for op, ln in zero if out[max(0, op - 1)] not in (0, 0x20))
    lines.append('')
    lines.append('바로 앞 바이트가 NUL/공백이 아닌 경우: %d개 (본문 한가운데라는 뜻)' % inbody)
    txt = '\n'.join(lines)
    io.open(os.path.join(ROOT, 'work', 'dist0.txt'), 'w', encoding='utf-8').write(txt)
    print(txt)
