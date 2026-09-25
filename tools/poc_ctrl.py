# -*- coding: utf-8 -*-
"""대조 실험 — «원문 그대로» 두고 토큰 배치만 새로 만든다.

바뀌는 것: 압축 스트림의 바이트 배열뿐.
같은 것: 해제 결과 29,312 B 전부, 항목 크기 12,724 B.

  화면이 «원본과 똑같이» 나온다 → 재압축 가능. 범인은 내 번역 내용.
  빈칸·크래시                  → 재압축 자체가 불가. in-place 로만 가야 한다.
"""
import os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from selz_entry import decode, fit_exact

A, B = 0xF8D80, 0xFBF34

if __name__ == '__main__':
    d = bytearray(open(os.path.join(ROOT, 'work', 'iso', 'SOUL.BNS'), 'rb').read())
    org = bytes(d[A:B])
    out = decode(org)
    p, err = fit_exact(out, B - A)
    if p is None:
        raise SystemExit('★크기 못 맞춤 — %s' % err)
    assert decode(p) == out, '해제 결과가 다르다'
    same = sum(1 for i in range(len(p)) if p[i] == org[i])
    print('항목 %d B / 해제 %d B' % (len(p), len(out)))
    print('해제 결과 원본과 일치 ✓   압축 바이트는 %d/%d 만 같음 (배치가 완전히 다름)'
          % (same, len(org)))
    d[A:B] = p
    open(os.path.join(ROOT, 'work', 'SOUL_KR.BNS'), 'wb').write(bytes(d))
    print('-> work/SOUL_KR.BNS (원문 그대로, 재압축만)')
