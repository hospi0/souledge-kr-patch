# -*- coding: utf-8 -*-
"""번역한 평문 행마다 «원본에서 그 다음 바이트»를 본다.

0x00 이면 NUL 종단 문자열 → 남는 자리를 NUL 로 채워도 된다.
그 밖이면 «고정폭 칸» → NUL 을 넣으면 그 뒤가 안 그려져 VRAM 찌꺼기가 보인다.
그런 자리는 `＿`(0x8151, 글리프 로더가 «안 그리는» 코드)로 채워야 한다.
"""
import io, os, sys, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_se import rows_of, ISO, PLAIN

if __name__ == '__main__':
    src = {}
    agg = collections.Counter()
    rows = []
    for r in rows_of(PLAIN):
        if not r['번역'].strip():
            continue
        n = r['파일']
        if n not in src:
            src[n] = open(os.path.join(ISO, n), 'rb').read()
        off, bud = int(r['오프셋'], 16), int(r['바이트'])
        nxt = src[n][off + bud]
        agg[(n, nxt)] += 1
        rows.append((n, off, bud, nxt, r['원문'][:26]))
    print('파일·다음바이트별 개수:')
    for (n, b), c in sorted(agg.items()):
        print('   %-12s 0x%02X  %4d행' % (n, b, c))
    print()
    print('0x00 이 아닌 행 (고정폭 의심) 앞 20개:')
    k = 0
    for n, off, bud, nxt, jp in rows:
        if nxt != 0:
            print('   %-12s 0x%-8X %3dB  다음 0x%02X | %s' % (n, off, bud, nxt, jp))
            k += 1
            if k >= 20:
                break
