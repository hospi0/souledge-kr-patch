# -*- coding: utf-8 -*-
"""항목 #2(타키 책) 전체를 «원본과 정확히 같은 크기»로 다시 압축한다.

★재압축이 깨졌던 진짜 이유: 멤버 0xF4000 머리에 **오프셋 표**가 있는데
  (0x14개 항목, u32 오프셋) 항목 크기가 바뀌면 뒤 항목이 전부 밀린다.
  ⇒ 크기를 «정확히» 맞추면 표를 안 건드려도 된다.
    매치를 리터럴로 되돌리면 커지므로, 부족한 만큼 되돌려 정확히 맞춘다.

내용은 in-place 로 이미 실기 검증된 1페이지 한글을 그대로 쓴다.
"""
import io, os, sys, struct

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from selz_entry import decode, fit_exact

MEMBER = 0xF4000
A, B = 0xF8D80, 0xFBF34          # 항목 #2 (표의 0x4D80 ~ 0x7F34)


if __name__ == '__main__':
    d = bytearray(open(os.path.join(ROOT, 'work', 'iso', 'SOUL.BNS'), 'rb').read())
    size = B - A
    out, ctrl = decode(bytes(d[A:B]))
    print('항목 #2  압축 %d B -> 해제 %d B, 제어 %d개' % (size, len(out), len(ctrl)))

    # 1페이지(0~293)를 실기 검증된 한글로 교체
    kr = open(os.path.join(ROOT, 'work', 'SOUL_KR.BNS'), 'rb').read()
    p1, _ = decode(kr[A:A + 251])
    assert len(p1) == 293, len(p1)
    new = bytearray(out)
    new[:293] = p1
    print('1페이지 교체 — 해제 길이 %d B (원본 %d B)' % (len(new), len(out)))

    p, err = fit_exact(bytes(new), ctrl, size)
    if p is None:
        raise SystemExit('★크기를 맞출 수 없다 — %s' % err)
    print('재압축 %d B / 목표 %d B  %s'
          % (len(p), size, '정확히 일치 ✓' if len(p) == size else '★모자람'))
    chk, ctrl2 = decode(p)
    print('내용 %s   제어 %s'
          % ('일치 ✓' if chk == bytes(new) else '★불일치',
             '일치 ✓' if ctrl2 == ctrl else '★불일치'))
    if len(p) != size or chk != bytes(new) or ctrl2 != ctrl:
        raise SystemExit('검증 실패 — 기록하지 않는다')
    d[A:B] = p
    open(os.path.join(ROOT, 'work', 'SOUL_KR.BNS'), 'wb').write(bytes(d))
    print('-> work/SOUL_KR.BNS (항목 전체 재압축, 크기 불변)')
