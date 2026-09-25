# -*- coding: utf-8 -*-
"""원본 매치가 «페이지 경계»를 넘어 참조하는지 잰다.

가설: len=0 토큰은 «페이지 종단자»(값 = 32*페이지번호 + 1)이고,
      페이지마다 압축 스트림이 독립이라 되참조 창이 페이지 시작에서 다시 열린다.
      ⇒ 그렇다면 경계를 넘는 매치가 원본에 «한 개도 없어야» 한다.
"""
import io, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A, B = 0xF8D80, 0xFBF34


def walk(src):
    """(토큰, 출력위치, 입력위치) 를 훑으며 페이지 경계를 기록한다."""
    out = bytearray()
    marks, cross, tot, near = [], [], 0, []
    i, n = 0, len(src)
    page_out, page_in = 0, 0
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
                ln, dist = v >> 11, v & 0x7FF
                if ln == 0:
                    marks.append((len(out), i, v))
                    page_out, page_in = len(out), i
                else:
                    tot += 1
                    src_pos = len(out) - dist
                    if src_pos < page_out:
                        cross.append((len(out), dist, page_out, len(out) - page_out))
                    else:
                        near.append(len(out) - page_out)
                    for _ in range(ln):
                        out.append(out[-dist] if 0 < dist <= len(out) else 0x20)
            fl >>= 1
    return out, marks, cross, tot


if __name__ == '__main__':
    d = open(os.path.join(ROOT, 'work', 'iso', 'SOUL.BNS'), 'rb').read()
    out, marks, cross, tot = walk(d[A:B])
    lines = ['항목 #2  해제 %d B / 종단자(len=0) %d개 / 매치 %d개' % (len(out), len(marks), tot)]
    lines.append('종단자 앞 12개 (출력위치, 입력위치, 값):')
    for m in marks[:12]:
        lines.append('   출력 %6d  입력 %6d  값 0x%04X   (값-1)/32 = %s'
                     % (m[0], m[1], m[2], (m[2] - 1) / 32))
    lines.append('')
    lines.append('★페이지 경계를 넘는 매치: %d개 / %d개' % (len(cross), tot))
    for c in cross[:10]:
        lines.append('   출력 %6d  거리 %4d  (페이지시작 %6d, 페이지안 %4d 째)' % c)
    txt = '\n'.join(lines)
    io.open(os.path.join(ROOT, 'work', 'pagewin.txt'), 'w', encoding='utf-8').write(txt)
    print(txt)
