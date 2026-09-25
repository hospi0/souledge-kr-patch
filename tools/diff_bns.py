# -*- coding: utf-8 -*-
"""원본 SOUL.BNS 와 work/SOUL_KR.BNS 의 «다른 바이트»를 전부 나열한다."""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
a = open(os.path.join(ROOT, 'work', 'iso', 'SOUL.BNS'), 'rb').read()
b = open(os.path.join(ROOT, 'work', 'SOUL_KR.BNS'), 'rb').read()
print('크기 %d / %d %s' % (len(a), len(b), '동일' if len(a) == len(b) else '★다름'))
d = [i for i in range(min(len(a), len(b))) if a[i] != b[i]]
print('다른 바이트 %d개' % len(d))
for i in d:
    print('  0x%X: %02X -> %02X (섹터 %d)' % (i, a[i], b[i], i // 2048))
