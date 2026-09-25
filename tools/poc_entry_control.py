# -*- coding: utf-8 -*-
"""대조 — 항목 전체를 «원문 그대로» 재압축해 넣는다.

번역을 뺀다. 이래도 깨지면 «내 압축기가 게임이 못 읽는 스트림을 만든다»는 뜻이고,
멀쩡하면 번역(내용 변경) 쪽이 문제다.
"""
import io, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from selz_entry import decode, encode

A, B = 0xF8D80, 0xFBF34

if __name__ == '__main__':
    d = bytearray(open(os.path.join(ROOT, 'work', 'iso', 'SOUL.BNS'), 'rb').read())
    out, ctrl = decode(bytes(d[A:B]))
    packed = encode(out, ctrl)
    chk, ctrl2 = decode(packed)
    print('항목 %d B -> 재압축 %d B  내용 %s 제어 %s'
          % (B - A, len(packed), '일치' if chk == out else '★불일치',
             '일치' if ctrl2 == ctrl else '★불일치'))
    d[A:A + len(packed)] = packed
    d[A + len(packed):B] = bytes(B - A - len(packed))
    open(os.path.join(ROOT, 'work', 'SOUL_KR.BNS'), 'wb').write(bytes(d))
    print('-> work/SOUL_KR.BNS (원문 그대로)')
