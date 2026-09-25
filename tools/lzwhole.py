# -*- coding: utf-8 -*-
"""멤버 전체를 «한 스트림»으로 푼다.

근거: 매치 오프셋(0x9bb·0xa1c)이 그 시점 출력 길이(수십~수백 B)보다 훨씬 크다.
     ⇒ 항목마다 따로 푸는 게 아니라 앞에서부터 쭉 이어져 온 것이다.
     ⇒ 항목표의 값은 «해제 후» 위치일 가능성.

확정된 규칙: 플래그 LSB 우선 · 비트1=리터럴 · 매치=BE u16 (상위4=len-2, 하위12=offset)
"""
import io, os, sys, itertools

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def dec(src, *, addlen=2, mode='back', limit=1 << 20):
    out = bytearray()
    i, n = 0, len(src)
    while i < n and len(out) < limit:
        fl = src[i]; i += 1
        for k in range(8):
            if i >= n or len(out) >= limit:
                break
            if (fl >> k) & 1:
                out.append(src[i]); i += 1
            else:
                if i + 1 >= n:
                    return bytes(out)
                v = (src[i] << 8) | src[i + 1]; i += 2
                ln = (v >> 12) + addlen
                off = v & 0xFFF
                if mode == 'back':
                    if off == 0 or off > len(out):
                        out.extend(b'\x20' * ln)
                        continue
                    for _ in range(ln):
                        out.append(out[-off])
                else:
                    if off >= len(out):
                        out.extend(b'\x20' * ln)
                        continue
                    for _ in range(ln):
                        out.append(out[off]); off += 1
    return bytes(out)


if __name__ == '__main__':
    d = open(os.path.join(ROOT, 'work', 'iso', 'SOUL.BNS'), 'rb').read()
    M = 0xF4000
    keys = []
    r = open(os.path.join(ROOT, 'work', 'ram_3.bin'), 'rb').read()
    for w in ('生年月日不明', 'センチ', '天賦古砕流', '妖怪ハンター', '氏名'):
        j = r.find(w.encode('cp932'))
        if j > 0:
            keys.append((w, r[j:j + 12]))
    out = []
    for start, tag in ((M + 0x54, '데이터 시작'), (M, '멤버 머리'), (M + 0x4D80, '항목2')):
        blob = d[start:start + 0x20000]
        for addlen, mode in itertools.product((2, 3), ('back', 'idx')):
            o = dec(blob, addlen=addlen, mode=mode, limit=0x20000)
            hit = [w for w, k in keys if k in o]
            out.append('%s(0x%X) len+%d %-4s -> %7dB  적중 %s'
                       % (tag, start, addlen, mode, len(o), hit if hit else '-'))
            if hit:
                j = o.find(keys[0][1])
                out.append('   ' + o[max(0, j - 60):j + 160].decode('cp932', 'replace')
                           .replace('\n', ' | '))
    io.open(os.path.join(ROOT, 'work', 'lzwhole.txt'), 'w', encoding='utf-8').write('\n'.join(out))
    print('\n'.join(out[:14]))
