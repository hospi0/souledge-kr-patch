# -*- coding: utf-8 -*-
"""타키 책 1·2페이지 번역을 시트(`번역분할/스토리_03.tsv`)에 넣는다.

★이 두 쪽은 실기에서 한글 출력이 확인된 판이다(2026-08-29). 시트로 옮겨
  번역 원천을 한 곳으로 모은다 — `tr_taki.py` 는 이제 안 쓴다.
표기: `|` = 줄바꿈, `{n}` = 제어코드(「제어코드」 열 대응표).
"""
import io, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, 'my files', '번역분할', '스토리_03.tsv')

TR = {
 '134': ('|　　　　　 　이　름：　타　키||||'
         '    {1}나이： ２２세・생년월일 불명|'
         '    {2}신장： １７０센티|'
         '    {3}체중： ５５킬로|'
         '    {4}혈액형： Ａ형|'
         '    {5}가족관계： 부모・형제 모두|'
         '    　　　　　병사 。 {6}스승・토키　|'
         '    {7}사용무기： 「렛키마루」|'
         '    {8}사용유파： 몽상발도류|{9}'),

 '135': ('|▼ 지금 말하는 {1}“요괴사냥꾼”{2}을|'
         ' 겸하는 {3}「 닌자 」{4} 。{5}   부모는 없고 、|'
         ' {6}철이 들 무렵까지  {7} 같은 닌자인|'
         ' 토키 손에 길러졌다 。{8}|'
         ' ‥전국시대에 {9} 밀정 이나 모략|'
         ' 등 특수 작전 의 전문가 인|'
         '  {10}「 닌자 」를 거느린 무장이 많았다|'
         ' 、{11} 그녀는 그런 의미의 닌자가|'
         ' 아니다 。{12}|'
         '▼ 예로부터 특정 영지나 본거지를|'
         ' 갖지않는{13}『 은둔 일족 』으로서|'
         ' 의{14} 「 닌자 」{15} 인 것이다 。|'),
}

if __name__ == '__main__':
    from build_se import enc, restore
    lines = io.open(P, encoding='utf-8').read().split('\n')
    head = lines[0].split('\t')
    out = [lines[0]]
    for ln in lines[1:]:
        if not ln.strip():
            continue
        c = ln.split('\t')
        r = dict(zip(head, c))
        kr = TR.get(r['번호'])
        if kr:
            n = len(enc(restore(kr, r['제어코드'])))
            slot = int(r['슬롯B'])
            if n > slot:
                raise SystemExit('★%s 슬롯 초과 %d > %d' % (r['번호'], n, slot))
            c[head.index('번역')] = kr
            print('%s  %d/%d B ✓' % (r['번호'], n, slot))
        out.append('\t'.join(c))
    io.open(P, 'w', encoding='utf-8').write('\n'.join(out))
    print('-> %s' % P)
