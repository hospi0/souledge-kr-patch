# -*- coding: utf-8 -*-
"""«이미 아는 텍스트 구간»에 번역표가 안 덮은 일본어가 남았는지 훑는다.

  python tools/coverage.py

★잡음 필터가 진짜 데이터를 버린 적이 두 번 있다:
  ①「일본어 3자 이상」 → 2자짜리 무기명(是藤·鬼丸·村雨) 21개 탈락
  ②「일본어가 60% 이상」 → ASCII 제어(p1/p0)가 섞인 「（はじめから）」 탈락
  ⇒ 넓게 훑되 **구간을 아는 곳으로 한정**한다. 그래야 노이즈에 안 묻힌다.
"""
import io, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_se import rows_of, PLAIN, ISO

JP = re.compile(r'[ぁ-んァ-ヶ一-龠]')

# 텍스트가 있다고 «확인된» 구간만 본다
REGIONS = [
    ('SLPS_005.55', 0x1C800, 0x1CE00),      # 데이터 화면·메모리카드
    ('SLPS_005.55', 0x8F000, 0x92000),      # 무기 이름·설명 격자
    ('SOUL.BNS',    0x70000, 0x70C00),      # ＥＰＩＳＯＤＥ·메모리카드
    ('SOUL.BNS',    0x84800, 0x84A00),      # 무기 고르기 안내
    ('SOUL.BNS',    0x135D800, 0x135E000),  # 트레이닝 메뉴
    ('SOULSYS.BNS', 0x65000, 0x66600),      # 시스템 메시지
]


def runs(d, a, b):
    """SJIS/ASCII 가 이어지는 조각 (NUL·0x0A 로 끊는다)"""
    res, i = [], a
    while i < b:
        while i < b and d[i] in (0x00, 0x0A):
            i += 1
        s = i
        while i < b and d[i] not in (0x00, 0x0A):
            i += 1
        if i > s:
            res.append((s, d[s:i]))
    return res


if __name__ == '__main__':
    covered = set()
    for p in PLAIN:
        if os.path.exists(p):
            for r in rows_of(p):
                if r['번역'].strip():
                    off, n = int(r['오프셋'], 16), int(r['바이트'])
                    covered.update(range(off, off + n))

    out, n_hit = [], 0
    src = {}
    for name, a, b in REGIONS:
        p = os.path.join(ISO, name)
        if not os.path.exists(p):
            continue
        if name not in src:
            src[name] = open(p, 'rb').read()
        for s, raw in runs(src[name], a, b):
            t = raw.decode('cp932', 'replace')
            if not JP.search(t):
                continue
            if all((s + k) in covered for k in range(len(raw))):
                continue
            free = sum(1 for k in range(len(raw)) if (s + k) not in covered)
            n_hit += 1
            out.append('%s\t0x%X\t%d\t%d\t%s' % (name, s, len(raw), free, t))
    txt = '\n'.join(['파일\t오프셋\t바이트\t미덮음B\t원문'] + out)
    io.open(os.path.join(ROOT, 'work', 'coverage.txt'), 'w',
            encoding='utf-8').write(txt)
    print('번역표가 안 덮은 일본어 조각 %d개' % n_hit)
    print(txt[:3500])
