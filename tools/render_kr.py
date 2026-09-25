# -*- coding: utf-8 -*-
"""빌드 결과를 «한글 BIOS 가 실제로 그릴 글자»로 되읽어 확인한다.

★렌더러 허용 코드는 0x8141~0x9872 뿐(글리프 로더 0x80091738 실측).
  그 밖은 화면에서 «빈칸»이 된다.
"""
import io, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, r"C:\claude\project\tobal2-kr-patch\tools")
import build_bios_kr as K
from poc_inplace import trace, OFF, SIZE

LO, HI = 0x8141, 0x9872                     # 게임이 그리는 코드 범위
REV = {K.code_of(c): c for c in K.KS}


def as_screen(b):
    out, i = [], 0
    while i < len(b):
        c = b[i]
        if c == 0x0A:
            out.append('\n'); i += 1
        elif c < 0x80:
            out.append(chr(c)); i += 1
        else:
            code = (c << 8) | b[i + 1]
            if code in REV:
                out.append(REV[code])
            elif LO <= code <= HI:
                out.append(bytes(b[i:i + 2]).decode('cp932', 'replace'))
            else:
                out.append('▯')             # 범위 밖 = 화면에서 빈칸
            i += 2
    return ''.join(out)


if __name__ == '__main__':
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'work', 'SOUL_KR.BNS')
    d = open(path, 'rb').read()
    out, _ = trace(d[OFF:OFF + SIZE])
    txt = as_screen(out)
    org, _ = trace(open(os.path.join(ROOT, 'work', 'iso', 'SOUL.BNS'), 'rb').read()[OFF:OFF + SIZE])
    res = ['[한글 BIOS 로 실제 나올 화면]', txt, '',
           '[원본을 한글 BIOS 로 돌렸을 때]', as_screen(org)]
    t = '\n'.join(res)
    io.open(os.path.join(ROOT, 'work', 'screen.txt'), 'w', encoding='utf-8').write(t)
    print(t)
