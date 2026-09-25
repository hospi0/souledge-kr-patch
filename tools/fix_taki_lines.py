# -*- coding: utf-8 -*-
"""타키 책의 폭 초과 44줄을 줄인다 (줄 구조는 그대로).

  python tools/fix_taki_lines.py [--write]

⛔낱말을 다른 줄로 옮기지 않는다 — 라벨·문단 구조가 깨진다(2026-08-30 실기).
   그 줄 «안»에서만 군더더기를 덜어낸다.
★검산: ①폭 248px 이하 ②`{n}` 제어코드가 하나도 안 빠졌는지
"""
import io, os, re, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_se import rows_of, SPLIT
from glyph_width import px

LIM = 248

FIX = {
 ('136', 6):  '세상의 {8}사악함을 물리치{9}려、{10}요괴',
 ('136', 10): '집념이{16}나라 안에 가득 넘쳐、사람들',
 ('137', 2):  '전통에 얽매이지 않는 방식」으로',
 ('137', 6):  '▼ 그중 애도 {8}「렛키마루」{9}는、그녀',
 ('137', 10): '{15}이 일어나기 시작한다。{16}그것은 남만',
 ('137', 11): '에서 {17}「마검의 소문」{18}이 전해진 무렵',
 ('138', 2):  '이 전란으로 약해지고 있다‥。',
 ('139', 2):  '{4}E{5}▼ 놀랍게도、{6}잡졸 요괴는{7}곧 소멸',
 ('139', 4):  '동요없는 그녀도、{9}이번엔 놀랐다。',
 ('144', 5):  '{7}{8}▼ 죽은 주인 벨치의 유지를 이어、',
 ('146', 7):  '{4}▼ 세토내해 해적 무리（모리 수군）',
 ('146', 8):  '무라카미 씨의 본성{5}・{6}노시마성。',
 ('147', 2):  '소문난 무사를 쫓아、{6}이 성에 왔다。',
 ('149', 1):  '▼ 타키는 미쓰루기를 꺾고、{1}영도를',
 ('151', 1):  '▼ 뗏목으로 강을 내려간다。{1}주위가',
 ('151', 2):  '{2}깎아지른 절벽에 둘러싸여、안개에',
 ('151', 4):  '울리는 남자의 목소리를 들었다。',
 ('151', 11): '{10}「미안하나{11}사냥감이 되어{12}줘야겠다。」',
 ('153', 5):  '강에 몸을 던져、{6}자취를 감췄다。',
 ('154', 6):  '{4}▼ 세계의 맹자들이 모인다는 소문의',
 ('154', 7):  '{5}비밀투기장{6}。{7}싸움의 승자에게는',
 ('157', 6):  '{4}▼{5}대장장이 신 헤파이스토스{6}가 몸소',
 ('157', 8):  '{7}그는 만물을 만들어낼 수 있는',
 ('157', 10): '{8}▼ 소문엔 숲의 샘에서 신탁을 받은',
 ('157', 11): '소녀가、{9}이 신전에서{10}성스런 무구{11}를',
 ('158', 1):  '{2}무대 중앙에 하늘을 우러르며 {3}기도',
 ('158', 3):  '{5}▼ 소녀 몰래 뒤에서 다가가는',
 ('158', 4):  '타키。{6}하지만{7}소녀는 이미 모든 것을',
 ('159', 5):  '{8}{9}▼ 헤파이스토스 신의 신탁을',
 ('159', 8):  '{11}재앙을 막고E、{12}그{13}B사검을 {14}파괴E하기',
 ('162', 3):  '을 뽐내는 오스트라인스부르크 성',
 ('163', 5):  '{7}{8}▼ 아버지의 원수를 갚고자、{9}무적의검',
 ('164', 11): '{1}낙성 직전 무기고에서 뜻밖에도',
 ('165', 9):  '대형 수직굴이나 수몰 함정{7} 등、{8}침입',
 ('167', 7):  '{13}패하여{14}강으로 도망친다。{15}그 후에도',
 ('169', 10): '두려워해{9}가까이 가는 자가 없다。',
 ('170', 12): '{22}남자는 갑자기{23}타키에게 덤볐다。',
 ('173', 6):  '{4}▼ 타키는{5}소울엣지가 있을 것으로',
 ('173', 9):  '{7}▼ 이곳은{8}신대륙 앞바다에서 소식을',
 ('175', 9):  '신대륙 앞바다에서{13}행방불명{14}됐다。',
 ('177', 5):  '아니다。{8}정성껏 만든 갑옷도、',
 ('178', 4):  '하지만 무력이 약해졌어도、{8}어차피',
 ('178', 8):  '{14}한마디{15}내뱉을 틈도 없이 소멸했다。',
 ('179', 3):  '{5}갓난아기{6}일 뿐이다。{7}새 무구로서',
}

CODE = re.compile(r'\{(\d+)\}')

if __name__ == '__main__':
    write = '--write' in sys.argv
    per_file, used, bad = {}, set(), []
    for dirp in SPLIT:
        if not os.path.isdir(dirp):
            continue
        for fn in sorted(os.listdir(dirp)):
            if not fn.endswith('.tsv'):
                continue
            path = os.path.join(dirp, fn)
            lines = io.open(path, encoding='utf-8').read().split('\n')
            head = lines[0].split('\t')
            if '번역' not in head or '캐릭터' not in head:
                continue
            ti, ci = head.index('번역'), head.index('캐릭터')
            out, touched = [lines[0]], False
            for ln in lines[1:]:
                if not ln.strip():
                    continue
                c = ln.split('\t')
                c += [''] * (len(head) - len(c))
                if c[ci] == '타키' and c[ti].strip():
                    parts = c[ti].split('|')
                    for k in range(len(parts)):
                        key = (c[0], k)
                        if key in FIX:
                            old, new = parts[k], FIX[key]
                            a, b = CODE.findall(old), CODE.findall(new)
                            if a != b:
                                bad.append('#%s L%d 제어코드 %s -> %s' % (c[0], k, a, b))
                            if px(new) > LIM:
                                bad.append('#%s L%d %dpx %s' % (c[0], k, px(new), new))
                            parts[k] = new
                            used.add(key)
                            touched = True
                    c[ti] = '|'.join(parts)
                out.append('\t'.join(c))
            if touched:
                per_file[path] = '\n'.join(out)
    miss = set(FIX) - used
    print('고친 줄 %d개 / 못 찾은 항목 %d개 / 문제 %d건'
          % (len(used), len(miss), len(bad)))
    for m in sorted(miss):
        print('   ★못 찾음 %s' % (m,))
    for b in bad:
        print('   ★' + b)
    if write and not bad and not miss:
        bak = os.path.join(ROOT, 'work', 'tsv_backup_taki')
        os.makedirs(bak, exist_ok=True)
        for p, t in per_file.items():
            shutil.copy2(p, os.path.join(bak, os.path.basename(p)))
            io.open(p, 'w', encoding='utf-8').write(t)
        print('-> 적용 완료 (백업 %s)' % bak)
    elif not write:
        print('\n[미리보기] 적용은 --write')
