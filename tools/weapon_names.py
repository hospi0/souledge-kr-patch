# -*- coding: utf-8 -*-
r"""소울엣지 무기 이름(책 멤버 항목 #7) 한글화 (2026-12-11 하스피 «번역해서 넣고 빌드설치패치갱신»)
  SOUL.BNS 책 멤버 10개(0xCA800 …)의 항목 7 = 무기 자료. 이름 칸 = SJIS 24 B(12자) + 남는 자리 ＿ 채움.
  추출기가 놓친 곳(미번역 검사 tools/... 12-11 에서 발견). 화면에 나오는지는 미확인 — 엣지마스터 무기 화면 추정.
  ⛔칸 안 띄어쓰기 금지: 반각 공백은 2바이트 정렬을 깨고, 전각 공백 0x8140 은 그리기 범위(0x8141~) 밖.
  표기 우선순위: 정식판 소울칼리버 III > II(무기 목록 work/series sc2·sc3_text /3/0·/3/521) > 소울엣지 책 번역 > 한자음.
    정식판: 코레후지·열귀환·멸귀환·치도·쿠나이·원월륜·철룡·비연·참철검·청람·승영·왜도·수월도·팔시온·길로틴·플랑베르쥬·파우스트·
    오메가 소드·소드 브레이커·워 해머·배틀 액스·할버드·레이피어·빨랫대(物干し竿)·청룡도「파산」·뇌염. 눈차쿠 무기는 정식판처럼 이름만.
    시리즈 외래어: クロー→크로. 책 본문도 같은 표기로 build_se SERIES_RE 에서 맞춤.
  python tools/weapon_names.py            → 검사만
  python tools/weapon_names.py --write    → work/out/SOUL.BNS 에 항목 바꿔 넣기(build_se·movelist_kr 다음, build_iso 전)"""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.append(HERE)
from selz_entry import decode
from movelist_kr import fit_any
from build_se import enc

MEMBERS = [0xCA800, 0xDF000, 0xF4000, 0x107800, 0x11A000, 0x131000, 0x14A800, 0x160000, 0x177800, 0x18B800]
ITEM, FIELD = 7, 24
KO = {
    'ソウルエッジ': '소울엣지', 'クレセントアクス': '크레센트액스', 'ツインアクス': '트윈액스', 'クロスアクス': '크로스액스',
    'バトルアクス': '배틀액스', 'レイピア': '레이피어', 'フランベルジュ': '플랑베르쥬', 'アイアンクロー': '아이언크로',
    'フレイムソード': '플레임소드', 'アトラスソード': '아틀라스소드', 'ガイアソード': '가이아소드', 'オメガソード': '오메가소드',
    'グラムブレイド': '그람블레이드', 'ソードブレイカー': '소드브레이커', 'ウォーハンマー': '워해머', 'ギロチン': '길로틴',
    'モーニングスター': '모닝스타', 'ファルシオン': '팔시온', 'バッファローホーン': '버팔로혼', 'マンゴーシュ': '망고슈',
    'ハルバート': '할버드', 'カタール': '카타르', 'ファウスト': '파우스트',
    '是藤': '코레후지', '裂鬼丸': '열귀환', '滅鬼丸': '멸귀환', '鬼丸': '오니마루', '長巻': '장권', '薙刀': '치도',
    '青龍刀「破山」': '청룡도「파산」', '曲刀「雷炎」': '곡도「뇌염」', '円月輪': '원월륜', '斬鉄剣': '참철검', '斬馬刀': '참마도',
    '石棒': '돌몽둥이', '倭刀': '왜도', '十手': '십수', '苦無': '쿠나이', '物干竿': '빨랫대', '青嵐': '청람', '承影': '승영',
    '虎牙刀': '호아도', '水月刀': '수월도', '毒針具': '독침구', '宿鉄刀': '숙철도', '両手剣': '양손검',
    '蛇風（毒針付ヌンチャク）': '사풍', '飛燕（刀剣付ヌンチャク）': '비연',
    '朱雀（鎌付ヌンチャク）': '주작', '鉄龍（鉄製ヌンチャク）': '철룡', '羅漢（金槌付ヌンチャク）': '나한',
}
PAD = '＿'.encode('cp932')


def field(name):
    b = name.encode('cp932')
    return b + PAD * ((FIELD - len(b)) // 2)


def main(write=False):
    sys.stdout.reconfigure(encoding='utf-8')
    src = os.path.join(ROOT, 'work', 'out', 'SOUL.BNS')
    d = bytearray(open(src, 'rb').read())
    orig = open(os.path.join(ROOT, 'work', 'iso', 'SOUL.BNS'), 'rb').read()
    pairs = []
    for jp, ko in KO.items():
        a, b = field(jp), enc(ko)
        assert len(a) == FIELD and len(b) <= FIELD and len(b) % 2 == 0, (jp, ko, len(a), len(b))
        pairs.append((a, b + PAD * ((FIELD - len(b)) // 2)))
    report, total, used = [], 0, set()
    for m in MEMBERS:
        n = struct.unpack_from('<I', d, m)[0]
        offs = list(struct.unpack_from('<%dI' % n, d, m + 4))
        on = list(struct.unpack_from('<%dI' % n, orig, m + 4))
        a, e = m + offs[ITEM], m + offs[ITEM + 1]
        assert d[a:e] == orig[m + on[ITEM]:m + on[ITEM + 1]], ('항목 7 이 원본과 다름 — 이미 바꿨거나 앞 단계가 건드림', hex(m))
        raw = decode(bytes(d[a:e])); new = bytearray(raw); cnt = 0
        for jp_b, ko_b in pairs:
            i = new.find(jp_b)
            while i >= 0:
                new[i:i + FIELD] = ko_b; cnt += 1; used.add(jp_b)
                i = new.find(jp_b, i + FIELD)
        blob, err = fit_any(bytes(new), e - a)
        ok = blob is not None and len(blob) == e - a and decode(blob)[:len(new)] == bytes(new)
        report.append('%06X 이름 %2d개 · 압축 %s %d B %s' % (m, cnt, '맞춤' if ok else '실패', e - a, '✅' if ok else '⛔ %s' % err))
        total += cnt
        if write and ok:
            d[a:e] = blob
    miss = [jp for (jp_b, _), jp in zip(pairs, KO) if jp_b not in used]
    print('\n'.join(report)); print('바꾼 이름 칸 %d개 · 안 쓰인 표 항목 %s' % (total, miss))
    if write:
        assert all('✅' in x for x in report), '⛔ 문제 있음 — 쓰지 않음'
        open(src, 'wb').write(d); print('→', src)


if __name__ == '__main__':
    main('--write' in sys.argv)
