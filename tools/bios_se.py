# -*- coding: utf-8 -*-
"""Soul Edge 전용 한글 BIOS — 글리프를 «12줄» 로 재배치한다.

## 왜
글리프 로더(0x80091738)는 15줄을 13줄로 눌러 그린다. 합치기는 세 군데:
    d1 = row1|row2   d5 = row6|row7   d10 = row12|row13
「부」는 row1 이 ㅂ의 삐침, row2 가 윗변이라 합쳐지면 ㅁ이 된다.

## 어떻게
글리프를 «12줄» 로 줄여 아래 자리에 놓으면 OR 가 무해해진다.
    row : 0  1  2  3  4  5  6  7  8  9 10 11 12 13 14
    내용: d0 d1 --  d2 d3 d4 d5 --  d6 d7 d8 d9 d10 -- d11
    (2·7·13 번 줄은 비운다)

## 어느 줄을 버리나
원래 15줄에서 «빈 줄» 3개를 뺀다. 빈 줄이 모자라면 그 글자는 손대지 않는다(보고만).
⚠️Soul Edge 전용 파일로 만든다 — 토발2는 원래 BIOS 를 그대로 쓴다.
"""
import io, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, r"C:\claude\project\tobal2-kr-patch\tools")
import build_bios_kr as K
from bios_glyph import index, FONT_AT, STRIDE, BIOS_KR

# 12줄이 들어갈 자리. 남는 2·7·13 은 «바로 윗줄을 복사»한다.
#  ★비워 두면 15줄 그대로 그리는 화면(메뉴 등)에서 «글자 중간에 구멍»이 뚫린다.
#    복사해 두면  눌러 그리는 화면: row1|row2 = row1  → 의도한 12줄 그대로
#                 15줄 화면        : 세 줄만 두 겹   → 살짝 늘어날 뿐 구멍 없음
SLOTS = [0, 1, 3, 4, 5, 6, 8, 9, 10, 11, 12, 14]
DUP = {2: 1, 7: 6, 13: 12}


def rows_of(d, code):
    off = FONT_AT + index(code) * STRIDE
    return [(d[off + r * 2] << 8) | d[off + r * 2 + 1] for r in range(15)]


def put(d, code, rows15):
    off = FONT_AT + index(code) * STRIDE
    for r, v in enumerate(rows15):
        d[off + r * 2] = (v >> 8) & 0xFF
        d[off + r * 2 + 1] = v & 0xFF


def to12(rows):
    """15줄 -> 12줄.

    ①끝의 빈 줄  ②안쪽 빈 줄  ③«바로 위와 똑같은 줄»(세로획 반복 구간)
    순으로 버린다. 셋 다 모자라면 None (그 글자는 손대지 않는다).
    """
    r = list(rows)
    while len(r) > 12:
        # ①끝의 빈 줄
        if r[0] == 0:
            r.pop(0); continue
        if r[-1] == 0:
            r.pop(); continue
        # ②안쪽 빈 줄 — 가장 긴 빈 줄 뭉치에서 하나
        blanks = [i for i, v in enumerate(r) if v == 0]
        if blanks:
            r.pop(blanks[len(blanks) // 2]); continue
        # ③위와 같은 줄 — 뭉치가 가장 긴 데서 하나 (획이 사라지지 않는다)
        dup = [i for i in range(1, len(r)) if r[i] == r[i - 1]]
        if dup:
            best, run = dup[0], 0
            for i in dup:
                n = 1
                while i + n < len(r) and r[i + n] == r[i]:
                    n += 1
                if n > run:
                    run, best = n, i
            r.pop(best); continue
        # ④마지막 수단 — «겹쳐도 가장 덜 뭉개지는» 이웃 두 줄을 합친다
        best, cost = 1, None
        for i in range(1, len(r)):
            m = r[i - 1] | r[i]
            c = bin(m ^ r[i - 1]).count('1') + bin(m ^ r[i]).count('1')
            if cost is None or c < cost:
                cost, best = c, i
        r[best - 1] |= r[best]
        r.pop(best)
    return r


def squash(rows15):
    """게임이 실제로 그리는 13줄 (검산용)"""
    r = rows15
    return [r[0], r[1] | r[2], r[3], r[4], r[5], r[6] | r[7],
            r[8], r[9], r[10], r[11], r[12] | r[13], r[14], 0]


def show(rows, n=None):
    return [''.join('#' if v & (0x8000 >> c) else '.' for c in range(16))
            for v in rows[:n]]


if __name__ == '__main__':
    d = bytearray(open(BIOS_KR, 'rb').read())
    syl = sorted(K.KS, key=lambda c: K.KS[c])
    bad = []
    for ch in syl:
        code = K.code_of(ch)
        r = rows_of(d, code)
        d12 = to12(r)
        if d12 is None:
            bad.append(ch); continue
        out = [0] * 15
        for k, slot in enumerate(SLOTS):
            out[slot] = d12[k]
        for dst, srcrow in DUP.items():
            out[dst] = out[srcrow]
        put(d, code, out)
    print('한글 %d자 중 재배치 %d자, 손 못 댄 글자 %d자'
          % (len(syl), len(syl) - len(bad), len(bad)))
    if bad:
        print('   빈 줄이 3개 미만: %s%s'
              % (''.join(bad[:40]), ' …' if len(bad) > 40 else ''))
    out = os.path.join(ROOT, 'dist', 'SCPH1001K_SE.BIN')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, 'wb').write(bytes(d))
    print('-> %s' % out)

    # 검산: 「부」와 「무」가 눌린 뒤에도 다른가
    for ch in ('부', '무'):
        print('\n== %s (게임이 실제로 그리는 13줄)' % ch)
        for ln in show(squash(rows_of(d, K.code_of(ch))), 13):
            print('   ' + ln)
