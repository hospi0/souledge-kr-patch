# -*- coding: utf-8 -*-
"""재압축 없이 «리터럴 바이트만» 제자리에서 바꾼다.

★재압축은 내용·크기가 같아도 화면이 안 바뀌었다(원인 미확정).
  ⇒ 토큰 구조를 한 비트도 안 건드리고, 리터럴이 실어 나르는 «값»만 갈아끼운다.
    압축 크기·토큰 배열·제어 토큰이 원본과 «완전히» 동일하다 — 구조 위험 0.

한자·가나는 대부분 1:1 로 한글 2바이트에 대응되므로 글자 수·바이트 수가 그대로다.
매치로 만들어지는 글자는 못 바꾼다 — 그 자리는 원문으로 남는다(원문대로 나오면 정상).
"""
import io, os, sys, struct

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, r"C:\claude\project\tobal2-kr-patch\tools")
import build_bios_kr as K

OFF, SIZE = 0xF8D80, 251

# 원문 글자 -> 한글 (반드시 «글자 수가 같아야» 자리 계산이 맞는다)
MAP = {
    '氏': '이', '名': '름',
    '年': '년', '齢': '령', '歳': '세',
    '生': '생', '月': '월', '日': '일', '不': '불', '明': '명',
    '身': '신', '長': '장', '体': '체', '重': '중',
    '血': '혈', '液': '액', '型': '형',
    '家': '가', '族': '족', '構': '구', '成': '성',
    '両': '부', '親': '모', '兄': '형', '弟': '제',
    '病': '병', '死': '사', '恩': '은', '師': '스',
    '携': '소', '帯': '지', '武': '무', '器': '기',
    '裂': '열', '鬼': '귀', '丸': '환',
    '使': '사', '用': '용', '流': '류', '派': '파',
    '夢': '몽', '想': '상', '抜': '발', '刀': '도',
    'タ': '타', 'キ': '키', 'ト': '토',
    'セ': '센', 'ン': '티', 'チ': '미',
    'ロ': '로',
    'は': '는',
    # 「いずれも」= 하나같이 (글자 수 4 로 맞춘다)
    'い': '하', 'ず': '나', 'れ': '같', 'も': '이',
}


def trace(src):
    """(출력, {출력바이트위치: 입력오프셋} 리터럴만)"""
    out, lits = bytearray(), {}
    i, n = 0, len(src)
    while i < n:
        fl = src[i]; i += 1
        for _ in range(7):
            if i >= n:
                break
            if fl & 1:
                lits[len(out)] = i
                out.append(src[i]); i += 1
            else:
                if i + 1 >= n:
                    break
                v = (src[i] << 8) | src[i + 1]; i += 2
                ln, dist = v >> 11, v & 0x7FF
                for _ in range(ln):
                    out.append(out[-dist] if 0 < dist <= len(out) else 0x20)
            fl >>= 1
    return bytes(out), lits


def run(write_path=None):
    d = bytearray(open(os.path.join(ROOT, 'work', 'iso', 'SOUL.BNS'), 'rb').read())
    src = bytes(d[OFF:OFF + SIZE])
    out, lits = trace(src)

    done, blocked = [], []
    p = 0
    while p < len(out):
        b = out[p]
        if 0x81 <= b <= 0x9F or 0xE0 <= b <= 0xEF:
            ch = bytes(out[p:p + 2]).decode('cp932', 'replace')
            kr = MAP.get(ch)
            if kr:
                if p in lits and (p + 1) in lits:
                    nb = struct.pack('>H', K.code_of(kr))
                    d[OFF + lits[p]] = nb[0]
                    d[OFF + lits[p + 1]] = nb[1]
                    done.append(ch + '→' + kr)
                else:
                    blocked.append(ch)
            p += 2
        else:
            p += 1

    print('바꾼 글자 %d개: %s' % (len(done), ' '.join(done)))
    print('못 바꾼 글자 %d개(매치 생성): %s' % (len(blocked), ' '.join(blocked)))
    chk, _ = trace(bytes(d[OFF:OFF + SIZE]))
    print('출력 길이 %d B (원본 %d B) %s'
          % (len(chk), len(out), '동일' if len(chk) == len(out) else '★다름'))
    diff = sum(1 for i in range(SIZE) if src[i] != d[OFF + i])
    print('압축 스트림에서 바뀐 바이트 %d개 / 크기 %d B 불변' % (diff, SIZE))
    o = os.path.join(ROOT, 'work', 'SOUL_KR.BNS')
    open(o, 'wb').write(bytes(d))
    print('-> %s (토큰 구조 무변경)' % o)
    io.open(os.path.join(ROOT, 'work', 'inplace.txt'), 'w', encoding='utf-8').write(
        chk.decode('cp932', 'replace'))


if __name__ == '__main__':
    run()
