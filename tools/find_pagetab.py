# -*- coding: utf-8 -*-
"""«페이지별 오프셋 표» 를 찾는다.

후보 값 = 페이지의 ①해제 출력 오프셋 ②압축 입력 오프셋.
그 값들이 u16/u32 배열로 연달아 있는 자리를 SOUL.BNS·SLPS 전체에서 찾는다.
"""
import io, os, struct, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A, B = 0xF8D80, 0xFBF34
MEMBER = 0xF4000


def walk(src):
    out, marks = bytearray(), []
    i, n = 0, len(src)
    last = None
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
                    last = (len(out), i)
                else:
                    if last:
                        marks.append(last); last = None
                    for _ in range(ln):
                        out.append(out[-dist] if 0 < dist <= len(out) else 0x20)
            fl >>= 1
    if last:
        marks.append(last)
    return bytes(out), marks


def hunt(data, seq, label, base=0):
    """seq 의 앞 4개가 u16/u32(LE·BE)로 연달아 있는 자리"""
    got = []
    for w, endian in ((2, '<H'), (2, '>H'), (4, '<I'), (4, '>I')):
        pat = b''.join(struct.pack(endian, v) for v in seq[:4] if v < (1 << (8 * w)))
        if len(pat) < w * 4:
            continue
        i = 0
        while True:
            i = data.find(pat, i)
            if i < 0:
                break
            got.append('%s  %s%d @0x%X' % (label, endian, w * 8, base + i))
            i += 1
            if len(got) > 6:
                return got
    return got


if __name__ == '__main__':
    d = open(os.path.join(ROOT, 'work', 'iso', 'SOUL.BNS'), 'rb').read()
    out, marks = walk(d[A:B])
    outs = [0] + [m[0] for m in marks]
    ins = [0] + [m[1] for m in marks]
    print('페이지 %d개' % len(outs))
    print('  출력 오프셋 앞8: %s' % outs[:8])
    print('  입력 오프셋 앞8: %s' % ins[:8])
    print('  입력(멤버기준) 앞8: %s' % [(A - MEMBER) + x for x in ins[:8]])

    res = []
    for label, seq in (('출력오프셋', outs),
                       ('입력오프셋', ins),
                       ('입력(멤버기준)', [(A - MEMBER) + x for x in ins]),
                       ('입력(파일기준)', [A + x for x in ins])):
        res += hunt(d, seq, label + ' in SOUL.BNS')
    exe = open(os.path.join(ROOT, 'work', 'iso', 'SLPS_005.55'), 'rb').read()
    for label, seq in (('출력오프셋', outs), ('입력오프셋', ins)):
        res += hunt(exe, seq, label + ' in SLPS')
    print('\n'.join(res) if res else '★배열로는 못 찾음')
    io.open(os.path.join(ROOT, 'work', 'pagetab.txt'), 'w', encoding='utf-8').write(
        '페이지 %d개\n출력 %s\n입력 %s\n\n%s' % (len(outs), outs[:20], ins[:20],
                                              '\n'.join(res) or '못 찾음'))
