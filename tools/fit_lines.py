# -*- coding: utf-8 -*-
"""폭을 넘는 번역 줄을 «공백만 지워» 20칸 안으로 넣는다.

  python tools/fit_lines.py            미리보기
  python tools/fit_lines.py --write    번역완료/*.tsv 에 적용 (백업 후)

⛔글자는 지우지 않는다 — 공백만 손댄다.
   ★단계 순서: ①부호 «앞» 공백 ②괄호 «안» 공백 ③겹공백 ④낱글자 사이 공백
   [[feedback_no_space_after_punct]] — 문장 «중간»의 부호 자체는 지우지 않는다.
"""
import io, os, re, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_se import rows_of, SPLIT
from check_lines import width, strip_ctrl

LIM = 20
PUNCT = '，,。、．.！!？?：:；;'
OPEN, CLOSE = '「『（(“‘［[〔', '」』）)”’］]〕'


def step1(s):                    # 부호 앞 공백
    return re.sub(r'[ 　]+([%s])' % re.escape(PUNCT + CLOSE), r'\1', s)


def step2(s):                    # 여는 괄호 뒤 공백
    return re.sub(r'([%s])[ 　]+' % re.escape(OPEN), r'\1', s)


def step3(s):                    # 겹공백
    return re.sub(r'[ 　]{2,}', ' ', s)


def step4(s):                    # 낱글자 사이 공백 (「손 에 넣 었 다」)
    prev = None
    while prev != s:
        prev = s
        s = re.sub(r'(?<=[가-힣]) (?=[가-힣](?: |$|[%s]))' % re.escape(PUNCT), '', s)
    return s


def step0(s):                    # 줄 «앞뒤» 공백 (들여쓰기) — 폭이 넘칠 때만 지운다
    s = re.sub(r'^(?:\{\d+\}|[ 　])+', lambda m: re.sub(r'[ 　]', '', m.group(0)), s)
    return re.sub(r'[ 　]+$', '', s)


def step5(s):                    # 부호 «뒤» 공백 (제어코드가 끼어 있어도)
    return re.sub(r'([%s])((?:\{\d+\})*)[ 　]+' % re.escape(PUNCT),
                  lambda m: m.group(1) + m.group(2), s)


STEPS = [step0, step1, step2, step3, step5, step4]


def fit(line):
    """20칸 안에 들도록 공백만 줄인다. (바뀐 줄, 남은 폭)"""
    s = line
    for f in STEPS:
        if width(strip_ctrl(s)) <= LIM:
            break
        s = f(s)
    return s, width(strip_ctrl(s))


if __name__ == '__main__':
    write = '--write' in sys.argv
    fixed = fail = 0
    samples = []
    per_file = {}
    for dirp in SPLIT:
        if not os.path.isdir(dirp):
            continue
        for fn in sorted(os.listdir(dirp)):
            if not fn.endswith('.tsv'):
                continue
            path = os.path.join(dirp, fn)
            lines = io.open(path, encoding='utf-8').read().split('\n')
            head = lines[0].split('\t')
            if '번역' not in head or '종류' not in head:
                continue
            ti, ki = head.index('번역'), head.index('종류')
            out, touched = [lines[0]], False
            for ln in lines[1:]:
                if not ln.strip():
                    continue
                c = ln.split('\t')
                c += [''] * (len(head) - len(c))
                if c[ki] == '책' and c[ti].strip():
                    parts = c[ti].split('|')
                    new = []
                    for p in parts:
                        if width(strip_ctrl(p)) > LIM:
                            q, w = fit(p)
                            if w <= LIM:
                                fixed += 1
                            else:
                                fail += 1
                                if len(samples) < 12:
                                    samples.append('%s #%s %.1f칸 %s'
                                                   % (fn, c[0], w, q.strip()))
                            if q != p:
                                touched = True
                            new.append(q)
                        else:
                            new.append(p)
                    c[ti] = '|'.join(new)
                out.append('\t'.join(c))
            if touched:
                per_file[path] = '\n'.join(out)
    print('폭 초과 줄: 공백만으로 해결 %d개 / 아직 넘침 %d개' % (fixed, fail))
    print('손댄 파일 %d개' % len(per_file))
    for s in samples:
        print('   ★남음: ' + s)
    if write:
        bak = os.path.join(ROOT, 'work', 'tsv_backup')
        os.makedirs(bak, exist_ok=True)
        for p, t in per_file.items():
            shutil.copy2(p, os.path.join(bak, os.path.basename(p)))
            io.open(p, 'w', encoding='utf-8').write(t)
        print('-> 적용 완료 (백업 %s)' % bak)
    else:
        print('\n[미리보기] 적용은 --write')
