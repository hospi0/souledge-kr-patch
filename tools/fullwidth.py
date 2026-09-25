# -*- coding: utf-8 -*-
"""본문의 «반각 문장부호»를 전각으로 바꾼다.

  python tools/fullwidth.py [--write]

★★렌더러(0x80092494)는 «0x80 미만 바이트»를 전부 제어코드 처리부로 보낸다:
      lbu s2,0(v1) / sltiu v0,s2,128 / bne v0,zero,<제어처리>
  원문은 본문에 ASCII 를 «공백·R·B·E» 말고는 거의 안 쓴다(각각 한 자릿수).
  번역이 `,` `.` `!` 를 1,655개 넣는 바람에 그 자리에서 «출력이 멈췄다»
  (2026-08-30 실기: 「사별.」 뒤에서 끊김. 같은 자리 원문은 「死別 。」).

⛔`{n}` 제어코드 안은 건드리지 않는다 — 그건 진짜 ASCII 명령이다.
⛔`R`·`B`·`E` 는 원문도 쓰는 표식이라 그대로 둔다.
"""
import io, os, re, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_se import rows_of, SPLIT

MAP = {
    ',': '、', '.': '。', '!': '！', '?': '？',
    '(': '（', ')': '）', '"': '”', "'": '’',
    ';': '；', ':': '：', '~': '～', '/': '／',
    '[': '［', ']': '］', '<': '＜', '>': '＞',
}
for i in range(10):
    MAP[str(i)] = chr(0xFF10 + i)

# `{n}` 뿐 아니라 «본문에 그대로 적힌 제어코드»도 건드리면 안 된다.
# ★추출기의 CTRL 정규식이 `+Y4`(대문자 Y)·`b12` 같은 형태를 못 잡아 본문에 남아 있다.
#   숫자를 전각으로 바꾸면 그 코드가 죽는다(2026-08-30).
PH = re.compile(r'\{\d+\}|[+-][xXyY]\d+|[bcRBE]\d+|[Hh]\d+|[BE]?W\d+')


def conv(s):
    """`{n}` 밖의 반각 부호·숫자만 전각으로"""
    out, last = [], 0
    for m in PH.finditer(s):
        out.append(''.join(MAP.get(c, c) for c in s[last:m.start()]))
        out.append(m.group(0))
        last = m.end()
    out.append(''.join(MAP.get(c, c) for c in s[last:]))
    return ''.join(out)


if __name__ == '__main__':
    write = '--write' in sys.argv
    per_file, n = {}, 0
    left = {}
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
                if c[ti].strip():
                    q = conv(c[ti])
                    if q != c[ti]:
                        n += 1
                        touched = True
                        c[ti] = q
                    for ch in PH.sub('', c[ti]):
                        if ch.isascii() and ch not in ' |RBE\t':
                            left.setdefault(ch, '%s #%s' % (fn, c[0]))
                out.append('\t'.join(c))
            if touched:
                per_file[path] = '\n'.join(out)
    print('바꾼 행 %d개' % n)
    if left:
        print('아직 남은 ASCII (원문도 쓰는 R·B·E·공백 제외):')
        for ch, w in sorted(left.items()):
            print('   %r  예: %s' % (ch, w))
    if write:
        bak = os.path.join(ROOT, 'work', 'tsv_backup_fw')
        os.makedirs(bak, exist_ok=True)
        for p, t in per_file.items():
            shutil.copy2(p, os.path.join(bak, os.path.basename(p)))
            io.open(p, 'w', encoding='utf-8').write(t)
        print('-> 적용 완료 (백업 %s)' % bak)
    else:
        print('\n[미리보기] 적용은 --write')
