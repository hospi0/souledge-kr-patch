# -*- coding: utf-8 -*-
r"""소울엣지 기술표(COMMAND LIST) 한글화 (2026-12-11)
  SOUL.BNS 캐릭터 멤버: 항목 6(·9) = 기술 기록 32 B[이름 0~14 | 커맨드 15~31](0 건너뜀) · 항목 7(·10) = 글자 판 TIM 4bpp 256×128.
  ① 기록의 «0 아닌 덩어리»마다 일본어 → 한글(work/movelist/to_ko.py 의 conv·문구·LIST_FIX) → 같은 시작 위치에 한글 조각 번호(남는 자리 0).
  ② 판: 0~22(화살표·A·B·K·G·＋·빈칸) 그대로, 23~127 + (안 쓰는 아이콘 칸, 모자랄 때만)에 한글 음절을 원본 꼴로 그림
     (14px 굵은 글꼴 4배 초과 표본 → 속 9~15 회색 단계 + 검은 테두리 1 + 투명 0).
  ③ selz 재압축이 원래 항목 크기 안인지 검사. ④ 미리보기: work/movelist/미리보기_<목록>.png(원본 판 | 한글 판) · 미리보기_이름_<목록>.png
  python tools/movelist_kr.py            → 미리보기·검사만
  python tools/movelist_kr.py --write    → work/out/SOUL.BNS 에 항목 바꿔 넣기(⛔미리보기 승인 뒤)"""
import numpy as np
import os, sys, struct, io, json
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.append(HERE); sys.path.append(os.path.join(ROOT, 'work', 'movelist'))
from selz_entry import decode, encode, fit_exact, tokenize, pack, _val, MINLEN


def fit_any(data, size):
    """압축 결과를 정확히 size 바이트로(0 채움 금지). 매치를 한 글자씩 줄여 리터럴로 내보낸다.
    s = 길이≥5 매치에서 줄인 글자 수(+1 B·+1 토큰) · a/b = 길이 3/4 매치 통째 리터럴(+1 B·+2 / +2 B·+3).
    크기 = Σ(리터럴1·매치2) + ceil(토큰수/7)."""
    for lazy in (True, False):
        toks = tokenize(data, lazy=lazy)
        S = sum(1 if t[0] else 2 for t in toks); N = len(toks)
        big = [i for i, t in enumerate(toks) if t[0] == 0 and t[2] >= 5]
        cap = sum(toks[i][2] - MINLEN for i in big)
        l3 = [i for i, t in enumerate(toks) if t[0] == 0 and t[2] == 3]
        l4 = [i for i, t in enumerate(toks) if t[0] == 0 and t[2] == 4]
        plan = None
        for a in range(min(len(l3), 12) + 1):
            for b in range(min(len(l4), 12) + 1):
                for sh in range(cap + 1):
                    v = S + sh + a + 2 * b + (N + sh + 2 * a + 3 * b + 6) // 7
                    if v == size: plan = (sh, a, b); break
                    if v > size: break
                if plan: break
            if plan: break
        if plan is None: continue
        sh, a, b = plan
        cut = {}
        for i in big:
            if sh <= 0: break
            k = min(sh, toks[i][2] - MINLEN); cut[i] = k; sh -= k
        kill = set(l3[:a]) | set(l4[:b])
        new, pos = [], 0
        for i, t in enumerate(toks):
            if i in kill:
                new += [(1, data[pos + k], 1) for k in range(t[2])]
            elif i in cut:
                L = t[2] - cut[i]; dist = t[1] & 0x7FF or 2048
                new.append((0, _val(L, dist), L))
                new += [(1, data[pos + L + k], 1) for k in range(cut[i])]
            else:
                new.append(t)
            pos += t[2]
        out = pack(new)
        if len(out) == size and decode(out)[:len(data)] == data: return out, None
    return None, '맞춤 실패 (%d B)' % size
import bns_members as BM
import sheets as SH
import to_ko

