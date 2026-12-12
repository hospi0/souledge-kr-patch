# -*- coding: utf-8 -*-
"""SOULOVL.BNS 그림 글자 한글화 (12-12 하스피 «소울엣지 그래픽 작업 안된게 있어» — 미츠루기·타키 스테이트)
  · 스토리 시작 멤버 18E000~2C2800(10명): 항목1 「○○編」 제목(8bpp, 높이 210 = 세로 한 판 / 180 = 512×90 가로줄을 90줄 띠 2개로)
                                       항목3·4 문구 「歴史に選ばれて…」(4bpp 256×240 = 768×80 줄을 80줄 띠 3개로, 멤버마다 같은 그림)
  · 엔딩 멤버 2EC000~440800(10명): 항목1~3 세로 글(4bpp, 폭 128/192 × 200)
  번역 = work/ovl_gfx_kr.tsv. 새 그림은 «원본 잉크 상자» 안에 맞춤 → 화면 자리 그대로.
  압축 = selz, fit_any 로 원래 항목 크기와 «정확히 같게»(멤버 배치·위치표 그대로).

  python -P tools/ovl_gfx.py preview   → work/review/ovl_*.png (원본|한글, 실제 팔레트 2배)
  python -P tools/ovl_gfx.py --write   → work/out/SOULOVL.BNS (build_se --write 다음, build_iso 전)"""
import os, sys, io, struct
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from selz_entry import decode
import bns_members as BM
from movelist_kr import fit_any

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'work', 'iso', 'SOULOVL.BNS')
OUT = os.path.join(ROOT, 'work', 'out', 'SOULOVL.BNS')
TSV = os.path.join(ROOT, 'work', 'ovl_gfx_kr.tsv')
F_GOTHIC = r'C:\claude\utils\font\nanum-gothic\NanumGothicBold.ttf'
F_MYEONG = r'C:\claude\utils\font\nanum-myeongjo\NanumMyeongjoExtraBold.ttf'
F_END = r'C:\claude\utils\font\nanum-myeongjo\NanumMyeongjoExtraBold.ttf'   # 12-12 하스피 «엔딩 너무 흐리고 폰트가 너무 딱딱해» → 명조·또렷하게
F_TITLE = r'C:\claude\utils\font\nanum-myeongjo\NanumMyeongjoExtraBold.ttf'   # 12-12 하스피 «제목도 명조»
SS = 4
STORY = [0x18E000, 0x1AF000, 0x1D0800, 0x1F1800, 0x211000, 0x234000, 0x25B000, 0x27C000, 0x2A1000, 0x2C2800]
ENDING = [0x2EC000, 0x311000, 0x335800, 0x35C000, 0x381000, 0x3A9000, 0x3CE800, 0x3F5000, 0x41B000, 0x440800]
PUNCT_SP = ',.!?、。…」』)'


# ------------------------------------------------------------------ 묶음·TIM
def items(d, ms, m):
    n = struct.unpack_from('<I', d, m)[0]; offs = list(struct.unpack_from('<%dI' % n, d, m + 4))
    k = ms.index(m); end = ms[k + 1] if k + 1 < len(ms) else len(d)
    return offs + [end - m]


def tim_read(b):
    fl = struct.unpack_from('<I', b, 4)[0]; cl, cx, cy, cw, ch = struct.unpack_from('<IHHHH', b, 8)
    clut = np.frombuffer(b[20:20 + cw * ch * 2], '<u2').copy(); o = 8 + cl
    il, px, py, w, h = struct.unpack_from('<IHHHH', b, o)
    raw = np.frombuffer(b[o + 12:o + il], np.uint8)
    if fl & 3 == 0:
        idx = np.zeros((h, w * 4), np.uint8); r = raw.reshape(h, w * 2); idx[:, 0::2] = r & 15; idx[:, 1::2] = r >> 4
    else:
        idx = raw.reshape(h, w * 2).copy()
    return dict(fl=fl, clut=clut, idx=idx, at=o + 12, size=il - 12)


def tim_write(b, t, idx):
    if t['fl'] & 3 == 0:
        raw = (idx[:, 0::2] | (idx[:, 1::2] << 4)).astype(np.uint8)
    else:
        raw = idx.astype(np.uint8)
    y = bytearray(b); y[t['at']:t['at'] + raw.size] = raw.tobytes(); assert raw.size == t['size']
    return bytes(y)


