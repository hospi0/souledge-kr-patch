# -*- coding: utf-8 -*-
"""번역이 «원본보다 줄이 늘어난» 레코드를 줄 안에서 줄인다.

  python tools/shrink.py [--write]

★폭(259px)을 넘긴 줄은 잘리지 않고 «자동 줄바꿈»된다.
  그래서 번역 레코드의 «줄바꿈 뒤 줄 수»가 원본보다 많아지면
  페이지 맨 밑 글자가 묻힌다(사용자 실기 지적, 2026-08-30).

⛔낱말을 «다른 줄»로 옮기지 않는다 — 라벨 구조가 깨진다(「청람」이 유파 줄에 붙은 사고).
⛔줄 «앞» 공백은 조판이라 손대지 않는다.
⛔문장 «중간»의 문장부호는 지우지 않는다. 지우는 건 «부호 뒤 공백»뿐 —
  전각 부호는 이미 제 안에 여백이 있어 뒤 공백이 없어도 붙어 보이지 않는다.
"""
import io, os, re, math, shutil, sys, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_se import SPLIT
from glyph_width import px

PH = re.compile(r'\{\d+\}')
LEAD = re.compile(r'^((?:\{\d+\})*[ 　]*)(.*)$', re.S)
LIMIT = 259

# 위에서부터 차례로 적용한다. 앞쪽일수록 안전(눈에 안 띄는 여백)
STEPS = [
    (re.compile(r'([。、！？」』）])[ 　]+'), r'\1'),   # 전각 부호 «뒤» 공백
    (re.compile(r'[ 　]+([。、！？」』）])'), r'\1'),   # 전각 부호 «앞» 공백
    (re.compile(r'([「『（])[ 　]+'), r'\1'),          # 여는 괄호 뒤
    (re.compile(r'[ 　]+([「『（])'), r' \1'),         # 여는 괄호 앞은 한 칸만
    (re.compile(r'  +'), ' '),                         # 겹 반각공백
    (re.compile(r'　　+'), '　'),                       # 겹 전각공백
    (re.compile(r'　'), ' '),                          # 본문 전각공백 -> 반각
]


def rlines(text):
    return sum(max(1, math.ceil(px(l) / LIMIT)) for l in PH.sub('', text).split('|'))


def shrink_line(s, step):
    """줄머리(제어코드+들여쓰기)는 건드리지 않고 본문만"""
    m = LEAD.match(s)
    head, body = m.group(1), m.group(2)
    pat, rep = STEPS[step]
    return head + pat.sub(rep, body)


def shrink_row(src, dst):
    """모든 줄이 259px 안에 들 때까지 «줄마다» 단계적으로 줄인다.

    자동 줄바꿈이 0이면 렌더 줄 수 = 원본 줄 수라 페이지가 절대 안 넘친다.
    """
    lines = dst.split('|')
    for i, ln in enumerate(lines):
        for step in range(len(STEPS)):
            if px(PH.sub('', lines[i])) <= LIMIT:
                break
            lines[i] = shrink_line(lines[i], step)
    out = '|'.join(lines)
    over = sum(1 for l in PH.sub('', out).split('|') if px(l) > LIMIT)
    return out, over, 0


if __name__ == '__main__':
    write = '--write' in sys.argv
    files, fixed, left = {}, 0, []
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
            ti, oi, ki = head.index('번역'), head.index('원문'), head.index('종류')
            ci = head.index('캐릭터') if '캐릭터' in head else None
            out, touched = [lines[0]], False
            for ln in lines[1:]:
                if not ln.strip():
                    continue
                c = (ln.split('\t') + [''] * len(head))[:len(head)]
                if c[ki] == '책' and c[ti].strip():
                    was = sum(1 for l in PH.sub('', c[ti]).split('|')
                              if px(l) > LIMIT)
                    if was:
                        q, over, _ = shrink_row(c[oi], c[ti])
                        if q != c[ti]:
                            c[ti] = q
                            touched = True
                        fixed += was - over
                        if over:
                            left.append((over, fn, c[0],
                                         c[ci] if ci is not None else '?'))
                out.append('\t'.join(c))
            if touched:
                files[path] = '\n'.join(out)
    print('공백 정리만으로 259px 안에 넣은 줄 : %d' % fixed)
    print('아직 넘치는 레코드 %d개 (줄 %d개) — 문장을 줄여야 한다'
          % (len(left), sum(x[0] for x in left)))
    for d, fn, no, ch in sorted(left, reverse=True)[:20]:
        print('    %d줄  %s #%s %s' % (d, fn, no, ch))
    if write:
        bak = os.path.join(ROOT, 'work', 'tsv_backup_shrink')
        os.makedirs(bak, exist_ok=True)
        for p, t in files.items():
            shutil.copy2(p, os.path.join(bak, os.path.basename(p)))
            io.open(p, 'w', encoding='utf-8').write(t)
        print('-> 적용 완료 (백업 %s)' % bak)
    else:
        print('\n[미리보기] 적용은 --write')
