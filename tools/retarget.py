# -*- coding: utf-8 -*-
"""★재압축하지 않고 번역문을 넣는다 — «토큰 구조 완전 보존, 값만 교체».

## 왜 이래야 하나 (2026-08-29 실기로 확정)
재압축은 **원문 그대로 재압축해도** 전 페이지 빈칸 + 크래시다.
해제 결과가 29,312 B 전부 원본과 동일하고 항목 크기도 같은데도 깨진다
⇒ 게임은 «압축 스트림의 바이트 배치» 자체에 의존한다. 재압축은 영구히 금지.

## 대신 되는 것
토큰 하나하나의 «자리와 크기»만 지키면 «값»은 바꿔도 된다.
  리터럴(1B)  : 그 바이트 값을 아무거나
  매치(2B)    : 길이는 그대로(출력 위치가 밀리면 안 되니까), **거리는 자유**
⇒ 매치는 「그 L바이트가 앞쪽 2047 B 안에 있기만 하면」 어디든 조준할 수 있다.
   플래그 바이트·토큰 개수·항목 크기가 원본과 «완전히» 같다.

## 한계
매치의 L바이트가 앞에 없으면 그 자리는 못 만든다 → 번역문을 조금 고쳐 쓰면 된다.
"""
import io, os, struct, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAXDIST = 2047


def parse(src):
    """원본 스트림의 토큰 목록: (종류, 입력위치, 출력위치, 길이)"""
    toks, out_len = [], 0
    i, n = 0, len(src)
    while i < n:
        fl = src[i]; i += 1
        for _ in range(7):
            if i >= n:
                break
            if fl & 1:
                toks.append(('L', i, out_len, 1)); out_len += 1; i += 1
            else:
                if i + 1 >= n:
                    break
                v = (src[i] << 8) | src[i + 1]
                ln = v >> 11 or 32
                toks.append(('M', i, out_len, ln)); out_len += ln; i += 2
            fl >>= 1
    return toks, out_len


def retarget(src, target):
    """원본 스트림 src 의 토큰 값만 바꿔 target 을 만들어 낸다."""
    toks, n = parse(src)
    if len(target) != n:
        raise SystemExit('★출력 길이가 다르다: %d != %d' % (len(target), n))
    out = bytearray(src)
    fail = []
    for kind, ip, op, ln in toks:
        if kind == 'L':
            out[ip] = target[op]
            continue
        want = target[op:op + ln]
        lo = max(1, op - MAXDIST) if op > MAXDIST else 1
        d = None
        # 가까운 거리부터 (원본도 가까운 쪽을 쓴다)
        for dist in range(1, min(MAXDIST, op) + 1):
            s = op - dist
            ok = True
            for k in range(ln):
                if target[s + k % dist] != want[k]:
                    ok = False; break
            if ok:
                d = dist; break
        if d is None:
            fail.append((op, ln, bytes(want)))
            continue
        v = ((0 if ln == 32 else ln) << 11) | d
        out[ip] = (v >> 8) & 0xFF
        out[ip + 1] = v & 0xFF
    return bytes(out), fail


def verify(src, expect):
    """되읽기: 바꾼 스트림이 정말 expect 를 내는가.

    ⛔디코더를 여기 «다시 적지 말 것». 예전에 그렇게 했다가 거리0=2048 보정이 빠져
      멀쩡한 빌드를 「검증 실패」로 떨어뜨렸다(2026-08-30).
      코덱은 `selz_entry.decode` 한 곳에만 둔다.
    """
    from selz_entry import decode
    return decode(src, limit=len(expect) + 64) == expect
