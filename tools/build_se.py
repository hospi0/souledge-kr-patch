# -*- coding: utf-8 -*-
"""소울엣지 한글패치 빌더.

  python tools/build_se.py            미리보기 (디스크 안 건드림)
  python tools/build_se.py --write    work/ 에 산출물 기록 (디스크는 build_iso.py 가)

## 두 갈래
① **평문** `my files/추출/02_평문.tsv`
   실행파일·`.BNS` 의 지정 오프셋에 바로 덮어쓴다. 원본 길이를 넘으면 안 된다.
   남는 자리는 NUL 로 채운다(전부 NUL 종단 문자열).
② **스토리** `my files/번역분할/*.tsv`
   항목을 풀어 → 레코드를 번역문으로 갈아끼우고 → **원본과 «정확히 같은 크기»로** 재압축.
   ⛔코덱 함정 4개는 [[reference_souledge_codec]] — `selz_entry.py` 머리말에 있다.

## 번역 시트 표기
- `|`   = 줄바꿈
- `{n}` = 제어코드. 「제어코드」 열의 `{n}=W7W0` 대응표로 되돌린다.
- `격자` 열이 있으면 고정 격자 — 뒤를 `＿`로 채워 길이를 맞춘다.
"""
import io, os, re, struct, sys, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, r"C:\claude\project\tobal2-kr-patch\tools")
import build_bios_kr as K
from selz_entry import decode, fit_exact, encode
from retarget import verify


def member_end(d, M):
    """멤버가 쓸 수 있는 끝 = 다음 멤버(0x800 정렬 오프셋표)의 시작."""
    i = M + 0x800
    while i + 8 < len(d):
        n = struct.unpack_from('<I', d, i)[0]
        if 1 <= n <= 512 and i + 4 + n * 4 < len(d):
            o = list(struct.unpack_from('<%dI' % n, d, i + 4))
            if o == sorted(o) and o[0] >= 4 and o[-1] < (1 << 24):
                return i
        i += 0x800
    return len(d)


def repack_member(d, M, new_entries, log):
    """항목 몇 개를 새 내용으로 바꾸고 «오프셋 표»를 갱신한다.

    ★항목이 원본보다 커지면 뒤 항목이 밀린다 — 표를 안 고치면 전부 깨진다.
      멤버 끝에 여유가 있으므로(272~59,980 B) 밀어 넣을 수 있다.
    """
    n = struct.unpack_from('<I', d, M)[0]
    offs = [struct.unpack_from('<I', d, M + 4 + i * 4)[0] for i in range(n)]
    end = member_end(d, M)
    body = []
    for i in range(n):
        a = M + offs[i]
        b = M + offs[i + 1] if i + 1 < n else end
        raw = bytes(d[a:b])
        if i == n - 1:
            # ★마지막 항목의 «진짜 끝» = 처음 만나는 256 B 이상 NUL 런.
            #   그 뒤에 또 데이터가 있을 수 있다(세르반테스: NUL 5,706 B 뒤에 별개 블록).
            #   그걸 항목으로 오해하면 여유가 0 으로 보인다.
            seg, j, cut = raw, 0, len(raw)
            while j < len(seg):
                if seg[j] == 0:
                    k = j
                    while k < len(seg) and seg[k] == 0:
                        k += 1
                    if k - j >= 256:
                        cut, end = j, a + k     # 그 NUL 런 끝까지 쓸 수 있다
                        break
                    j = k
                else:
                    j += 1
            raw = bytes(seg[:cut]).rstrip(b'\x00')
        body.append(new_entries.get(i, raw))

    pos, new_offs, out = offs[0], [], bytearray()
    for raw in body:
        new_offs.append(pos)
        out += raw
        pos += len(raw)
    if M + pos > end:
        log.append('   ★멤버 0x%X 가 %d B 넘침 (여유 %d) — 그대로 둠'
                   % (M, M + pos - end, end - M - offs[0] - sum(len(x) for x in body)))
        return False
    d[M + offs[0]:end] = bytes(out) + bytes(end - M - offs[0] - len(out))
    for i, o in enumerate(new_offs):
        struct.pack_into('<I', d, M + 4 + i * 4, o)
    grew = sum(1 for i in new_entries if new_offs[i] != offs[i])
    log.append('   멤버 0x%X 재배치 — 표 %d칸 갱신, 끝 0x%X (여유 %d B)'
               % (M, n, M + pos, end - M - pos))
    return True

