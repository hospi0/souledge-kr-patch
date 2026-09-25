# -*- coding: utf-8 -*-
"""전 텍스트 추출 — `.BNS` 압축 본문 + 실행파일 평문.

  python tools/extract_all.py

## 구조
- `SOULSYS.BNS` / `SOULOVL.BNS` : 0x800 에 `u32 개수 + u32 오프셋[]`
- `SOUL.BNS` : 0x800 정렬 멤버들. 각 멤버 머리에 다시 `u32 개수 + u32 오프셋[]`
               (멤버 하나 = 캐릭터 하나)
- 항목을 풀어 «텍스트다움» 이 높은 것만 남긴다. 코덱은 [[reference_souledge_codec]].

## 산출
- `my files/추출/01_스토리.tsv`  파일·멤버·항목·페이지·바이트·원문
- `my files/추출/02_실행파일.tsv` 실행파일 평문
- `work/extract_log.txt`
"""
import io, os, re, struct, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from selz_entry import decode
from pages import split
from decode_quality import score

ISO = os.path.join(ROOT, 'work', 'iso')
OUT = os.path.join(ROOT, 'my files', '추출')
ALIGN = 0x800


def esc(s):
    return (s.replace('\\', '\\\\').replace('\n', '\\n')
             .replace('\t', '\\t').replace('\r', ''))


def table_at(d, off, limit):
    """`u32 개수 + u32 오름차순 오프셋[]` 이면 오프셋 목록, 아니면 None"""
    if off + 8 > len(d):
        return None
    n = struct.unpack_from('<I', d, off)[0]
    if not (1 <= n <= 512) or off + 4 + n * 4 > len(d):
        return None
    o = list(struct.unpack_from('<%dI' % n, d, off + 4))
    if o != sorted(o) or o[0] < 4 or o[-1] > limit:
        return None
    return o


def members_of(name, d):
    """(멤버시작, 멤버끝, 오프셋목록) 목록"""
    if name != 'SOUL.BNS':
        o = table_at(d, ALIGN, len(d) - ALIGN)
        return [(ALIGN, len(d), o)] if o else []
    res, starts = [], []
    for a in range(ALIGN, len(d), ALIGN):
        if table_at(d, a, len(d) - a):
            starts.append(a)
    for i, a in enumerate(starts):
        end = starts[i + 1] if i + 1 < len(starts) else len(d)
        res.append((a, end, table_at(d, a, end - a)))
    return res


LO, HI = 0x8140, 0x9872          # 게임 렌더러가 실제로 그리는 코드 범위
KANA = re.compile(r'[ぁ-んァ-ヶ]')


def looks_text(b):
    """게임이 그릴 수 있는 코드 + ASCII 만으로 이뤄져 있고, 가나가 충분히 있는가.

    ⛔단순 «유효 SJIS 비율» 로 거르면 그래픽·모델 데이터가 대량으로 샌다
      (2만 행 중 실제 텍스트는 일부였다).
    """
    n = min(len(b), 2048)
    ok = i = kana = 0
    while i < n:
        c = b[i]
        if c in (0x0A, 0x00) or 0x20 <= c < 0x7F:
            ok += 1; i += 1
        elif (0x81 <= c <= 0x9F or 0xE0 <= c <= 0xEF) and i + 1 < n \
                and 0x40 <= b[i + 1] <= 0xFC and b[i + 1] != 0x7F:
            code = (c << 8) | b[i + 1]
            if not (LO <= code <= HI):
                return False, 0
            try:
                if KANA.match(bytes(b[i:i + 2]).decode('cp932')):
                    kana += 1
            except UnicodeDecodeError:
                return False, 0
            ok += 2; i += 2
        else:
            return False, 0
    return ok >= n * 0.99 and kana >= 10, kana


JPC = re.compile(r'[ぁ-んァ-ヶ一-龠]')


