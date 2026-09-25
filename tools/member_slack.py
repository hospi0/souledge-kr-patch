# -*- coding: utf-8 -*-
"""멤버 끝에 «남는 자리»가 있는지 잰다.

항목이 원본보다 커지면 뒤 항목을 밀고 오프셋 표를 고쳐야 한다.
그러려면 멤버 끝에 여유가 있어야 한다. 멤버는 0x800 정렬이다.
"""
import os, struct, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ISO = os.path.join(ROOT, 'work', 'iso')
NAME = {'0xCA800': '미츠루기', '0xDF000': '성미나', '0xF4000': '타키',
        '0x107800': '이룡', '0x11A000': '볼도', '0x131000': '소피티아',
        '0x14A800': '지크프리트', '0x160000': '록', '0x177800': '황성경',
        '0x18B800': '세르반테스'}

if __name__ == '__main__':
    d = open(os.path.join(ISO, 'SOUL.BNS'), 'rb').read()
    starts = sorted(int(k, 16) for k in NAME)
    print('멤버        캐릭터     끝 오프셋   다음멤버   여유 B')
    for M in starts:
        n = struct.unpack_from('<I', d, M)[0]
        offs = [struct.unpack_from('<I', d, M + 4 + i * 4)[0] for i in range(n)]
        end = M + max(offs)
        # 마지막 항목의 끝 = 다음 «비어 있지 않은» 자리까지 훑는다
        nxt = M
        while nxt + 0x800 < len(d):
            nxt += 0x800
            if struct.unpack_from('<I', d, nxt)[0] in range(1, 513):
                # 다음 멤버 후보
                o = [struct.unpack_from('<I', d, nxt + 4 + i * 4)[0]
                     for i in range(struct.unpack_from('<I', d, nxt)[0])]
                if o == sorted(o) and o and o[0] >= 4:
                    break
        tail = d[end:nxt]
        z = len(tail) - len(tail.rstrip(b'\x00'))
        print('0x%-8X  %-9s 0x%-8X  0x%-8X %7d (마지막 항목 뒤 NUL %d)'
              % (M, NAME['0x%X' % M], end, nxt, nxt - end, z))