LIST = [(0xB4D800, 6, 7), (0xC86800, 6, 7), (0xDAB000, 6, 7), (0xEF2000, 6, 7), (0xEF2000, 9, 10), (0x100F000, 6, 7), (0x113A000, 6, 7),
        (0x1240800, 6, 7), (0x13AB800, 6, 7), (0x157A800, 6, 7), (0x16BB800, 6, 7), (0x17E4000, 6, 7)]
ICONCH = {v: k for k, v in SH.ICON.items()}
ARROWCH = {c: i for i, c in enumerate(SH.ARROWS) if i}
FONT = r'C:\claude\utils\font\nanum-gothic\NanumGothicExtraBold.ttf'
NOTE = {'（': '(카운터', 'カウンター時のみ五発ヒット）': '때만 5연타)', '（カウンタ': '(카운터', 'ーヒット時のみ二発自動ヒット）': '때 2연타 자동)'}


def items(d, ms, m):
    i = ms.index(m); end = ms[i + 1] if i + 1 < len(ms) else len(d)
    n = struct.unpack_from('<I', d, m)[0]; offs = list(struct.unpack_from('<%dI' % n, d, m + 4))
    return offs + [end - m]


def runs(field):
    out = []; i = 0
    while i < len(field):
        if field[i]:
            j = i
            while j < len(field) and field[j]: j += 1
            out.append((i, field[i:j])); i = j
        else: i += 1
    return out


def ko_of(key, sheet, run, is_name):
    jp = ''.join(SH.glyph(sheet, b) for b in run)
    if all(b < 23 for b in run): return None                 # 아이콘뿐 — 그대로
    t = NOTE.get(jp) or to_ko.conv(jp, is_name)
    for a, b in to_ko.LIST_FIX.get(key, []): t = t.replace(a, b)
    if key == '1240800_6': t = t.replace('카운터 때만 5연타', '카운터 5히트').replace('때만 5연타)', '5히트)')
    return t