def renderable(b):
    """게임이 실제로 그릴 수 있는 바이트열인가.

    렌더러(0x80092494)는 «0x80 이상이면 무조건 2바이트»로 읽고,
    글리프 로더는 0x8140~0x9872 만 그린다. 그 밖이 섞이면 게임 텍스트가 아니다.
    ★잡음 배제의 기준은 이것 — «유효 SJIS 비율» 같은 느슨한 잣대를 쓰면 그래픽이 샌다.
    """
    i, n = 0, len(b)
    while i < n:
        c = b[i]
        if c < 0x80:
            i += 1; continue
        if i + 1 >= n:
            return False
        code = (c << 8) | b[i + 1]
        if not (LO <= code <= HI):
            return False
        i += 2
    return True


def records(out, s, body, pad, minrun=3):
    """페이지 안을 «NUL 3개 이상» 으로 다시 쪼갠다.

    책 페이지는 안에 NUL 이 없어 한 덩어리로 남고,
    엣지마스터 진행 메시지는 레코드마다 NUL 로 구분돼 있다.
    반환: (시작, 본문길이, 뒤따르는 NUL 길이)
    """
    res, i, end = [], s, s + body
    while i < end:
        j = i
        while j < end:
            if out[j] == 0:
                k = j
                while k < end and out[k] == 0:
                    k += 1
                if k - j >= minrun:
                    break
                j = k
            else:
                j += 1
        k = j
        while k < end and out[k] == 0:
            k += 1
        if j > i:
            res.append((i, j - i, k - j))
        i = k if k > j else j + 1
    if res and res[-1][0] + res[-1][1] == end:
        a, b, _ = res[-1]
        res[-1] = (a, b, pad)                 # 마지막 레코드는 슬롯 패딩까지
    return res or [(s, body, pad)]


def page_ok(t):
    """★판정은 «페이지 단위»로. 항목 전체 비율로 걸면 진짜 데이터가 탈락한다
       ([[feedback_detector_ratio_per_string_not_per_region]])."""
    s = t.strip('\x20　\n\x00')
    if len(s) < 4 or len(JPC.findall(s)) < 2:
        return False
    # ⛔NUL 은 잡음이 아니라 «패딩·구분자» 다. 이걸 잡음으로 세면 진행 메시지가 통째로 탈락한다.
    bad = sum(1 for c in s if c == '�' or (ord(c) < 0x20 and c not in '\n\x00'))
    return bad <= len(s) * 0.02


def entry_maybe_text(b):
    """항목 훑기용 싼 사전판정 — 그릴 수 있는 코드의 가나가 충분히 있는가"""
    kana = i = 0
    n = len(b)
    while i < n - 1:
        c = b[i]
        if (0x81 <= c <= 0x9F) and 0x40 <= b[i + 1] <= 0xFC:
            code = (c << 8) | b[i + 1]
            if 0x829F <= code <= 0x8396:          # 히라가나·가타카나
                kana += 1
                if kana >= 24:
                    return True
            i += 2
        else:
            i += 1
    return False


JP = re.compile(r'[ぁ-んァ-ヶ一-龠０-９Ａ-Ｚａ-ｚ]')