ISO = os.path.join(ROOT, 'work', 'iso')
OUTD = os.path.join(ROOT, 'work', 'out')
PLAIN = [os.path.join(ROOT, 'my files', '추출', '02_평문.tsv'),
         os.path.join(ROOT, 'my files', '추출', '04_격자.tsv')]
# 번역이 든 시트를 읽는다. 같은 번호가 여러 곳에 있으면 «뒤 폴더»가 이긴다.
SPLIT = [os.path.join(ROOT, 'my files', '번역분할'),
         os.path.join(ROOT, 'my files', '번역완료')]
LO, HI = 0x8140, 0x9872          # 글리프 로더가 그리는 코드 범위(0x80091738 실측)


# 번역문에 흔히 섞이는 «cp932 에 없는 글자» -> 게임이 쓸 수 있는 것으로
SWAP = {
    '·': '・',      # U+00B7 -> 전각 가운뎃점(0x8145)
    '…': '…',      # 그대로지만 명시
    '‥': '‥',
    '~': '～',
    '–': '－', '—': '－', '‑': '－',
    '“': '“', '”': '”', '‘': '‘', '’': '’',
}


def enc(s):
    """번역문 -> 게임 바이트. 한글은 BIOS 폰트 자리의 SJIS 코드."""
    out = bytearray()
    s = ''.join(SWAP.get(c, c) for c in s)
    for ch in s:
        if ch == '\n':
            out.append(0x0A)
        elif ch.isascii():
            out.append(ord(ch))
        elif ch in K.KS:
            out += struct.pack('>H', K.code_of(ch))
        else:
            b = ch.encode('cp932')
            if len(b) != 2:
                raise SystemExit('★2바이트가 아닌 글자: %r' % ch)
            code = (b[0] << 8) | b[1]
            if not (LO <= code <= HI):
                raise SystemExit('★게임이 못 그리는 글자: %r (0x%04X)' % (ch, code))
            out += b
    return bytes(out)


def rows_of(path):
    """행의 열이 모자라면 빈 문자열로 채운다 — 편집기가 꼬리 탭을 지우는 일이 잦다."""
    lines = io.open(path, encoding='utf-8').read().split('\n')
    head = lines[0].rstrip('\r').split('\t')
    for ln in lines[1:]:
        if not ln.strip():
            continue
        c = ln.rstrip('\r').split('\t')
        c += [''] * (len(head) - len(c))
        yield dict(zip(head, c))


CODE = re.compile(r'\{(\d+)\}')


def restore(text, legend):
    """`{n}` 을 제어코드로, `|` 를 줄바꿈으로 되돌린다."""
    tab = {}
    for m in re.finditer(r'\{(\d+)\}=(\S+)', legend or ''):
        tab[m.group(1)] = m.group(2)
    miss = [m.group(1) for m in CODE.finditer(text) if m.group(1) not in tab]
    if miss:
        raise SystemExit('★대응표에 없는 제어코드 {%s}' % ','.join(miss))
    return CODE.sub(lambda m: tab[m.group(1)], text).replace('|', '\n')


# 12-11 시리즈 이름 통일(하스피: 이름은 1편식) — my files 는 사용자 폴더라 빌드 때 바꿈. 받침 같아 조사 그대로.
SERIES_TERMS = [('베르티에', '벨치')]


