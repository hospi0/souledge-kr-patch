# -*- coding: utf-8 -*-
"""평문 ASCII 문자열 모집단 — SOUL.BNS 0x800 부터 UI 텍스트가 이어진다."""
import io, os, re, sys, glob

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAT = re.compile(rb'[ -~]{3,}')

if __name__ == '__main__':
    lines = []
    for p in sorted(glob.glob(os.path.join(ROOT, 'work', 'iso', '*.BNS'))):
        d = open(p, 'rb').read()
        hits = [(m.start(), m.group()) for m in PAT.finditer(d)]
        # 머리말(452B 배너) 제외
        hits = [h for h in hits if h[0] > 0x200]
        tot = sum(len(s) for _, s in hits)
        lines.append('=== %-14s 문자열 %d개 / %d B' % (os.path.basename(p), len(hits), tot))
        for off, s in hits[:200]:
            lines.append('   0x%08X  %s' % (off, s.decode('ascii')))
    io.open(os.path.join(ROOT, 'work', 'ascii.txt'), 'w', encoding='utf-8').write('\n'.join(lines))
    print('ok -> work/ascii.txt')
