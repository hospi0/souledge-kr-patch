# -*- coding: utf-8 -*-
"""책 번역 «모든 줄»에 공백 정리를 적용한다 (폭 확보 + 한국어 조판 교정).

  python tools/clean_space.py [--write]

지우는 것 — 한국어에서 «원래 없어야 할» 공백만:
  ①부호 «앞» 공백  「것이다 。」 -> 「것이다。」
  ②여는 괄호 «뒤» / 닫는 괄호 «앞» 공백  「 사 랑 」 -> 「사 랑」의 바깥쪽
  ③겹공백  ④줄 앞뒤 공백(들여쓰기는 전각으로 이미 표현됨)
  ⑤★«전각» 문장부호(、。！？‥) 뒤 공백 — 전각 글리프는 제 안에 여백을 품고 있어
    뒤에 공백을 또 두면 폭만 먹는다. 사이에 `{n}` 제어코드가 끼어 있어도 지운다.

⛔반각 쉼표였다면 뒤 공백을 남겨야 한다 — 지우면 「쉼표를 추가한 것처럼」 보인다
  [[feedback_removing_space_after_comma_looks_like_added_commas]].
  지금은 전량 전각이라 해당 없음.
"""
import io, os, re, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_se import rows_of, SPLIT
from glyph_width import px

PUNCT = '，,。、．.！!？?：:；;'
OPEN, CLOSE = '「『（(“‘［[〔', '」』）)”’］]〕'
# 전각 부호 — 뒤 공백을 지운다. `、{9} 각지` 처럼 제어코드가 끼어도 잡는다.
FW_PUNCT = re.compile(r'([，。、．！？‥…])((?:\{\d+\})*)[ 　]+')


def clean(s):
    """⛔줄 «앞» 공백은 손대지 않는다 — 그게 배치다.
       초상화 오른쪽으로 이름을 미는 들여쓰기를 지웠다가
       이름이 초상화를 덮었다(2026-08-30 실기).
    """
    m = re.match(r'^((?:\{\d+\})*[ 　]*)(.*)$', s, re.S)
    head, body = m.group(1), m.group(2)
    body = re.sub(r'[ 　]+([%s])' % re.escape(PUNCT + CLOSE), r'\1', body)
    body = FW_PUNCT.sub(r'\1\2', body)
    body = re.sub(r'([%s])[ 　]+' % re.escape(OPEN), r'\1', body)
    body = re.sub(r'[ 　]{2,}', ' ', body)
    body = re.sub(r'[ 　]+$', '', body)
    body = re.sub(r'([%s])[ 　]+(?=[^\s])' % re.escape(CLOSE), r'\1', body)
    body = re.sub(r'[ 　]+([%s])' % re.escape(OPEN), r'\1', body)
    return head + body


if __name__ == '__main__':
    write = '--write' in sys.argv
    per_file, n, saved = {}, 0, 0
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
                    new = [clean(p) for p in parts]
                    if new != parts:
                        n += 1
                        touched = True
                        saved += sum(px(a) - px(b) for a, b in zip(parts, new))
                    c[ti] = '|'.join(new)
                out.append('\t'.join(c))
            if touched:
                per_file[path] = '\n'.join(out)
    print('공백 정리한 페이지 %d개 / 아낀 폭 합계 %d px' % (n, saved))
    if write:
        bak = os.path.join(ROOT, 'work', 'tsv_backup5')
        os.makedirs(bak, exist_ok=True)
        for p, t in per_file.items():
            shutil.copy2(p, os.path.join(bak, os.path.basename(p)))
            io.open(p, 'w', encoding='utf-8').write(t)
        print('-> 적용 완료 (백업 %s)' % bak)
    else:
        print('\n[미리보기] 적용은 --write')
