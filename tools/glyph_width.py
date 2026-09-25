# -*- coding: utf-8 -*-
"""BIOS 글리프의 «실제 잉크 폭»을 재서 줄 길이를 픽셀로 계산한다.

★이 게임의 폰트는 비례 배치다 — 「전각 1칸」으로 세면 안 된다.
  한글은 16px 를 거의 다 쓰고, 일본어 가나·기호는 좁다.
  그래서 «칸 수»로 맞추면 한글 줄이 원본보다 훨씬 길어진다(2026-08-30 실기).
"""
import os, struct, sys, functools

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, r"C:\claude\project\tobal2-kr-patch\tools")
import build_bios_kr as K

BIOS = os.path.join(ROOT, 'dist', 'SCPH1001K_SE.BIN')
FONT_AT, STRIDE, HAN_AT = 0x066000, 30, 524
_d = None


def index(code):
    lead, tr = code >> 8, code & 0xFF
    n = (lead - 0x88) * 188 + (tr - 0x40) - (1 if tr > 0x7F else 0)
    return HAN_AT + n - 94


HAN_LO, HAN_HI = 0x889F, 0x94FC       # 한글이 들어 있는 코드 구간


@functools.lru_cache(maxsize=None)
def ink_width(code):
    """글리프의 «화면 폭»(px).

    ★★한글 구간(0x889F~0x94FC) 밖은 «전각 한 칸(16px)»으로 센다.
      ⛔예전엔 색인이 음수가 되어 기본 8px 로 셌다 — 「‥」「。」「▼」「「」」 같은
        부호가 절반 폭으로 계산돼 줄이 실제보다 좁게 나왔고,
        그래서 「248px 이하」인 줄이 실기에서 잘렸다(2026-08-30).
      BIOS 기호·가나 구간은 색인 규칙이 달라 잉크로 못 잰다
      [[reference_ps1_korean_bios_font]] — 그 구간은 그냥 전각으로 본다.
    """
    if not (HAN_LO <= code <= HAN_HI):
        return 16
    global _d
    if _d is None:
        _d = open(BIOS, 'rb').read()
    i = index(code)
    if i < 0 or FONT_AT + (i + 1) * STRIDE > len(_d):
        return 16
    off = FONT_AT + i * STRIDE
    m = 0
    for r in range(15):
        v = (_d[off + r * 2] << 8) | _d[off + r * 2 + 1]
        if v:
            m = max(m, 16 - (v & -v).bit_length() + 1)
    return m + 1 if m else 16


def code_of_char(ch):
    if ch in K.KS:
        return K.code_of(ch)
    b = ch.encode('cp932', 'replace')
    return (b[0] << 8) | b[1] if len(b) == 2 else None


# ★★★스샷 실측(2026-08-30, `Soul Edge 2026-08-30-07-00-04.png`) —
#   차분법으로 «전진 폭»을 뽑았다. 잉크 폭이 아니라 이게 조판을 정한다.
#     행2 전각14+공백4 = 588px / 행7 전각15+공백4 = 629px / 행9 전각10+공백3 = 420px
#     -> 전각 1자 = 41스샷px, 반각 공백 = 3.5스샷px (세 줄 모두 오차 4px 이내)
#   ⇒ 전각을 16 으로 정규화하면 «반각 공백은 1.4» 다.
#   ⛔예전엔 공백을 6 으로 셌다. 원본에 공백이 59,733개라 원본이 폭을 넘치는 것처럼
#     보였고, 그 탓에 상한을 248·259·285·370 으로 몇 번이나 헛짚었다.
SPACE = 1.4
LINE_LIMIT = 240        # 글자상자 x 853~1480 = 627스샷px ≒ 전각 15칸


def px(text):
    """제어코드를 뺀 줄의 화면 폭 — 전각 16 기준"""
    import re
    t = re.sub(r'\{\d+\}', '', text)
    w = 0.0
    for ch in t:
        if ch == '\n':
            continue
        if ch.isascii():
            w += SPACE          # 반각은 공백이든 글자든 거의 안 먹는다
            continue
        c = code_of_char(ch)
        w += 16 if c else 16    # 전각은 «전진 폭 고정» — 잉크 폭이 아니다
    return w


if __name__ == '__main__':
    for s in ('가정의 장남으로 태어난 황 성경은',
              '연령：２５세・１２월１４일생',
              '▼ 現在でいう“妖怪ハンター”を',
              '  ‥戦国時代において  密偵 や 謀略'):
        print('%4d px  %s' % (px(s), s))
