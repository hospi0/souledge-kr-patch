# -*- coding: utf-8 -*-
"""굽는 목록을 «정확한 배열»로 찾는다.

증거(실기 2026-08-29): 데이터선택 화면은 원문 「入手武器数」가 한글 BIOS 에서
「풍쇠武댐웃」로 나온다 ⇒ 한자 블록 글리프는 정상 출력된다.
프로필 페이지만 빈 칸 ⇒ 그 화면의 «굽는 목록»에 원문 코드만 있다.

찾는 법: 본문의 고유 코드를 «첫 등장 순서»·«정렬 순서» 두 가지로 만들어,
        그 앞부분이 u16 배열로 통째로 들어 있는 자리를 RAM 에서 찾는다.
"""
import io, os, sys, struct

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def codes(b):
    out, i = [], 0
    while i < len(b) - 1:
        h = b[i]
        if (0x81 <= h <= 0x9f or 0xe0 <= h <= 0xef) and 0x40 <= b[i + 1] <= 0xfc:
            out.append((h << 8) | b[i + 1]); i += 2
        else:
            i += 1
    return out


if __name__ == '__main__':
    ram = open(os.path.join(ROOT, 'work', 'ram_3.bin'), 'rb').read()
    text = ram[0x130576:0x130576 + 293]
    cs = codes(text)
    seen, first = set(), []
    for c in cs:
        if c not in seen:
            seen.add(c); first.append(c)
    srt = sorted(seen)
    out = ['프로필 고유 코드 %d개' % len(first)]
    out.append('첫등장 앞 8: %s' % [hex(x) for x in first[:8]])
    out.append('정렬   앞 8: %s' % [hex(x) for x in srt[:8]])
    found = False
    for name, seq in (('첫등장', first), ('정렬', srt)):
        for endian in ('>H', '<H'):
            for ln in (8, 6, 4, 3):
                pat = b''.join(struct.pack(endian, c) for c in seq[:ln])
                i, hits = 0, []
                while True:
                    i = ram.find(pat, i)
                    if i < 0:
                        break
                    hits.append(i); i += 1
                    if len(hits) > 6:
                        break
                if hits:
                    out.append('★ %s %s %d개 연속 -> %s'
                               % (name, endian, ln, [hex(x) for x in hits[:6]]))
                    found = True
                    break
            if found:
                break
        if found:
            break
    if not found:
        out.append('배열로는 못 찾음 — 목록이 코드가 아니라 «다른 형태»일 수 있다')
    io.open(os.path.join(ROOT, 'work', 'baketab.txt'), 'w', encoding='utf-8').write('\n'.join(out))
    print('\n'.join(out))
