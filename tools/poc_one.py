# -*- coding: utf-8 -*-
"""변수 하나만 바꾸는 실험 — page1 블록 «하나만», 내용 그대로, 크기 정확히.

지금까지 두 블록을 동시에 손댔고 page2 는 1바이트 모자랐다(381/382).
그 한 바이트가 뒤를 다 밀었을 수 있다. page1 만 «완전히 동일하게» 되쓰고
page2 는 손대지 않는다.
  · 결과가 멀쩡하면 -> 범인은 page2 (또는 두 블록 동시 수정)
  · 여전히 1페이지가 빈칸이면 -> 0xF8D80 이 그 화면이 쓰는 자리가 아니다
"""
import io, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from selz import decompress
from poc_fit2 import fit

OFF, SIZE = 0xF8D80, 251

if __name__ == '__main__':
    d = bytearray(open(os.path.join(ROOT, 'work', 'iso', 'SOUL.BNS'), 'rb').read())
    raw = decompress(bytes(d[OFF:OFF + SIZE]))
    p = fit(raw, SIZE)
    assert decompress(p) == raw, '내용이 달라졌다'
    assert len(p) == SIZE, '크기가 다르다 %d != %d' % (len(p), SIZE)
    d[OFF:OFF + SIZE] = p
    open(os.path.join(ROOT, 'work', 'SOUL_KR.BNS'), 'wb').write(bytes(d))
    print('page1 만 되씀 — 해제 %d B / 압축 %d B, 내용·크기 모두 원본과 동일' % (len(raw), len(p)))
