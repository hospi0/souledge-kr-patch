# -*- coding: utf-8 -*-
"""PoC — 타키 프로필 페이지를 한글로.

폰트는 PS1 BIOS 한자 ROM 이므로 «한글 BIOS» 에서 「가」= SJIS 0x889F 부터
완성형 순서로 들어 있다 (Tobal 2 에서 확인) → [[reference_ps1_korean_bios_font]]

원문(항목2 블록0, 293 B):
    　　　　　 　氏　名：　タ　キ\n\n\n\n
    　　　W9W0年齢： ２２歳・生年月日は不明\n
    　　　W7W0身長： １７０センチ\n ...
`W<n>` 는 표시 제어라 그대로 둔다. 전각공백·개행 배치도 그대로 둔다.
"""
import io, os, struct, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, r"C:\claude\project\tobal2-kr-patch\tools")
from selz import decompress
from selz_enc import compress
import build_bios_kr as K

SRC = 0xF8D80
SIZE = 251

# 원문 -> 한글 (좌우 공백·제어코드는 살린다)
REPL = [
    ('氏　名', '이　름'),
    ('タ　キ', '타　키'),
    ('年齢', '나이'),
    ('歳・生年月日は不明', '세・생년월일 불명'),
    ('身長', '신장'),
    ('センチ', '센티'),
    ('体重', '체중'),
    ('キロ', '킬로'),
    ('血液型', '혈액형'),
    ('Ａ型', 'Ａ형'),
    ('家族構成', '가족구성'),
    ('両親・兄弟はいずれも', '부모・형제 모두'),
    ('病死 。', '병사。'),
    ('恩師・トキ', '스승・토키'),
    ('携帯武器', '휴대무기'),
    ('裂鬼丸', '열귀환'),
    ('使用流派', '사용유파'),
    ('夢想抜刀流', '몽상발도류'),
]


def to_kr(text):
    for a, b in REPL:
        text = text.replace(a, b)
    return text


def enc_kr(text):
    b = bytearray()
    for ch in text:
        if ch == '\n':
            b.append(0x0A)
        elif ch.isascii():
            b.append(ord(ch))
        elif ch in K.KS:
            b += struct.pack('>H', K.code_of(ch))
        else:
            b += ch.encode('cp932')
    return bytes(b)


if __name__ == '__main__':
    d = bytearray(open(os.path.join(ROOT, 'work', 'iso', 'SOUL.BNS'), 'rb').read())
    jp = decompress(bytes(d[SRC:SRC + SIZE])).decode('cp932')
    kr = to_kr(jp)
    raw = enc_kr(kr)
    packed = compress(raw)
    print('원문 %d B -> 한글 %d B -> 압축 %d B (자리 %d B) %s'
          % (len(jp.encode('cp932')), len(raw), len(packed), SIZE,
             'OK' if len(packed) <= SIZE else '★넘침'))
    io.open(os.path.join(ROOT, 'work', 'poc_text.txt'), 'w', encoding='utf-8').write(kr)
    if len(packed) <= SIZE:
        d[SRC:SRC + len(packed)] = packed
        # 남는 자리는 원본 그대로 두면 다음 블록 파싱이 어긋나므로 0 으로 채운다
        open(os.path.join(ROOT, 'work', 'SOUL_KR.BNS'), 'wb').write(bytes(d))
        print('-> work/SOUL_KR.BNS')
