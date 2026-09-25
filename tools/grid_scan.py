# -*- coding: utf-8 -*-
"""«24 B 고정 격자» 칸을 구조로 전부 뽑는다 (이름 스캔이 놓친 것까지).

  python tools/grid_scan.py

★이름 스캔은 「是藤」처럼 «일본어 2자»인 무기명을 걸러버렸다(임계값 3자).
  격자는 구조가 뚜렷하다 — 24 B 텍스트 뒤에 `00 00 00 00` 이 온다.
  원본은 남는 칸을 `＿`(0x8151)로 채워 놓는다.
"""
import io, os, sys, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ISO = os.path.join(ROOT, 'work', 'iso')
LO, HI = 0x8140, 0x9872


def ok_field(b):
    """24 B 가 «전부 2바이트 유효 코드» 인가"""
    if len(b) != 24:
        return False
    for i in range(0, 24, 2):
        c = (b[i] << 8) | b[i + 1]
        if not (LO <= c <= HI):
            return False
    return True


if __name__ == '__main__':
    d = open(os.path.join(ISO, 'SLPS_005.55'), 'rb').read()
    hits = []
    i = 0x8E000
    while i < 0x93000:
        f = d[i:i + 24]
        if ok_field(f) and d[i + 24:i + 28] == b'\x00\x00\x00\x00':
            hits.append((i, f))
            i += 24
        else:
            i += 1
    print('24 B 격자 칸 %d개' % len(hits))
    st = collections.Counter(hits[k + 1][0] - hits[k][0] for k in range(len(hits) - 1))
    print('간격 분포:', st.most_common(6))

    lines = ['\t'.join(['파일', '오프셋', '바이트', '원문', '번역'])]
    for off, f in hits:
        t = f.decode('cp932', 'replace')
        lines.append('\t'.join(['SLPS_005.55', '0x%X' % off, '24', t, '']))
    out = os.path.join(ROOT, 'my files', '추출', '04_격자.tsv')
    io.open(out, 'w', encoding='utf-8').write('\n'.join(lines))
    print('-> %s' % out)
    print()
    print('앞 8개 / 뒤 8개:')
    for off, f in hits[:8] + hits[-8:]:
        print('   0x%-8X %s' % (off, f.decode('cp932', 'replace')))