# 12-11 무기 이름 정식판(소울칼리버 II·III)·시리즈 표기 통일 + 미번역 한 곳 — (정규식, 바꿀 글). 조사는 받침 따라 같이 바꿈.
#   ★빌드마다 «한 번 이상 걸렸는지» 검사(SERIES_HITS) — 원문 표가 바뀌어 안 걸리면 빌드 중단.
SERIES_RE = [
    (r'렛키마루」(\{\d+\})?\s*는', r'열귀환」\1은'), (r'렛키마루」(\{\d+\})?\s*를', r'열귀환」\1을'), (r'렛키마루', '열귀환'),
    (r'코레토우', '코레후지'), (r'플랑베르주', '플랑베르쥬'), (r'아이언 ?클로', '아이언크로'), (r'기요틴', '길로틴'),
    (r'맹고슈', '망고슈'), (r'모노호시자오', '빨랫대'), (r'돌곤봉', '돌몽둥이'), (r'십수（十手）', '십수'),
    (r'「나기마 키」(\{\d+\})? 를', r'「장권」\1 을'), (r'무기： 나기나타', '무기： 장권'), (r'「나 기 나 타」', '「치 도」'),
    (r'대가」E 로\|して、\{3\}', '대가」E 로|{3}'),          # 미츠루기 책 12쪽 — 원문 「として」 뒷부분이 남아 있던 것
    # 12-12 시리즈 용어 통일 전수 검사(soulcalibur-kr-patch tools/series_terms.py) — 정식판 II·III. 받침 같아 조사 그대로.
    (r'(?:무소|무상) ?발도류', '몽상발도류'), (r'무쌍용파', '무쌍룡파'), (r'(?<![가-힣])자류(?![가-힣])', '자기류'),
    (r'유파：독학', '유파：자기류'), (r'츠바이핸더', '츠바이한더'), (r'덴부 고사이류', '천부고쇄류'), (r'플람베르주', '플랑베르쥬'),
    (r'리치가　제등의　１．５배', '코레후지　１．５배　리치'),   # 24 B 칸 — 코레후지가 길어 어순만 바꿈(띄어쓰기 유지)
    (r'제등＿＿', '코레후지'), (r'석봉＿＿', '돌몽둥이'), (r'짓테', '십수'),   # 격자 칸: 늘어난 글자만큼 ＿를 줄임
    (r'멧키마루', '멸귀환'), (r'나가마키', '장권＿＿'), (r'유파：(\s*)자 류', r'유파：\1자기류'),   # 「我 流」 띄어 쓴 칸 = 같은 폭
    (r'미 쓰 루 기', '미 츠 루 기'),
    (r'(?<![가-힣])[방뱅]구(?=[의를‥！!」\s{]|$)', '반구'),   # バングー — 엔딩 그림(ovl_gfx)과 같게, 받침 같아 조사 그대로
]
SERIES_HITS = {}


def series_terms(t):
    for a, b in SERIES_TERMS: t = t.replace(a, b)
    for a, b in SERIES_RE:
        t, n = re.subn(a, b, t)
        SERIES_HITS[a] = SERIES_HITS.get(a, 0) + n
    return t


def check_series_hits():
    miss = [a for a, _ in SERIES_RE if not SERIES_HITS.get(a)]
    if miss:
        raise SystemExit('★표기 통일 규칙이 한 번도 안 걸림: %s' % miss)