def render_tile(ch, font):
    S = 4; W = 16 * S
    im = Image.new('L', (W, W), 0); dr = ImageDraw.Draw(im)
    bb = dr.textbbox((0, 0), ch, font=font); w, h = bb[2] - bb[0], bb[3] - bb[1]
    dr.text(((W - w) // 2 - bb[0], (15 * S - h) // 2 - bb[1]), ch, font=font, fill=255)
    a = np.asarray(im, np.float32).reshape(16, S, 16, S).mean(axis=(1, 3)) / 255.0
    fill = a > 0.35
    out = np.zeros((16, 16), np.uint8)
    pad = np.pad(fill, 1)
    near = np.zeros_like(fill)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            near |= pad[1 + dy:17 + dy, 1 + dx:17 + dx]
    out[near & ~fill] = 1
    # 속 = 밝은 단색 15(규칙: 그라데이션 옮기지 않음), 가장자리만 덮인 정도로 AA(9~14)
    lvl = np.where(a > 0.7, 15, 12)                  # AA 두 단계(압축 크기 — 원래 항목 크기 안에 맞추려고)
    out[fill] = lvl[fill]
    return out


def tim_img(x):
    bl = struct.unpack_from('<I', x, 8)[0]; o = 8 + bl
    _, px, py, w, h = struct.unpack_from('<IHHHH', x, o)
    raw = np.frombuffer(x[o + 12:o + 12 + w * 2 * h], np.uint8).reshape(h, w * 2)
    img = np.zeros((h, w * 4), np.uint8); img[:, 0::2] = raw & 15; img[:, 1::2] = raw >> 4
    clut = np.frombuffer(x[20:20 + 32], '<u2')
    return img, o + 12, clut


def put_img(x, img, at):
    raw = (img[:, 0::2] | (img[:, 1::2] << 4)).astype(np.uint8)
    y = bytearray(x); y[at:at + raw.size] = raw.tobytes(); return bytes(y)


def rgb(img, clut):
    c = clut.astype(np.int32); r = (c & 31) << 3; g = ((c >> 5) & 31) << 3; b = ((c >> 10) & 31) << 3
    pal = np.stack([r, g, b], 1).astype(np.uint8); pal[0] = (30, 30, 60)
    return Image.fromarray(pal[img])


def main(write=False):
    sys.stdout.reconfigure(encoding='utf-8')
    src = os.path.join(ROOT, 'work', 'out', 'SOUL.BNS')
    d = bytearray(open(src, 'rb').read()); orig = open(os.path.join(ROOT, 'work', 'iso', 'SOUL.BNS'), 'rb').read()
    ms = BM.members(orig)
    font = ImageFont.truetype(FONT, 15 * 4)
    report = []
    for m, kl, ks in LIST:
        key = '%X_%d' % (m, kl); sheet = '%X_%d' % (m, ks)
        offs = items(orig, ms, m)
        lst = decode(orig[m + offs[kl]:m + offs[kl + 1]]); tim = decode(orig[m + offs[ks]:m + offs[ks + 1]])
        recs = [bytearray(lst[r * 32:r * 32 + 32]) for r in range(len(lst) // 32)]
        # ① 덩어리 번역 · 음절 모으기
        plan = []; chars = []
        for r, rec in enumerate(recs):
            if rec[0] == 255: plan.append(None); continue
            pr = []
            for base, ln, is_name in ((0, 15, True), (15, 17, False)):
                for st, run in runs(rec[base:base + ln]):
                    t = ko_of(key, sheet, run, is_name)
                    if t is None: continue
                    pr.append((base + st, base + ln, len(run), t))
                    for c in t:
                        if c not in ICONCH and c not in ARROWCH and c != ' ' and c not in chars: chars.append(c)
            plan.append(pr)
        used_icons = set()
        for rec in recs:
            if rec[0] != 255: used_icons |= {b for b in rec if 0 < b < 23}
        slots = list(range(23, 128))
        if len(chars) > len(slots):
            slots += [i for i in range(1, 23) if i not in used_icons and i not in (17, 18, 19, 20, 21, 22)]
        assert len(chars) <= len(slots), (key, '판 칸 모자람', len(chars), len(slots))
        code = {c: slots[i] for i, c in enumerate(chars)}; code[' '] = 22
        for c, v in ICONCH.items(): code[c] = v
        for c, v in ARROWCH.items(): code[c] = v
        # ② 판 그리기
        img, at, clut = tim_img(tim); new = img.copy()
        for i in range(23, 128):
            new[(i // 16) * 16:(i // 16) * 16 + 16, (i % 16) * 16:(i % 16) * 16 + 16] = 0
        for c, i in code.items():
            if i >= 23 or (i in slots and c in chars):
                new[(i // 16) * 16:(i // 16) * 16 + 16, (i % 16) * 16:(i % 16) * 16 + 16] = render_tile(c, font)
        tim2 = put_img(tim, new, at)
        # ③ 기록 다시 쓰기
        lst2 = bytearray(lst); bad = []
        for r, pr in enumerate(plan):
            if pr is None: continue
            rec = recs[r]
            for start, fend, oldlen, t in pr:
                enc = bytes(code[c] for c in t)
                nxt = next((j for j in range(start + oldlen, fend) if rec[j]), fend)
                if start + len(enc) > nxt: bad.append((r, t)); continue
                rec[start:start + oldlen] = b'\0' * oldlen
                rec[start:start + len(enc)] = enc
            lst2[r * 32:r * 32 + 32] = rec
        # ④ 압축 크기
        cl = len(orig[m + offs[kl]:m + offs[kl + 1]]); cs = len(orig[m + offs[ks]:m + offs[ks + 1]])
        el = encode(bytes(lst2)); es = encode(tim2)
        assert decode(el) == bytes(lst2) and decode(es) == tim2, (key, '압축 왕복 실패')
        ok = len(el) <= cl and len(es) <= cs
        report.append('%s 음절 %d/%d칸 · 기록 넘침 %d · 압축 목록 %d/%d 판 %d/%d %s' % (key, len(chars), len(slots), len(bad), len(el), cl, len(es), cs, '✅' if ok and not bad else '⛔'))
        if bad: report.append('   넘침 %s' % bad[:5])
        # 미리보기(원본 판 | 한글 판, 4배) · 이름 띠
        a = rgb(img, clut).resize((1024, 512), Image.NEAREST); b = rgb(new, clut).resize((1024, 512), Image.NEAREST)
        pv = Image.new('RGB', (2060, 540), (80, 0, 0)); pv.paste(a, (0, 28)); pv.paste(b, (1036, 28))
        ImageDraw.Draw(pv).text((6, 4), '%s 원본 | 한글 (4배)' % sheet, fill=(255, 255, 0), font=ImageFont.truetype(FONT, 20))
        pv.save(os.path.join(ROOT, 'work', 'movelist', '미리보기_%s.png' % key))
        tiles = rgb(new, clut)
        rows = [r for r in range(len(recs)) if recs[r][0] != 255]
        strip = Image.new('RGB', (40 + 32 * 32, 34 * len(rows)), (20, 20, 50)); dr = ImageDraw.Draw(strip)
        for j, r in enumerate(rows):
            dr.text((2, 34 * j + 8), str(r), fill=(255, 255, 0))
            rec = lst2[r * 32:r * 32 + 32]
            for p, bb in enumerate(rec):
                if bb and bb < 128:
                    t = tiles.crop(((bb % 16) * 16, (bb // 16) * 16, (bb % 16) * 16 + 16, (bb // 16) * 16 + 16)).resize((32, 32), Image.NEAREST)
                    strip.paste(t, (40 + 32 * p, 34 * j))
        strip.save(os.path.join(ROOT, 'work', 'movelist', '미리보기_이름_%s.png' % key))
        if write and ok and not bad:
            for k, raw, size in ((kl, bytes(lst2), cl), (ks, tim2, cs)):
                blob, err = fit_any(raw, size)            # ★0 채움 금지 — 게임이 토큰으로 읽음(정확히 size)
                assert blob is not None, (key, k, err)
                assert len(blob) == size and decode(blob)[:len(raw)] == raw, (key, k, '정확 맞춤 실패')
                d[m + offs[k]:m + offs[k] + size] = blob
    # ⑤ 의상(2P·3P) 멤버 — 12-12 실기(work/states/u1212_cmd 미츠루기 다른 의상 = 원문 판): 캐릭터마다 멤버 2~3개가
    #    기본 멤버와 «같은 압축 바이트»의 목록·판을 따로 가짐 → 기본 멤버에 쓴 한글 항목을 그대로 복사
    ncopy = 0
    if write:
        base_of = {}
        for m, kl, ks in LIST:
            offs = items(orig, ms, m)
            base_of[(bytes(orig[m + offs[kl]:m + offs[kl + 1]]), bytes(orig[m + offs[ks]:m + offs[ks + 1]]))] = (m, kl, ks, offs)
        bases = {m for m, _, _ in LIST}
        for mm in ms:
            if mm in bases: continue
            n = struct.unpack_from('<I', orig, mm)[0]
            if not (0 < n < 64): continue
            offs2 = items(orig, ms, mm)
            for kl, ks in ((6, 7), (9, 10)):
                if ks + 1 >= len(offs2): continue
                key2 = (bytes(orig[mm + offs2[kl]:mm + offs2[kl + 1]]), bytes(orig[mm + offs2[ks]:mm + offs2[ks + 1]]))
                if key2 not in base_of: continue
                m, bkl, bks, offs = base_of[key2]
                for k2, bk in ((kl, bkl), (ks, bks)):
                    a, b = m + offs[bk], m + offs[bk + 1]
                    d[mm + offs2[k2]:mm + offs2[k2] + (b - a)] = d[a:b]
                ncopy += 1
        report.append('의상 멤버 목록·판 복사 %d쌍' % ncopy)
    print('\n'.join(report))
    if write:
        assert all('✅' in x for x in report if x.startswith(tuple('0123456789ABCDEF'))), '⛔ 문제 있음 — 쓰지 않음'
        open(src, 'wb').write(d); print('→', src)


if __name__ == '__main__':
    main('--write' in sys.argv)