def pal_rgb(clut):
    c = clut.astype(np.int32)
    return np.stack([(c & 31) << 3, ((c >> 5) & 31) << 3, ((c >> 10) & 31) << 3], 1).astype(np.float32)


def to_png(idx, clut, S=2):
    p = pal_rgb(clut).astype(np.uint8); img = p[idx]; img[idx == 0] = (40, 40, 64)
    return Image.fromarray(img).resize((idx.shape[1] * S, idx.shape[0] * S), Image.NEAREST)


# ------------------------------------------------------------------ 글자 알파
_fcache = {}


def font_px(path, px):
    """«한» 잉크 높이가 px 가 되는 SS 배 글꼴"""
    key = (path, px)
    if key not in _fcache:
        best = None
        for s in range(4 * SS, 200 * SS):
            f = ImageFont.truetype(path, s); bx = f.getbbox('한')
            if bx[3] - bx[1] <= px * SS: best = f
            else: break
        _fcache[key] = best
    return _fcache[key]


def glyph_alpha(ch, path, px, rotate=False):
    """한 글자 알파(px×px 칸, SS 초과 표본 평균). rotate = 세로쓰기용 90° 돌림(괄호·따옴표·…)"""
    f = font_px(path, px); top = f.getbbox('한')[1]; C = px * SS
    im = Image.new('L', (C * 2, C * 2)); dr = ImageDraw.Draw(im)
    w = f.getlength(ch)
    dr.text(((C * 2 - w) / 2, C / 2 - top), ch, font=f, fill=255)
    if rotate: im = im.rotate(-90, resample=Image.BICUBIC, center=(C, C))
    im = im.crop((C // 2, C // 2, C // 2 + C, C // 2 + C))
    a = np.asarray(im, np.float32).reshape(px, SS, px, SS).mean((1, 3)) / 255.0
    return xs2(a)


XS = 2   # ★게임이 이 텍스처들을 가로 절반으로 찍음 → 원본 글자도 가로 2배로 그려져 있음


def xs2(a):
    h, w = a.shape
    return np.clip(np.asarray(Image.fromarray(a).resize((w * XS, h), Image.BILINEAR)), 0, 1)


def line_alpha(txt, path, px, track=0.0):
    """가로 한 줄 알파 — 높이 = px+여백, 잉크 상자로 자르지 않고 (알파, 잉크 x0, x1)"""
    f = font_px(path, px); top = f.getbbox('한')[1]
    W = int((f.getlength(txt) + track * SS * len(txt)) / SS) + px * 2; H = px * 2
    im = Image.new('L', (W * SS, H * SS)); dr = ImageDraw.Draw(im); x = px * SS
    for ch in txt:
        dr.text((x, px // 2 * SS - top), ch, font=f, fill=255); x += f.getlength(ch) + track * SS
    a = np.asarray(im, np.float32).reshape(H, SS, W, SS).mean((1, 3)) / 255.0
    ys = np.where(a.max(1) > 0.02)[0]; xs = np.where(a.max(0) > 0.02)[0]
    return xs2(a[ys.min():ys.max() + 1, xs.min():xs.max() + 1])


def ink_box(idx, bg=0):
    m = idx != bg; ys = np.where(m.any(1))[0]; xs = np.where(m.any(0))[0]
    return ys.min(), ys.max() + 1, xs.min(), xs.max() + 1


def squeeze_punct(t):
    out = []
    for i, c in enumerate(t):
        if c == ' ' and i and t[i - 1] in PUNCT_SP and not (i + 1 < len(t) and t[i + 1] == ' '):
            continue                       # 규칙: 문장부호 뒤 공백 지움
        out.append(c)
    return ''.join(out)


def dilate(m, r):
    out = m.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dy * dy + dx * dx > r * r + r: continue
            out |= np.roll(np.roll(m, dy, 0), dx, 1)
    return out


# ------------------------------------------------------------------ 세로쓰기 (엔딩)
ROT = set('「」『』()（）…ー-~"“”')


def wrap_cols(text, cap):
    """세로 단 나누기: 「『 앞·」』 뒤에서 단을 끊고, 나머지는 cap 자 안에서 띄어쓰기 자리로"""
    segs = []; cur = ''
    for part in text.replace('|', ' ').split(' '):
        pass
    t = ' '.join(x for x in text.split('|'))
    t = squeeze_punct(t.replace('  ', ' '))
    # 강제 끊기 표시
    out = []; buf = ''
    i = 0
    tokens = []
    w = ''
    for ch in t:
        if ch in '「『' and w.strip():
            tokens.append(w); w = ''
            tokens.append('\n')
        w += ch
        if ch == ' ':
            tokens.append(w); w = ''
        if ch in '」』':
            tokens.append(w); w = ''; tokens.append('\n')
    if w: tokens.append(w)
    col = ''
    for tk in tokens:
        if tk == '\n':
            if col.strip(): out.append(col.rstrip())
            col = ''; continue
        if len((col + tk).rstrip()) <= cap:
            col += tk
        else:
            if col.strip(): out.append(col.rstrip())
            col = tk.lstrip()
            while len(col) > cap:
                out.append(col[:cap]); col = col[cap:]
    if col.strip(): out.append(col.rstrip())
    return out


def vertical_page(text, H, W, box):
    """오른쪽 단부터. 글자 크기는 «단 수 × 단 폭 ≤ 쪽 폭» 이 되는 가장 큰 값(최대 = 원본 글자 높이)"""
    y0, y1, x0, x1 = box
    for px in range(14, 7, -1):
        pitch = px + 1; cap = (y1 - y0 + 1) // pitch
        cols = wrap_cols(text, cap)
        colw = px * XS + max(3, px // 2)
        if len(cols) * colw - (colw - px * XS) <= W - 4: break
    A = np.zeros((H, W), np.float32)
    x = min(x1, W - 2) - px * XS
    q = 0
    for col in cols:
        y = y0
        for ch in col:
            if ch == ' ':
                y += pitch // 2; continue
            if ch == '　':
                y += pitch; continue
            c = ch
            if ch == '"': c = '“' if q % 2 == 0 else '”'; q += 1
            g = glyph_alpha(c, F_END, px, rotate=ch in ROT or ch == '"')
            if ch in ',.、。':               # 세로쓰기 구두점 = 칸 오른쪽 위
                g = np.roll(np.roll(g, -int(px * 0.55), 0), int(px * 0.55 * XS), 1)
            if y + px <= H and x >= 0:
                A[y:y + px, x:x + px * XS] = np.maximum(A[y:y + px, x:x + px * XS], g)
            y += pitch
        x -= colw
    return A, px, len(cols)


def ending_idx(alpha):
    """흰 몸통 13 + 짧은 AA(밝은 회색 9~12) + 검은 테두리 1 — 원본처럼 또렷하게(흐린 회색 번짐 없음)"""
    a = np.clip((alpha - 0.12) / 0.45, 0, 1)
    out = np.zeros(alpha.shape, np.uint8)
    body = a > 0.08
    edge = dilate(body, 1) & ~body
    out[edge] = 1
    lv = np.where(a > 0.7, 13, np.where(a > 0.45, 11, 9))
    out[body] = lv[body]
    return out


# ------------------------------------------------------------------ 문구 (768×80 줄 2덩어리)
def strips_to_line(idx):
    return np.hstack([idx[80 * s:80 * s + 80] for s in range(3)])


def line_to_strips(line):
    return np.vstack([line[:, 256 * s:256 * s + 256] for s in range(3)])


def bands(line, bg=0):
    rows = (line != bg).any(1); out = []; y = 0
    while y < len(rows):
        if rows[y]:
            z = y
            while z < len(rows) and rows[z]: z += 1
            out.append((y, z)); y = z
        else: y += 1
    return out


def prologue_idx(orig_line, lines):
    """원본 줄 띠(세로 구간)마다 잉크 x 시작에 맞춰 한글 줄. 몸통 4·AA 3·그림자 2(+1,+1)·테두리 1"""
    H, W = orig_line.shape
    bs = bands(orig_line)
    bs = [b for b in bs if b[1] - b[0] >= 4][:len(lines)]
    A = np.zeros((H, W), np.float32)
    right = max(np.where((orig_line[ya:yb] != 0).any(0))[0].max() + 1 for ya, yb in bs)
    for li, ((ya, yb), t) in enumerate(zip(bs, lines)):
        seg = orig_line[ya:yb]; xs = np.where((seg != 0).any(0))[0]; xa, xb = xs.min(), xs.max() + 1
        lead = len(t) - len(t.lstrip('　')); t = t.strip('　')
        px = max(8, (yb - ya) - 4)
        al = line_alpha(t, F_MYEONG, px)
        xa2 = xa                                            # 들여쓰기 = 원본 잉크 시작 그대로
        maxw = right - xa2
        if al.shape[1] > maxw:
            al = np.clip(np.asarray(Image.fromarray(al).resize((maxw, al.shape[0]), Image.LANCZOS)), 0, 1)
        h, w = al.shape; yy = ya + max(0, ((yb - ya) - h) // 2)
        if li == len(lines) - 1: xa2 = xb - w                 # 출전 줄 = 원본처럼 오른쪽 끝 맞춤
        A[yy:yy + h, xa2:xa2 + w] = np.maximum(A[yy:yy + h, xa2:xa2 + w], al[:min(h, H - yy)])
    out = np.zeros((H, W), np.uint8)
    body = A > 0.08
    shadow = np.roll(np.roll(body, 2, 0), 2, 1) & ~body
    edge = dilate(body | shadow, 1) & ~body & ~shadow
    out[edge] = 1; out[shadow] = 2
    out[body] = np.where(A[body] > 0.55, 4, 3)
    return out


# ------------------------------------------------------------------ 제목 (8bpp, 하늘색 빛)
def title_alpha(text, shape, box, horizontal):
    H, W = shape; y0, y1, x0, x1 = box
    A = np.zeros((H, W), np.float32)
    parts = text.split('|')
    if horizontal:
        t = ' '.join(parts).replace('  ', ' ')
        px = int((y1 - y0) * 0.86)
        al = line_alpha(t, F_TITLE, px, track=2)
        if al.shape[1] > x1 - x0:
            al = np.clip(np.asarray(Image.fromarray(al).resize((x1 - x0, al.shape[0]), Image.LANCZOS)), 0, 1)
        h, w = al.shape; yy = y0 + ((y1 - y0) - h) // 2; xx = x0 + ((x1 - x0) - w) // 2
        A[yy:yy + h, xx:xx + w] = al
        return A
    # 세로: 단마다(오른쪽부터) 글자를 세로로, 「편」은 마지막 단 끝에 반 칸 띄워 붙임(원본 「タキ／編」 꼴)
    cols = parts[:-1] if parts[-1] == '편' and len(parts) > 1 else parts[:]
    if parts[-1] == '편' and len(parts) > 1: cols[-1] = cols[-1] + ' 편'
    ncol = len(cols)
    units = max(sum(0.5 if c == ' ' else 1.08 for c in col) for col in cols)
    px = int(min((y1 - y0) / units, (x1 - x0) / (ncol * XS * 1.05)))
    cw = (x1 - x0) / ncol
    for k, col in enumerate(cols):
        cx = int(x1 - cw * (k + 0.5) - px * XS / 2)
        y = y0 + int(((y1 - y0) - px * sum(0.5 if c == ' ' else 1.08 for c in col)) / 2) if ncol == 1 else y0
        for ch in col:
            if ch == ' ': y += px // 2; continue
            g = glyph_alpha(ch, F_TITLE, px)
            h = max(0, min(px, H - y))
            A[y:y + h, cx:cx + px * XS] = np.maximum(A[y:y + h, cx:cx + px * XS], g[:h])
            y += int(px * 1.08)
    return A


def title_rgb(A):
    body = A
    m = Image.fromarray((np.clip(A, 0, 1) * 255).astype(np.uint8))
    glow = np.asarray(m.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(5)), np.float32) / 255.0
    glow = np.clip(glow * 1.6, 0, 1)
    sh = np.roll(np.roll(A, 2, 0), 2, 1)
    rgb = np.zeros(A.shape + (3,), np.float32)
    cyan = np.array([64, 200, 200], np.float32)
    rgb += glow[..., None] * cyan
    rgb = rgb * (1 - sh[..., None] * 0.8)                       # 오른쪽 아래 어두운 그림자
    rgb = rgb * (1 - body[..., None]) + body[..., None] * np.array([248, 248, 248], np.float32)
    return rgb, np.maximum(glow, body)


def quant(rgb, cov, clut, keep_zero=True):
    P = pal_rgb(clut); idx = np.zeros(cov.shape, np.uint8)
    on = cov > 0.03
    if not on.any(): return idx
    v = rgb[on]
    cand = np.arange(1, len(P))
    d = ((v[:, None, :] - P[None, cand, :]) ** 2).sum(2)
    idx[on] = cand[d.argmin(1)]
    return idx


# ------------------------------------------------------------------ 표
def read_tsv():
    rows = io.open(TSV, encoding='utf-8').read().splitlines()[1:]
    out = {}
    for l in rows:
        c = l.split('\t')
        if len(c) < 5: continue
        out[(c[0], int(c[1]), c[2])] = c[4]
    return out


def build(write=False, preview=True):
    d = open(SRC, 'rb').read(); ms = BM.members(d)
    T = read_tsv(); new = bytearray(d)          # SOULOVL 은 이 도구만 고침 → 항상 원본에서
    prev = []; log = []
    def put(m, e, newblob):
        offs = items(d, ms, m); a, b = offs[e], offs[e + 1]
        z = b
        blob = bytes(newblob)
        packed, err = fit_any(blob, b - a)
        if packed is None:
            log.append('★%06X #%d 압축 넘침 (원래 %d B)' % (m, e, b - a)); return False
        new[m + a:m + b] = packed; return True
    # 문구
    for e in (3, 4):
        lines = [squeeze_punct(x) for x in T[('*', e, '문구')].split('|')]
        for m in STORY:
            offs = items(d, ms, m); dec = decode(d[m + offs[e]:m + offs[e + 1]]); t = tim_read(dec)
            line = strips_to_line(t['idx']); nl = prologue_idx(line, lines)
            ni = line_to_strips(nl)
            ok = put(m, e, tim_write(dec, t, ni))
            if m == STORY[0]: prev.append(('문구 %d' % e, to_png(line, t['clut']), to_png(nl, t['clut'])))
    # 제목
    for m in STORY:
        offs = items(d, ms, m); dec = decode(d[m + offs[1]:m + offs[2]]); t = tim_read(dec)
        idx = t['idx']; H, W = idx.shape; horiz = H == 180
        txt = T[('%06X' % m, 1, '제목')]
        src = np.hstack([idx[:60], idx[60:120], idx[120:]]) if horiz else idx
        box = ink_box(src)
        A = title_alpha(txt, src.shape, box, horiz)
        rgb, cov = title_rgb(A)
        ni = quant(rgb, cov, t['clut'])
        out = np.vstack([ni[:, :256], ni[:, 256:512], ni[:, 512:]]) if horiz else ni
        put(m, 1, tim_write(dec, t, out))
        prev.append(('제목 %06X %s' % (m, txt.replace('|', ' ')), to_png(src, t['clut'], 1), to_png(ni, t['clut'], 1)))
    # 엔딩
    for m in ENDING:
        offs = items(d, ms, m)
        for e in (1, 2, 3):
            key = ('%06X' % m, e, '엔딩')
            if key not in T: continue
            dec = decode(d[m + offs[e]:m + offs[e + 1]]); t = tim_read(dec)
            idx = t['idx']; H, W = idx.shape; box = ink_box(idx)
            A, px, nc = vertical_page(T[key], H, W, box)
            ni = ending_idx(A)
            put(m, e, tim_write(dec, t, ni))
            prev.append(('엔딩 %06X #%d (글자 %dpx · %d단)' % (m, e, px, nc), to_png(idx, t['clut']), to_png(ni, t['clut'])))
    if preview:
        os.makedirs(os.path.join(ROOT, 'work', 'review'), exist_ok=True)
        groups = {'문구': [p for p in prev if p[0].startswith('문구')], '제목': [p for p in prev if p[0].startswith('제목')],
                  '엔딩': [p for p in prev if p[0].startswith('엔딩')]}
        fnt = ImageFont.truetype(r'C:\Windows\Fonts\malgun.ttf', 16)
        for g, L in groups.items():
            colw = max(a.width for _, a, _ in L)
            H = sum(a.height + 26 for _, a, _ in L) + 40
            S = Image.new('RGB', (colw * 2 + 60, H), (24, 24, 30)); dr = ImageDraw.Draw(S)
            dr.text((20, 8), '원본', fill='white', font=fnt); dr.text((40 + colw, 8), '한글', fill='white', font=fnt); y = 34
            for lab, a, b in L:
                dr.text((20, y), lab, fill=(220, 220, 120), font=fnt); y += 20
                S.paste(a, (20, y)); S.paste(b, (40 + colw, y)); y += a.height + 6
            p = os.path.join(ROOT, 'work', 'review', 'ovl_%s.png' % g); S.save(p); log.append('미리보기 ' + p)
    if write:
        open(OUT, 'wb').write(bytes(new)); log.append('→ ' + OUT)
    return log


if __name__ == '__main__':
    for l in build(write='--write' in sys.argv, preview=True): print(l)