# ------------------------------------------------------------------ ①평문
def do_plain(files, log):
    n, over, seen = 0, [], set()
    rows = [r for p in PLAIN if os.path.exists(p) for r in rows_of(p)]
    for r in rows:
        kr = series_terms(r['번역'].strip())
        key = (r['파일'], r['오프셋'])
        if not kr or key in seen:
            continue
        seen.add(key)
        name, off, bud = r['파일'], int(r['오프셋'], 16), int(r['바이트'])
        # ★반각 공백(1 B)을 쓰면 «바이트 수 = 칸 수 × 2» 관계가 깨진다.
        #   원문은 전부 2바이트 글자라 고정폭 칸과 바이트가 1:2 로 맞물려 있다.
        #   전각 공백(0x8140)도 «안 그리고 커서만 미는» 코드라 화면은 같다.
        kr = kr.replace(' ', '　')
        b = enc(kr)
        if len(b) > bud:
            over.append('%-12s 0x%-8X %2d > %2d B  %s' % (name, off, len(b), bud, kr))
            continue
        # ★★남는 자리는 «＿»(0x8151)로 채운다. NUL 로 채우면 안 된다.
        #   이 칸들은 «고정폭»이라 렌더러가 칸 수만큼 무조건 읽는다
        #   [[feedback_renderer_fixed_token_width]]. NUL 을 만나면 그 뒤가 안 그려져
        #   VRAM 찌꺼기가 보인다(2026-08-30 실기: 「비연（도검쌍절곤）」 뒤 3칸이 깨짐).
        #   ＿는 글리프 로더(0x80091738)가 «안 그리고 커서만 미는» 코드다 —
        #   원본도 「斬鉄剣＿＿＿＿＿＿＿＿＿」처럼 ＿로 채워 놓았다.
        #   종단 바이트(0x00/0x0A)는 이 구간 «밖»이라 건드리지 않는다.
        room = bud - len(b)
        pad = (b'\x20' if room % 2 else b'') + enc('＿') * (room // 2)
        d = files[name]
        d[off:off + bud] = b + pad
        assert len(b + pad) == bud, (name, hex(off))
        n += 1
    # 추출기가 놓친 보충분 — 표에 없는 자리라 직접 지정한다
    import tr_plain
    for (name, off), (bud, kr) in sorted(tr_plain.EXTRA.items()):
        if name not in files:
            continue
        b = enc(kr.replace(' ', '　'))
        if len(b) > bud:
            over.append('%-12s 0x%-8X %2d > %2d B  %s (보충)' % (name, off, len(b), bud, kr))
            continue
        room = bud - len(b)
        pad = (b'\x20' if room % 2 else b'') + enc('＿') * (room // 2)
        files[name][off:off + bud] = b + pad
        n += 1
    log.append('평문        %d행 치환 (예산 초과 %d)' % (n, len(over)))
    for o in over:
        log.append('   ★' + o)


# ---------------------------------------------------------------- ②스토리
def do_story(files, log):
    # (파일, 멤버, 항목) -> 레코드 목록
    by_no = {}                             # 번호 -> 행 (뒤 폴더가 이긴다)
    empty_no = set()                       # ★번역 열이 빈 행
    for dirp in SPLIT:
        if not os.path.isdir(dirp):
            continue
        for fn in sorted(os.listdir(dirp)):
            if not fn.endswith('.tsv'):
                continue
            for r in rows_of(os.path.join(dirp, fn)):
                if '번역' not in r or '멤버' not in r:
                    break                  # 머리글이 다른 파일은 건너뛴다
                if not r['번역'].strip():
                    empty_no.add(r['번호'])
                if r['번역'].strip():
                    # 범위 가르기용 — SKIP_CHAR 는 그 캐릭터를 원문으로,
                    # KEEP_NO 는 그중에서도 «이 번호만» 한글로 둔다
                    if r.get('캐릭터') in os.environ.get('SKIP_CHAR', '').split(','):
                        if r['번호'] not in os.environ.get('KEEP_NO', '').split(','):
                            continue
                    by_no[r['번호']] = r
    # ★★«번역 열이 빈 행»은 조용히 버려진다 — 그게 v0.8 의 미츠루기 14페이지 사고였다
    #   (번역문이 «원문 열»에 들어가 있었다). 반드시 눈에 띄게 세어 둘 것.
    #   [[feedback_builder_silently_drops_unmatched_rows]]
    skipped = sorted(empty_no - set(by_no), key=lambda x: int(x))
    if skipped:
        log.append('★★스토리 시트에 있으나 «번역이 비어» 건너뛴 행 %d개: %s'
                   % (len(skipped), ','.join(skipped[:30])
                      + (' …' if len(skipped) > 30 else '')))
    per = collections.defaultdict(list)
    for r in by_no.values():
        per[(r['멤버'], r['항목'])].append(r)
    for k in per:
        per[k].sort(key=lambda r: int(r['오프셋']))
    if not per:
        log.append('스토리      번역된 행 없음 — 건너뜀')
        return

    d = files['SOUL.BNS']
    done = errs = 0
    grow = {}                                 # 멤버 -> {항목번호: 새 스트림}
    for (mem, ei), recs in sorted(per.items()):
        M = int(mem, 16)
        cnt = struct.unpack_from('<I', d, M)[0]
        offs = [struct.unpack_from('<I', d, M + 4 + i * 4)[0] for i in range(cnt)]
        i = int(ei)
        a = M + offs[i]
        b = M + offs[i + 1] if i + 1 < cnt else None
        if b is None:
            raise SystemExit('★멤버 0x%X 마지막 항목은 아직 지원 안 함' % M)
        out = bytearray(decode(bytes(d[a:b])))
        for r in recs:
            s, body, slot = int(r['오프셋']), int(r['본문B']), int(r['슬롯B'])
            kr = restore(series_terms(r['번역'].strip()), r.get('제어코드', ''))
            e = enc(kr)
            grid = r.get('격자', '').strip()
            if grid:
                if len(e) > body:
                    errs += 1
                    log.append('   ★%s 격자 초과 %d > %d' % (r['번호'], len(e), body))
                    continue
                # ＿는 2 B — 남는 자리가 홀수면 반각 공백 하나로 짝을 맞춘다
                room = body - len(e)
                e = e + (b'\x20' if room % 2 else b'') + enc('＿') * (room // 2)
                if len(e) != body:
                    errs += 1
                    log.append('   ★%s 격자를 ＿로 못 맞춤 (%d/%d)'
                               % (r['번호'], len(e), body))
                    continue
            if len(e) > slot:
                errs += 1
                log.append('   ★%s 슬롯 초과 %d > %d' % (r['번호'], len(e), slot))
                continue
            out[s:s + slot] = e + bytes(slot - len(e))     # 뒤는 NUL 패딩
            done += 1
        p, err = fit_exact(bytes(out), b - a)
        if p is None:
            p = encode(bytes(out))            # 원본보다 커진다 → 항목을 키운다
            grow.setdefault(M, {})[i] = p
            log.append('   멤버 %s 항목 %s 가 %d B 로 커짐 (원본 %d) — 뒤 항목을 민다'
                       % (mem, ei, len(p), b - a))
        if not verify(p, bytes(out)):
            raise SystemExit('★멤버 0x%X 항목 %s 되읽기 검증 실패' % (M, ei))
        if err is None and len(p) == b - a:
            d[a:b] = p
    for M, ents in sorted(grow.items()):
        if not repack_member(d, M, ents, log):
            errs += 1
    log.append('스토리      항목 %d개 / 레코드 %d개 치환 (오류 %d)'
               % (len(per), done, errs))


if __name__ == '__main__':
    write = '--write' in sys.argv
    names = ['SLPS_005.55', 'SOUL.BNS', 'SOULSYS.BNS', 'SOULOVL.BNS']
    src = {n: open(os.path.join(ISO, n), 'rb').read() for n in names
           if os.path.exists(os.path.join(ISO, n))}
    files = {k: bytearray(v) for k, v in src.items()}

    log = []
    do_plain(files, log)
    do_story(files, log)
    check_series_hits()
    log.append('표기 통일 규칙 적용 %s' % {a[:12]: n for a, n in SERIES_HITS.items()})

    log.append('')
    for k in sorted(files):
        n = sum(1 for x, y in zip(files[k], src[k]) if x != y)
        assert len(files[k]) == len(src[k]), k
        log.append('%-12s 변경 %7d B / %d B' % (k, n, len(src[k])))

    print('\n'.join(log))
    if write:
        os.makedirs(OUTD, exist_ok=True)
        for k in files:
            if files[k] != src[k]:
                open(os.path.join(OUTD, k), 'wb').write(bytes(files[k]))
                print('-> work/out/%s' % k)
    else:
        print('\n[미리보기] 기록은 --write')
