# -*- coding: utf-8 -*-
"""항목을 제대로 풀어 «어디에 무슨 글이 있는지» 본다."""
import io, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from selz_entry import decode

if __name__ == '__main__':
    d = open(os.path.join(ROOT, 'work', 'iso', 'SOUL.BNS'), 'rb').read()
    out, ctrl = decode(d[0xF8D80:0xFBF34])
    open(os.path.join(ROOT, 'work', 'entry2_out.bin'), 'wb').write(out)
    t = out.decode('cp932', 'replace')
    io.open(os.path.join(ROOT, 'work', 'entry2_text.txt'), 'w',
            encoding='utf-8').write(t)
    # 제어 토큰 위치로 구간 나누기
    pos = sorted({p for p, v in ctrl})
    lines = ['해제 %d B / 제어 %d개 / 구간 %d개' % (len(out), len(ctrl), len(pos))]
    prev = 0
    for p in pos[:40]:
        seg = t[prev:p] if p > prev else ''
        s = seg.replace('\n', ' | ').strip()
        if s:
            lines.append('  [%5d~%5d] %s' % (prev, p, s[:110]))
        prev = p
    io.open(os.path.join(ROOT, 'work', 'entry2_map.txt'), 'w',
            encoding='utf-8').write('\n'.join(lines))
    print('\n'.join(lines[:12]))
