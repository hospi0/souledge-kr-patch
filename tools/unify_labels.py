# -*- coding: utf-8 -*-
"""캐릭터 프로필의 «라벨»을 통일하고, 중복된 이름 줄을 지운다.

  python tools/unify_labels.py [--write]

원문은 캐릭터마다 「氏名」「氏　名」이 섞여 있고 내가 그걸 그대로 옮겨
「이름／성명／씨명」 셋으로 갈렸다. 같은 칸이면 같은 말이어야 한다.

일본판은 한자 이름 밑에 «후리가나»로 읽는 법을 한 번 더 적는다.
한글에는 그게 필요 없으니 «두 번째 이름 줄»은 지운다 — 제어코드는 남긴다.
"""
import io, os, re, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_se import SPLIT

# 라벨: 갈린 표기 -> 다수형. 2글자끼리는 «원문 자간»을 그대로 둔다.
PAIR = {'성명': '이름', '씨명': '이름', '연령': '나이'}
WORD = [('몸무게', '체중'), ('가족관계', '가족구성'),
        ('사용무기', '휴대무기')]

LAB = re.compile(r'^([\s　]*(?:\{\d+\}[\s　]*)*)'
                 r'([가-힣](?:[\s　]?[가-힣])*)'      # ★한 글자 라벨(「키」)도 잡는다
                 r'([\s　]*[：:])')

# 단위 표기도 갈려 있었다(센티 7 / ｃｍ 2 / 센치 1, 킬로 7 / ｋｇ 1).
# 다수형이자 원문(センチ・キロ)에 맞는 한글 표기로 통일한다.
# ⛔전각 소문자(ｃｍ·ｋｇ)는 원문이 한 번도 안 써서 BIOS 에 실재하는지 확인이 안 된다.
UNIT = [(re.compile(r'(?<=[0-9０-９])[ 　]*(?:ｃｍ|cm)'), '센티'),
        (re.compile(r'(?<=[0-9０-９])[ 　]*(?:ｋｇ|kg)'), '킬로'),
        (re.compile(r'센치'), '센티'),
        (re.compile(r'킬로그램'), '킬로')]

# 후리가나(읽는 법)라서 지울 «두 번째 이름 줄» — (레코드번호, 줄)
DROP = {('1', 2), ('67', 2), ('202', 2), ('519', 2)}


def fix_label(line):
    m = LAB.match(line)
    if not m:
        return line
    head, raw, tail = m.group(1), m.group(2), m.group(3)
    key = re.sub(r'[\s　]', '', raw)
    rest = line[m.end():]
    if key in PAIR:
        tgt = PAIR[key]
        sp = '　' if re.search(r'[\s　]', raw) else ''
        return head + sp.join(tgt) + tail + rest
    for a, b in WORD:
        if key == a:
            return head + b + tail + rest
    if key == '키':
        return head + '신장' + tail + rest
    return line


def drop_name(line):
    """이름 줄 지우기 — 제어코드와 줄머리는 남기고 글자만 없앤다"""
    m = re.match(r'^([\s　]*(?:\{\d+\})*)', line)
    return m.group(1)


if __name__ == '__main__':
    write = '--write' in sys.argv
    files, nlab, ndrop, nunit = {}, [], [], []
    for dirp in SPLIT:
        if not os.path.isdir(dirp):
            continue
        for fn in sorted(os.listdir(dirp)):
            if not fn.endswith('.tsv'):
                continue
            path = os.path.join(dirp, fn)
            lines = io.open(path, encoding='utf-8').read().split('\n')
            head = lines[0].split('\t')
            if '번역' not in head:
                continue
            ti, ki = head.index('번역'), head.index('종류')
            out, touched = [lines[0]], False
            for ln in lines[1:]:
                if not ln.strip():
                    continue
                c = (ln.split('\t') + [''] * len(head))[:len(head)]
                if c[ki] in ('책', '진행메시지') and c[ti].strip():
                    for pat, rep in UNIT:
                        q = pat.sub(rep, c[ti])
                        if q != c[ti]:
                            nunit.append('#%s  %s' % (c[0], rep))
                            c[ti] = q
                            touched = True
                if c[ki] == '책' and c[ti].strip():
                    seg = c[ti].split('|')
                    for i, s in enumerate(seg):
                        if (c[0], i) in DROP:
                            q = drop_name(s)
                            if q != s:
                                ndrop.append('#%s L%d  %s' % (c[0], i, s.strip()))
                                seg[i] = q
                            continue
                        q = fix_label(s)
                        if q != s:
                            nlab.append('#%s L%d  %s  ->  %s'
                                        % (c[0], i, s.strip()[:24], q.strip()[:24]))
                            seg[i] = q
                    q = '|'.join(seg)
                    if q != c[ti]:
                        c[ti] = q
                        touched = True
                out.append('\t'.join(c))
            if touched:
                files[path] = '\n'.join(out)
    # 앞 폴더/뒤 폴더 양쪽에 같은 행이 있어 중복 보고가 난다 — 눈으로 볼 땐 정리
    print('라벨 통일 %d줄' % len(nlab))
    for s in sorted(set(nlab), key=lambda x: int(x[1:].split()[0])):
        print('   ' + s)
    print('\n단위 통일 %d곳 : %s' % (len(nunit), ', '.join(sorted(set(nunit)))))
    print('\n중복 이름 줄 삭제 %d줄' % len(ndrop))
    for s in sorted(set(ndrop)):
        print('   ' + s)
    if write:
        bak = os.path.join(ROOT, 'work', 'tsv_backup_label')
        os.makedirs(bak, exist_ok=True)
        for p, t in files.items():
            shutil.copy2(p, os.path.join(bak, os.path.basename(p)))
            io.open(p, 'w', encoding='utf-8').write(t)
        print('\n-> 적용 완료 (백업 %s)' % bak)
    else:
        print('\n[미리보기] 적용은 --write')
