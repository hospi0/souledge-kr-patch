# -*- coding: utf-8 -*-
"""기술표 일본어 → 한글 (2026-12-11) — names_jp.tsv → names_ko.tsv
  이름: 가타카나 이름 = kata_ko.tsv(손 번역) · 문구 표 PHRASE · 나머지 한자 = 한자음(hanja) + 첫 음절 두음법칙.
  커맨드 칸의 일본어 문구도 PHRASE 로. 아이콘(ＡＢＫＧ＋·화살표·빈칸)은 그대로. 남은 가나는 «?가나» 로 표시."""
import os, re, io
import hanja
HERE = os.path.dirname(os.path.abspath(__file__))
ICONS = set('ＡＢＫＧ＋　↖↑↗↙↓↘←→⇙⇓⇘⇐⇒⇖⇑')
PHRASE = [
 ('（カウンタヒット時のみ二発自動ヒット）', '(카운터 때 2연타 자동)'), ('（カウンター時のみ五発ヒット）', '(카운터 때만 5연타)'),
 ('（でキャンセル可）', '(로 캔슬 가능)'), ('（で可）', '(로 가능)'),
 ('相手に背中を見せて', '등 보이고'), ('相手に背を見せて', '등 보이고'), ('相手がダウン中', '상대 다운 중'), ('相手ダウン中', '상대 다운 중'),
 ('しゃがみ前進始め', '앉아 전진 시작'), ('しゃがみ前歩き始め', '앉아 걷기 시작'), ('ローリングクレイジー中', '롤링 크레이지 중'),
 ('ヴァイルステア中', '바일 스테어 중'), ('スラストヒット中', '스러스트 히트 중'), ('ラストヒット中', '라스트 히트 중'), ('立ちガード中', '서서 가드 중'),
 ('立ち上がり中', '일어서며'), ('立ち途中', '일어서는 중'), ('背後から', '뒤에서'), ('走って', '달리며'),
 ('返し投げ技', '되던지기'), ('投げ技', '던지기'),
 ('殺メ時雨', '살 시우'), ('離レ是藤', '이 시등'), ('榊ノ餞', '신목의 전'), ('茜ノ暮六', '천의 모륙'), ('三途ノ渡', '삼도의 도'),
 ('黄泉ノ連', '황천의 연'), ('滑り淡雪', '활 담설'), ('崖渡し', '애도'), ('百鬼', '백귀'),
]
KATA = dict(l.split('\t') for l in io.open(os.path.join(HERE, 'kata_ko.tsv'), encoding='utf-8').read().splitlines() if '\t' in l)
LIST_FIX = {'1240800_6': [('카운터 때만 5연타', '카운터 5히트'), ('상대 다운 중', '다운 중'), ('뒤에서', '등 뒤'), ('앉아 전진 시작', '앉아 전진'),
                          ('새디스틱', '사디스틱'), ('엄브렐러', '엄브렐라'), ('길로틴', '기로틴'), ('스텝 클로', '스테프 클로'), ('슈레더', '스레더')]}   # 볼도: 판 105칸 + 안 쓰는 아이콘 9칸
INIT = {'랴': '야', '려': '여', '례': '예', '료': '요', '류': '유', '리': '이', '녀': '여', '뇨': '요', '뉴': '유', '니': '이'}


def dueum(s):
    if not s: return s
    c = s[0]
    if c in INIT: return INIT[c] + s[1:]
    o = ord(c) - 0xAC00
    if 0 <= o < 11172 and o // 588 == 5:          # 초성 ㄹ → ㄴ (라·로·루·르·래·뢰)
        return chr(0xAC00 + 2 * 588 + o % 588) + s[1:]
    return s


CAL = dict(l.split('\t') for l in io.open(os.path.join(HERE, 'calibur_align.tsv'), encoding='utf-8').read().splitlines()
           if '\t' in l and not l.startswith('#'))   # 소울칼리버 한글판 표기 맞춤(12-11)


_OFFP = os.path.join(HERE, 'official_align.tsv')     # 12-11 시리즈 정식 표기(소울칼리버 II·III 정식판) — soulcalibur-kr-patch tools/series_apply.py 가 만듦
OFF = dict(l.split('\t')[:2] for l in io.open(_OFFP, encoding='utf-8').read().splitlines()
           if '\t' in l and not l.startswith('#')) if os.path.exists(_OFFP) else {}


def conv(t, is_name):
    if is_name:
        import unicodedata
        k = unicodedata.normalize('NFKC', t).strip()
        if k in OFF: return OFF[k]
        if k in CAL: return CAL[k]
        core = t.rstrip(''.join(ICONS) + '立しし走背相')
        tail = t[len(core):]
        if core in KATA: return KATA[core] + conv(tail, False) if tail else KATA[core]
    out = re.sub(r'（(.)でキャンセル可）', lambda m: '\0(' + m.group(1) + '로 캔슬 가능)\1', t)
    for a, b in PHRASE: out = out.replace(a, '\0' + b + '\1')
    # 한자 → 한자음(문구로 바꾼 곳 밖만)
    res = ''; prot = False; word = ''
    def flush(w):
        return dueum(hanja.translate(w.replace('糸', '\x01'), 'substitution').replace('\x01', '사')) if w else ''   # 糸 = 실 사(라이브러리는 멱)
    for ch in out:
        if ch == '\0': res += flush(word); word = ''; prot = True; continue
        if ch == '\1': prot = False; continue
        if prot: res += ch; continue
        if '一' <= ch <= '鿿': word += ch; continue
        res += flush(word); word = ''
        res += ch if (ch in ICONS or ch in '・') else ('?' + ch if re.match(r'[぀-ヿ（）]', ch) else ch)
    res += flush(word)
    return res.replace('・', ' ')


def main():
    L = [l.split('\t') for l in io.open(os.path.join(HERE, 'names_jp.tsv'), encoding='utf-8').read().splitlines()[1:]]
    rows = ['list\tidx\tname_jp\tname_ko\tcmd_jp\tcmd_ko']; bad = 0
    NOTE = {('（', 'カウンター時のみ五発ヒット）'): ('(카운터', '때만 5연타)'),
            ('（カウンタ', 'ーヒット時のみ二発自動ヒット）'): ('(카운터', '때 2연타 자동)')}   # 이름·커맨드 칸에 걸친 설명 줄
    for k, i, n, c in L:
        if (n, c) in NOTE: nk, ck = NOTE[(n, c)]
        else: nk = conv(n, True); ck = conv(c, False)
        for a_, b_ in LIST_FIX.get(k, []):             # 판 칸이 모자란 목록만 표기 줄임
            nk = nk.replace(a_, b_); ck = ck.replace(a_, b_)
        if '?' in nk + ck: bad += 1
        rows.append('\t'.join([k, i, n, nk, c, ck]))
    io.open(os.path.join(HERE, 'names_ko.tsv'), 'w', encoding='utf-8').write('\n'.join(rows) + '\n')
    print('기술', len(L), '· 가나 남음', bad)


if __name__ == '__main__':
    main()
