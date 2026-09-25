# -*- coding: utf-8 -*-
"""블록 하나만 — 단, «제어 토큰을 보존»하며 재압축한다.

★예전 실패 원인: 블록 끝에 제어 토큰이 9개(0x01·0x21·…·0x101) 있는데
  옛 압축기가 종단 하나만 박아 8개를 지웠다.
새 인코더(`selz_entry.encode`)는 제어 토큰을 그 자리에 그대로 넣는다.
"""
import io, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, r"C:\claude\project\tobal2-kr-patch\tools")
from selz_entry import decode, encode, encode_exact
from poc_taki import enc_kr, to_kr

OFF, SIZE = 0xF8D80, 251

if __name__ == '__main__':
    translate = '--kr' in sys.argv
    d = bytearray(open(os.path.join(ROOT, 'work', 'iso', 'SOUL.BNS'), 'rb').read())
    out, ctrl = decode(bytes(d[OFF:OFF + SIZE]))
    print('블록 %d B -> 해제 %d B (제어 %d개: %s)'
          % (SIZE, len(out), len(ctrl), [hex(v) for _, v in ctrl[:10]]))

    new = bytearray(out)
    if translate:
        kr = enc_kr(to_kr(bytes(out).decode('cp932')))
        tail = 6
        if len(kr) < len(out):
            kr = kr[:-tail] + b'\x20' * (len(out) - len(kr)) + kr[-tail:]
        assert len(kr) == len(out), (len(kr), len(out))
        new = bytearray(kr)

    p = encode_exact(bytes(new), ctrl, SIZE)
    chk, ctrl2 = decode(p)
    print('재압축 %d B (자리 %d)  내용 %s  제어 %s'
          % (len(p), SIZE, '일치' if chk == bytes(new) else '★불일치',
             '일치' if ctrl2 == ctrl else '★불일치'))
    if len(p) <= SIZE:
        d[OFF:OFF + len(p)] = p
        d[OFF + len(p):OFF + SIZE] = bytes(SIZE - len(p))
        open(os.path.join(ROOT, 'work', 'SOUL_KR.BNS'), 'wb').write(bytes(d))
        print('-> work/SOUL_KR.BNS %s' % ('(한글)' if translate else '(원문 그대로)'))
    else:
        print('★자리 초과')
