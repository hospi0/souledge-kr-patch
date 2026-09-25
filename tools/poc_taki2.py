# -*- coding: utf-8 -*-
"""PoC 2 — 타키 프로필 «오른쪽 페이지»(줄거리).

원문은 RAM 정답지(0x1307D8, 438 B)에서 가져온다.
디스크 블록은 SOUL.BNS 0xF8E95, 압축 382 B — 여기에 되쓴다.

⚠이 블록의 매치는 «앞 블록 출력»까지 거슬러 참조한다. 내가 다시 압축할 때는
  자기 출력 안에서만 참조하므로 안전하다(부분집합).
제어코드 `BW1…EW0`(파란 글자)·`W<n>`·`+y4`·개행 배치는 원본 그대로 둔다.
"""
import io, os, struct, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, r"C:\claude\project\tobal2-kr-patch\tools")
from selz import decompress
from selz_enc import compress
from poc_taki import enc_kr

DST, SIZE = 0xF8E95, 382

KR = (
    "\n"
    "▼ 요즘 말로BW1“요괴 헌터”EW0를\n"
    " 겸하는 BW1「 닌자 」EW0 。W10W0   부모는 없고 、\n"
    " W4W0철이 들 때까지  W4W0 같은 닌자인\n"
    " 토키 손에 자랐다 。W10W0+y4\n"
    " ‥전국시대에는 W4W0 밀정 이나 모략\n"
    " 등 특수 작전의 달인 、\n"
    "  W4W0「 닌자 」 를 거느린 무장이 많았\n"
    " 으나 、W8W0 그녀는 그런 의미의 닌자는\n"
    " 아니다 。W10W0+y4\n"
    "▼ 예로부터 특정한 영지나 본거지를\n"
    " 갖지 않는BW1『 세상을 피한 일족 』로\n"
    " 서의W1 「 닌자 」EW0 인 것이다 。\n"
)

if __name__ == '__main__':
    src = os.path.join(ROOT, 'work', 'SOUL_KR.BNS')
    if not os.path.exists(src):
        src = os.path.join(ROOT, 'work', 'iso', 'SOUL.BNS')
    d = bytearray(open(src, 'rb').read())
    jp = open(os.path.join(ROOT, 'work', 'page2.txt'), encoding='utf-8').read()
    raw = enc_kr(KR)
    packed = compress(raw)
    print('원문 438 B -> 한글 %d B -> 압축 %d B (자리 %d B) %s'
          % (len(raw), len(packed), SIZE, 'OK' if len(packed) <= SIZE else '★넘침'))
    if len(packed) <= SIZE:
        d[DST:DST + len(packed)] = packed
        open(os.path.join(ROOT, 'work', 'SOUL_KR.BNS'), 'wb').write(bytes(d))
        print('-> work/SOUL_KR.BNS (좌·우 페이지 모두)')
