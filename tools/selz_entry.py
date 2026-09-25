# -*- coding: utf-8 -*-
"""Soul Edge (PS1) 텍스트 코덱 — 해제/압축.

## 형식 (2026-08-29 확정)
```
플래그 1B  →  «7개» 토큰 (bit7 미사용, LSB 부터)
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
MINLEN = 3          # ★원본은 «길이 2 매치를 한 번도 쓰지 않는다»(토큰 통계).


def decode(src, limit=1 << 22):
    out = bytearray()
    i, n = 0, len(src)
    while i < n and len(out) < limit:
        fl = src[i]; i += 1
        for _ in range(7):
            if i >= n or len(out) >= limit:
                break
            if fl & 1:
                out.append(src[i]); i += 1
            else:
                if i + 1 >= n:
                    return bytes(out)
                v = (src[i] << 8) | src[i + 1]; i += 2
                ln, dist = v >> 11, v & 0x7FF
                if ln == 0:
                    ln = 32                      # ★5비트로 못 적는 32
                if dist == 0:
                    dist = 2048                  # ★11비트로 못 적는 2048
                for _ in range(ln):
                    out.append(out[-dist] if 0 < dist <= len(out) else 0x20)
            fl >>= 1
    return bytes(out)


# ★★겹치는 매치(거리 < 길이)는 원본이 «거리 0·1·2·4·8» 에서만 쓴다.
#   그 밖의 겹침(29·31 등)을 내면 게임의 복사 루틴이 다르게 읽는다(재압축 전멸의 유력 원인).
OVERLAP_OK = (1, 2, 4, 8)


def _match(data, pos):
    best_l, best_d = 0, 0
    lo = max(0, pos - MAXDIST)
    limit = min(MAXLEN, len(data) - pos)
    if limit < MINLEN:
        return 0, 0
    for start in range(pos - 1, lo - 1, -1):
        d = pos - start
        l = 0
        while l < limit and data[start + l % d] == data[pos + l]:
            l += 1
        if l > d and d not in OVERLAP_OK:
            l = d                      # 겹치지 않는 데까지만 쓴다
        if l > best_l:
            best_l, best_d = l, d
            if l == limit:
                break
    return (best_l, best_d) if best_l >= MINLEN else (0, 0)


def _val(ln, dist):
    """길이 32·거리 2048 은 필드에 0 으로 적는다(5비트·11비트에 안 들어간다)."""
    return ((0 if ln == 32 else ln) << 11) | (0 if dist == 2048 else dist)


def tokenize(data, lazy=True):
    """토큰 목록 (kind, 값, 출력길이). kind 1=리터럴, 0=매치.

    lazy: 다음 자리의 매치가 «더 길면» 지금은 리터럴로 흘린다.
          (탐욕만 쓰면 번역문이 원본 크기를 넘는 경우가 생긴다)
    """
    toks, pos, n = [], 0, len(data)
    nxt = _match(data, 0) if n else (0, 0)
    while pos < n:
        l, dist = nxt
        nxt = _match(data, pos + 1) if pos + 1 < n else (0, 0)
        if l >= MINLEN and not (lazy and nxt[0] > l):
            toks.append((0, _val(l, dist), l))
            pos += l
            nxt = _match(data, pos) if pos < n else (0, 0)
        else:
            toks.append((1, data[pos], 1))
            pos += 1
    return toks


def pack(toks):
    out = bytearray()
    for a in range(0, len(toks), 7):
        grp = toks[a:a + 7]
        # ★★비트7 = 센티널. 반드시 1 이어야 한다.
        #   게임은 `flag >>= 1` 을 돌리다 flag==1 이 되면 다음 플래그를 읽는다.
        #   비트7이 0 이면 «7개가 아니라 더 적게» 읽어 스트림 전체가 어긋난다
        #   → 전 페이지 빈칸 + 크래시(2026-08-29, 이걸로 재압축 빌드를 다섯 번 태웠다).
        #   원본 플래그 1206개 중 1204개가 비트7=1 인 게 그 증거다.
        fl = 0x80
        for k, t in enumerate(grp):
            if t[0]:
                fl |= 1 << k
        out.append(fl)
        for t in grp:
            if t[0]:
                out.append(t[1])
            else:
                out.append((t[1] >> 8) & 0xFF); out.append(t[1] & 0xFF)
    return bytes(out)


def size_of(toks):
    return sum(1 if t[0] else 2 for t in toks) + (len(toks) + 6) // 7


def encode(data):
    """lazy 와 greedy 를 둘 다 시도해 «작은 쪽»을 쓴다.
    (한글 본문은 일본어보다 반복이 적어 1% 가 아쉬울 때가 있다)"""
    a = pack(tokenize(data, lazy=True))
    b = pack(tokenize(data, lazy=False))
    return a if len(a) <= len(b) else b


def fit_exact(data, size):
    """압축 결과를 «정확히 size 바이트»로. 매치를 리터럴로 되돌려 맞춘다.
    ★남는 자리를 0 으로 채우면 게임이 그걸 토큰으로 읽는다 — 정확히 맞춰야 한다.

    크기 = Σ(리터럴1·매치2) + ceil(토큰수/7).
    길이 L 매치 하나를 리터럴로 되돌리면  Σ += L-2,  토큰수 += L-1.
    """
    toks = tokenize(data)
    S = sum(1 if t[0] else 2 for t in toks)
    N = len(toks)
    cur = S + (N + 6) // 7
    if cur > size:
        return None, '원본보다 크다 (%d > %d)' % (cur, size)
    if cur == size:
        return pack(toks), None

    have = {}
    for i, t in enumerate(toks):
        if t[0] == 0:
            have.setdefault(t[2], []).append(i)
    n3, n4 = len(have.get(3, [])), len(have.get(4, []))
    plan = None
    for a in range(0, n3 + 1):
        for b in range(0, min(n4, 8) + 1):
            if S + a + b * 2 + (N + a * 2 + b * 3 + 6) // 7 == size:
                plan = (a, b); break
        if plan:
            break
    if plan is None:
        return None, '길이3 %d개·길이4 %d개로는 %d B 를 못 맞춘다 (지금 %d)' % (n3, n4, size, cur)

    kill = set(have.get(3, [])[:plan[0]]) | set(have.get(4, [])[:plan[1]])
    new, pos = [], 0
    for i, t in enumerate(toks):
        if i in kill:
            new += [(1, data[pos + k], 1) for k in range(t[2])]
        else:
            new.append(t)
        pos += t[2]
    out = pack(new)
    return (out, None) if len(out) == size else (None, '계산 %d != 실제 %d' % (size, len(out)))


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
