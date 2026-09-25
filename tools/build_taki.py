# -*- coding: utf-8 -*-
"""타키 책(항목 #2) 빌더.

  ①항목 해제 → ②페이지 슬롯으로 자르기 → ③번역문으로 교체(뒤는 NUL 패딩)
  → ④«해제 길이 불변» 확인 → ⑤항목을 «원본과 정확히 같은 크기»로 재압축

★슬롯 크기를 지켜야 뒤 페이지의 출력 오프셋이 안 밀린다.
★항목 크기를 지켜야 멤버 오프셋 표(0xF4000)를 안 건드려도 된다.
"""
import io, os, struct, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, r"C:\claude\project\tobal2-kr-patch\tools")
import build_bios_kr as K
from selz_entry import decode, fit_exact
from retarget import retarget, verify
from pages import split
import tr_taki

A, B = 0xF8D80, 0xFBF34
# 글리프 로더(0x80091738)가 받는 범위는 0x8141~0x9872.
# 0x8140(전각 공백)은 글리프가 없어 «안 그리고 커서만 민다» — 원문도 그렇게 쓴다.
LO, HI = 0x8140, 0x9872


def enc(s):
    """번역문 -> 바이트. 한글은 BIOS 폰트 자리의 SJIS 코드로."""
    out = bytearray()
    for ch in s:
        if ch == '\n':
            out.append(0x0A)
        elif ch.isascii():
            out.append(ord(ch))
        elif ch in K.KS:
            out += struct.pack('>H', K.code_of(ch))
        else:
            b = ch.encode('cp932')
            code = (b[0] << 8) | b[1] if len(b) == 2 else 0
            if not (LO <= code <= HI):
                raise SystemExit('★게임이 못 그리는 글자: %r (0x%04X)' % (ch, code))
            out += b
    return bytes(out)


if __name__ == '__main__':
    d = bytearray(open(os.path.join(ROOT, 'work', 'iso', 'SOUL.BNS'), 'rb').read())
    out = decode(bytes(d[A:B]))
    pg = split(out)
    new = bytearray(out)

    for i, kr in sorted(tr_taki.TR.items()):
        s, body, pad = pg[i]
        slot = body + pad
        # ★줄마다 «원문과 같은 바이트 길이»로 맞춘다.
        #   그래야 토큰 자리가 원문과 같은 내용을 덮어 매치를 다시 조준할 수 있다.
        #   (안 맞추면 105곳이 «앞에 그 바이트열이 없어서» 실패한다)
        ol = out[s:s + body].split(b'\n')
        kl = kr.split('\n')
        if len(ol) != len(kl):
            raise SystemExit('★%d페이지 줄 수가 다르다: 원문 %d, 번역 %d'
                             % (i, len(ol), len(kl)))
        b = bytearray()
        over = []
        for k, (o, t) in enumerate(zip(ol, kl)):
            e = enc(t)
            if len(e) > len(o):
                over.append('%d번째 줄 %d>%d B: %r' % (k, len(e), len(o), t))
            b += e + b'\x20' * max(0, len(o) - len(e))
            if k < len(ol) - 1:
                b.append(0x0A)
        if over:
            raise SystemExit('★%d페이지 줄이 넘친다:\n   %s' % (i, '\n   '.join(over)))
        assert len(b) == body, (len(b), body)
        new[s:s + slot] = bytes(b) + bytes(slot - body)
        print('%d페이지  %d줄, 본문 %d B (줄별 길이 원문과 동일)' % (i, len(ol), body))

    assert len(new) == len(out), (len(new), len(out))

    p, err = fit_exact(bytes(new), B - A)
    if p is None:
        raise SystemExit('★크기 못 맞춤 — %s' % err)
    if not verify(p, bytes(new)):
        raise SystemExit('★되읽기 검증 실패')
    print('재압축 %d B / 목표 %d B  되읽기 검증 ✓' % (len(p), B - A))
    d[A:B] = p
    open(os.path.join(ROOT, 'work', 'SOUL_KR.BNS'), 'wb').write(bytes(d))
    print('-> work/SOUL_KR.BNS')
