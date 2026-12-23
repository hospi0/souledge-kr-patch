# -*- coding: utf-8 -*-
"""Soul Edge (PS1) 텍스트 코덱 — 해제/압축.

## 형식 (2026-08-29 확정)
```
플래그 1B  →  토큰 최대 7개 (LSB 부터, 맨 위 1 = 센티널) · ★플래그 0 = 스트림 끝(반드시 넣을 것)
  비트 1 : 리터럴 1B
  비트 0 : 매치 u16 BE   길이 = v>>11 (5비트)   거리 = v & 0x7FF (11비트)
           ★★길이 필드 0 은 «32», 거리 필드 0 은 «2048» 이다.
             (5비트로 32를, 11비트로 2048을 못 적으므로 0 으로 적는다)
             원본이 쓰는 길이는 3~32, 거리는 1~2048.
```

⛔거리 0 을 «0x20 으로 때우면» 안 된다. 1,246 B 가 틀린 값이 되고,
  그대로 재압축하면 실기에서 전 페이지 빈칸 + 크래시다(2026-08-29, 여기서 하루를 태웠다).
  지문 = 본문 한가운데 「彼女は␣␣␣もの様に」처럼 «공백 3칸» 이 끼어든다(「いつ」여야 한다).

⛔길이 0 을 «제어 토큰/종단자» 로 보면 안 된다.
  그렇게 보면 해제 결과가 29,312 B 대신 18,848 B 로 나오고
  «시작보다 앞을 참조하는 매치» 39 개가 생기며(공백으로 때우게 된다)
  텍스트다움이 99.9% → 88.3% 로 떨어진다.
  그 상태로 재압축해 실기에 넣으면 **전 페이지 빈칸 + 크래시**다(2026-08-29 실기).

  지문 = 페이지 끝마다 값이 «32씩 증가»하는 토큰 무리(0x2F4,0x314,0x334…).
        이건 길이 상한 32 로 긴 구간을 이어 복사할 때 나오는 모양이다.
"""
import io, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAXLEN, MAXDIST = 32, 2048
MINLEN = 2


def decode(src, limit=1 << 22):
    """게임 루틴 0x800982F0 과 똑같이 푼다: 플래그를 1 까지 밀고, 플래그 0 = 끝.
    ★★끝 표시(플래그 0)가 없으면 게임은 «다음 항목까지» 계속 푼다(2026-12-23 미츠루기 vs 리룽 멈춤)."""
    return decode_n(src, limit)[0]


def decode_n(src, limit=1 << 22):
    """(푼 바이트, 읽은 바이트 수, 끝 표시를 만났는가)"""
    out = bytearray(); i, n = 0, len(src)
    while i < n and len(out) < limit:
        fl = src[i]; i += 1
        if fl == 0:
            return bytes(out), i, True
        while fl > 1:
            if fl & 1:
                if i >= n: return bytes(out), i, False
                out.append(src[i]); i += 1
            else:
                if i + 1 >= n: return bytes(out), i, False
                v = (src[i] << 8) | src[i + 1]; i += 2
                ln, dist = v >> 11 or 32, v & 0x7FF or 2048
                for _ in range(ln):
                    out.append(out[-dist] if dist <= len(out) else 0x20)
            fl >>= 1
    return bytes(out), i, False


def _val(ln, dist):
    """길이 32·거리 2048 은 필드에 0 으로 적는다(5비트·11비트에 안 들어간다)."""
    return ((0 if ln == 32 else ln) << 11) | (0 if dist == 2048 else dist)


def tokenize(data):
    """가장 짧은 토큰 열(동적 계획). 게임의 복사는 1바이트씩이라 겹치는 매치도 아무 거리나 된다."""
    data = bytes(data); n = len(data); best = [(0, 0)] * n; heads = {}
    for i in range(n - 1):
        k = data[i:i + 2]; L = heads.setdefault(k, []); bl = bd = 0; lim = min(MAXLEN, n - i)
        for j in reversed(L):
            if i - j > MAXDIST: break
            if bl and (bl >= lim or data[j + bl] != data[i + bl]): continue
            l = 2
            while l < lim and data[j + l] == data[i + l]: l += 1
            if l > bl:
                bl, bd = l, i - j
                if l == lim: break
        best[i] = (bl, bd); L.append(i)
        if len(L) > 4096: del L[:2048]
    cost = [0] * (n + 1); ch = [1] * n              # 단위 1/7 바이트: 리터럴 8 · 매치 15
    for i in range(n - 1, -1, -1):
        c = cost[i + 1] + 8; w = 1
        for l in range(2, best[i][0] + 1):
            v = cost[i + l] + 15
            if v <= c: c, w = v, l
        cost[i] = c; ch[i] = w
    toks, i = [], 0
    while i < n:
        l = ch[i]
        toks.append((1, data[i], 1) if l == 1 else (0, _val(l, best[i][1]), l)); i += l
    return toks


def pack(toks):
    """플래그 = 토큰 비트 + 바로 위 센티널 1. 마지막에 «끝 표시» 0 하나."""
    out = bytearray()
    for a in range(0, len(toks), 7):
        grp = toks[a:a + 7]; fl = 1 << len(grp)
        for k, t in enumerate(grp):
            if t[0]: fl |= 1 << k
        out.append(fl)
        for t in grp:
            if t[0]: out.append(t[1])
            else: out += bytes(((t[1] >> 8) & 0xFF, t[1] & 0xFF))
    return bytes(out) + b'\0'


def size_of(toks):
    return sum(1 if t[0] else 2 for t in toks) + (len(toks) + 6) // 7 + 1


def encode(data):
    return pack(tokenize(data))


def fit_exact(data, size):
    """size 바이트 칸에 맞춘 결과(끝 표시 포함, 남는 자리는 끝 표시 «뒤»라 0 으로 채워도 안 읽힌다)."""
    p = encode(data)
    if len(p) > size:
        return None, '원본보다 크다 (%d > %d)' % (len(p), size)
    assert decode_n(p) == (bytes(data), len(p), True)
    return p.ljust(size, b'\0'), None


if __name__ == '__main__':
    d = open(os.path.join(ROOT, 'work', 'iso', 'SOUL.BNS'), 'rb').read()
    A, B = 0xF8D80, 0xFBF34
    src = d[A:B]
    out = decode(src)
    re = encode(out)
    print('항목 %d B -> 해제 %d B' % (len(src), len(out)))
    print('재압축 %d B  내용 %s' % (len(re), '일치 ✓' if decode(re) == out else '★불일치'))
    p, err = fit_exact(out, len(src))
    print('정확맞춤 %s' % ('%d B ✓  내용 %s' % (len(p), '일치 ✓' if decode(p) == out else '★불일치')
                        if p else '실패 — %s' % err))