def scan_exe(d):
    """실행파일에서 일본어가 든 문자열 뽑기"""
    rows, i, n = [], 0, len(d)
    while i < n:
        b = d[i]
        if (0x81 <= b <= 0x9F or 0xE0 <= b <= 0xEF) and i + 1 < n and 0x40 <= d[i + 1] <= 0xFC:
            j, s = i, i
            while j < n:
                c = d[j]
                if (0x81 <= c <= 0x9F or 0xE0 <= c <= 0xEF) and j + 1 < n and 0x40 <= d[j + 1] <= 0xFC:
                    j += 2
                elif 0x20 <= c < 0x7F:
                    j += 1
                else:
                    break
            raw = d[s:j]
            # ★잡음 배제 3종: ①게임이 그릴 수 있는 코드만 ②NUL/＿ 로 끝남
            #                ③가나·전각영숫자가 실제로 있음
            # (이 셋을 안 걸면 우연히 SJIS 로 읽히는 바이트쌍이 1400건 쏟아진다)
            ok = len(raw) >= 8 and renderable(raw)
            if ok and not (j >= n or d[j] in (0x00, 0x20, 0x0A)):
                ok = False
            if ok:
                try:
                    t = raw.decode('cp932')
                except UnicodeDecodeError:
                    t = None
                # 일본어가 «대부분» 이어야 한다 — 반쯤 ASCII 인 건 우연히 읽힌 바이트다.
                # ★＿(전각 언더바)·전각공백은 «고정 격자의 채움» 이므로 비율에서 뺀다
                #   (안 빼면 「斬鉄剣＿＿＿＿＿＿＿＿＿」 같은 무기 이름이 통째로 탈락한다)
                core = t.strip('＿　 ').replace('＿', '') if t else ''
                if t and len(JP.findall(t)) >= 3 and core and \
                        len(JP.findall(core)) >= len(core) * 0.6:
                    rows.append((s, len(raw), t))
            i = max(j, i + 2)
        else:
            i += 1
    return rows


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    log, story = [], []
    story.append('\t'.join(['파일', '멤버', '항목', '페이지', '오프셋',
                            '본문B', '슬롯B', '원문', '번역']))

    for name in ('SOUL.BNS', 'SOULSYS.BNS', 'SOULOVL.BNS'):
        p = os.path.join(ISO, name)
        if not os.path.exists(p):
            log.append('%s 없음' % name); continue
        d = open(p, 'rb').read()
        mem = members_of(name, d)
        log.append('%s: 멤버 %d개' % (name, len(mem)))
        nt = 0
        for mi, (ms, me, offs) in enumerate(mem):
            for ei in range(len(offs)):
                a = ms + offs[ei]
                b = ms + offs[ei + 1] if ei + 1 < len(offs) else me
                if not (ms < b <= me) or b - a < 16 or b - a > 4 << 20:
                    continue
                try:
                    out = decode(d[a:b], limit=1 << 20)
                except Exception:
                    continue
                if not entry_maybe_text(out):
                    continue
                got = []
                for pi, (s, body, pad) in enumerate(split(out)):
                    if body < 8:
                        continue
                    # 페이지 안이 «NUL 3개 이상» 으로 나뉘면 레코드다(진행 메시지 등)
                    for rs, rb, rp in records(out, s, body, pad):
                        raw = out[rs:rs + rb]
                        if not renderable(raw):
                            continue
                        t = raw.decode('cp932', 'replace')
                        if not page_ok(t):
                            continue
                        got.append('\t'.join([name, '0x%X' % ms, str(ei), str(pi),
                                              str(rs), str(rb), str(rb + rp),
                                              esc(t), '']))
                if len(got) >= 3:            # 잡음 항목 배제
                    nt += 1
                    story += got
        log.append('   텍스트 항목 %d개' % nt)

    io.open(os.path.join(OUT, '01_스토리.tsv'), 'w', encoding='utf-8').write(
        '\n'.join(story))
    log.append('01_스토리.tsv — %d행' % (len(story) - 1))

    # 평문 훑기 — 실행파일 + `.BNS` 원본(압축 안 된 자리)
    ex = ['\t'.join(['파일', '오프셋', '바이트', '원문', '번역'])]
    nex = 0
    for fn in ('SLPS_005.55', 'SOULSYS.BNS', 'SOULOVL.BNS', 'SOUL.BNS'):
        p = os.path.join(ISO, fn)
        if not os.path.exists(p):
            continue
        rows = scan_exe(open(p, 'rb').read())
        log.append('   평문 %-12s %d건' % (fn, len(rows)))
        nex += len(rows)
        for off, ln, t in rows:
            ex.append('\t'.join([fn, '0x%X' % off, str(ln), esc(t), '']))
    io.open(os.path.join(OUT, '02_평문.tsv'), 'w', encoding='utf-8').write(
        '\n'.join(ex))
    log.append('02_평문.tsv — %d행' % nex)

    txt = '\n'.join(log)
    io.open(os.path.join(ROOT, 'work', 'extract_log.txt'), 'w',
            encoding='utf-8').write(txt)
    print(txt)
