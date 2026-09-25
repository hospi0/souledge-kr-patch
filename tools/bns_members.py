# -*- coding: utf-8 -*-
"""`.BNS` 멤버를 열거한다 — zenhax 5072 의 구조 규칙.

  · 멤버는 **0x800 정렬** 자리에서 시작
  · 그 앞에 **0x10 널바이트**가 있다 (구분 패딩)
  · 아카이브 안에는 목차가 없다 (이름·크기는 실행파일에)

디스크 오프셋 ↔ SOUL.BNS 파일 오프셋 변환도 같이 한다.
  SOUL.BNS LBA 195708, MODE2/2352, user 2048B @+24
"""
import io, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEC, USER, HDR = 2352, 2048, 24
LBA = {'SOUL.BNS': 195708, 'SOULOVL.BNS': 208313, 'SOULSYS.BNS': 527}


def disc_to_file(name, disc_off):
    """디스크 바이트 오프셋 -> 그 파일 안 오프셋."""
    sec = disc_off // SEC
    within = disc_off % SEC - HDR
    return (sec - LBA[name]) * USER + within


def members(d):
    out = []
    for a in range(0, len(d) - 0x800, 0x800):
        if a >= 0x10 and d[a - 0x10:a] == b'\x00' * 0x10 and d[a] != 0:
            out.append(a)
    return out


if __name__ == '__main__':
    name = sys.argv[1] if len(sys.argv) > 1 else 'SOUL.BNS'
    d = open(os.path.join(ROOT, 'work', 'iso', name), 'rb').read()
    ms = members(d)
    lines = ['%s %d B — 멤버 후보 %d개' % (name, len(d), len(ms))]
    tgt = disc_to_file('SOUL.BNS', 0x1B819010) if name == 'SOUL.BNS' else None
    if tgt is not None:
        lines.append('★텍스트 블록(디스크 0x1B819010) -> 파일 0x%X' % tgt)
        prev = [a for a in ms if a <= tgt]
        nxt = [a for a in ms if a > tgt]
        if prev:
            lines.append('   속한 멤버 시작 0x%X  (블록까지 +0x%X)' % (prev[-1], tgt - prev[-1]))
            a = prev[-1]
            b = nxt[0] if nxt else len(d)
            lines.append('   멤버 범위 0x%X~0x%X (%d B)' % (a, b, b - a))
            lines.append('   머리 32B: ' + d[a:a + 32].hex(' '))
    lines.append('앞 20개: %s' % [hex(x) for x in ms[:20]])
    io.open(os.path.join(ROOT, 'work', 'members.txt'), 'w', encoding='utf-8').write('\n'.join(lines))
    print('\n'.join(lines[:8]))
