# -*- coding: utf-8 -*-
"""멤버 0xF4000 의 «항목 20개»를 전부 풀어서 무슨 텍스트인지 본다.

멤버 머리 = u32 항목수 + u32 오프셋들 (멤버 시작 기준).
항목 #2(0x4D80) 가 타키 책이라는 건 실기로 확인했다.
"""
import io, os, struct, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from selz_entry import decode

MEMBER = 0xF4000
END = 0x107800


def clean(s):
    return ''.join(c if c not in '\n\r\t' else ' ' for c in s)


if __name__ == '__main__':
    d = open(os.path.join(ROOT, 'work', 'iso', 'SOUL.BNS'), 'rb').read()
    n = struct.unpack_from('<I', d, MEMBER)[0]
    offs = [struct.unpack_from('<I', d, MEMBER + 4 + i * 4)[0] for i in range(n)]
    print('항목 %d개  오프셋: %s' % (n, [hex(o) for o in offs]))
    lines = ['멤버 0x%X  항목 %d개' % (MEMBER, n)]
    for i, o in enumerate(offs):
        e = offs[i + 1] if i + 1 < n else (END - MEMBER)
        a, b = MEMBER + o, MEMBER + e
        if not (MEMBER < b <= END) or b <= a:
            lines.append('[%2d] 0x%05X  ★범위 이상' % (i, o))
            continue
        try:
            out, ctrl = decode(d[a:b])
        except Exception as ex:
            lines.append('[%2d] 0x%05X  ★해제 실패 %s' % (i, o, ex))
            continue
        t = clean(out.decode('cp932', 'replace'))
        lines.append('[%2d] 압축 %6d B -> %6d B  제어 %3d개 | %s'
                     % (i, b - a, len(out), len(ctrl), t[:150]))
    txt = '\n'.join(lines)
    io.open(os.path.join(ROOT, 'work', 'member_map.txt'), 'w', encoding='utf-8').write(txt)
    print(txt)
