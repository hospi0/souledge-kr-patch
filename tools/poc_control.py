# -*- coding: utf-8 -*-
"""대조 실험 — «원문 그대로» 내 압축기로 다시 넣는다.

내용은 한 바이트도 안 바뀐다. 그런데도 화면이 깨지면 압축기·크기 맞추기가 문제고,
멀쩡하면 «내용을 바꾼 것»이 뒤 블록의 되참조를 깨뜨린 것이다.
"""
import io, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from selz import decompress
from poc_fit2 import fit

if __name__ == '__main__':
    d = bytearray(open(os.path.join(ROOT, 'work', 'iso', 'SOUL.BNS'), 'rb').read())
    for off, size, tag in ((0xF8D80, 251, 'page1'), (0xF8E95, 382, 'page2')):
        raw = decompress(bytes(d[off:off + size]))
        p = fit(raw, size)
        ok = decompress(p) == raw
        print('%s  해제 %d B / 압축 %d B (자리 %d) 내용동일 %s %s'
              % (tag, len(raw), len(p), size, ok, '★정확' if len(p) == size else '⚠'))
        d[off:off + size] = p + bytes(size - len(p))
    open(os.path.join(ROOT, 'work', 'SOUL_KR.BNS'), 'wb').write(bytes(d))
    print('-> work/SOUL_KR.BNS (원문 그대로 재압축)')
