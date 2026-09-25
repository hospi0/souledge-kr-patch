# -*- coding: utf-8 -*-
"""스샷의 한 줄을 «글자 단위»로 쪼개 전진 폭을 잰다.

  python tools/seg_row.py <png> <x0> <x1>            줄 목록
  python tools/seg_row.py <png> <x0> <x1> <y>        그 줄을 글자로 쪼개기

★조판 판정은 «잉크 폭»이 아니라 «글자 시작 -> 다음 글자 시작» = 전진 폭이다.
  한 줄 전체를 재면 좌우 여백이 섞여 답이 안 나온다
  [[feedback_measure_advance_by_difference]].
"""
import sys
import numpy as np
from PIL import Image


def load(path, x0, x1):
    a = np.asarray(Image.open(path).convert('RGB')).astype(int)
    sub = a[:, x0:x1]
    dark = (sub.sum(2) < 430)
    blue = (sub[:, :, 2] > 110) & (sub[:, :, 0] < 130) & (sub[:, :, 1] < 130)
    return dark | blue


def bands(ink):
    r = ink.sum(1)
    out, s = [], None
    for i, v in enumerate(list(r) + [0]):
        if v > 5:
            if s is None:
                s = i
        else:
            if s is not None and i - s > 8 and 110 < s < 1190:
                out.append((s, i))
            s = None
    return out


if __name__ == '__main__':
    path, x0, x1 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    ink = load(path, x0, x1)
    if len(sys.argv) == 4:
        for k, (p, q) in enumerate(bands(ink)):
            c = ink[p:q].sum(0)
            nz = [i for i, v in enumerate(c) if v > 0]
            if not nz:
                continue
            print('%2d  y %4d  h %2d   x %4d ~ %4d'
                  % (k, p, q - p, x0 + nz[0], x0 + nz[-1]))
        sys.exit()
    y = int(sys.argv[4])
    row = None
    for p, q in bands(ink):
        if p <= y < q:
            row = (p, q)
    if row is None:
        print('그 y 에 줄이 없다')
        sys.exit(1)
    p, q = row
    c = ink[p:q].sum(0)
    runs, s = [], None
    for i, v in enumerate(list(c) + [0]):
        if v > 0:
            if s is None:
                s = i
        else:
            if s is not None:
                runs.append((s, i - 1))
            s = None
    print('y %d~%d  잉크 덩어리 %d개' % (p, q, len(runs)))
    for k, (u, v) in enumerate(runs):
        pitch = '' if k == 0 else '   전진 %3d' % (u - runs[k - 1][0])
        gap = '' if k == 0 else '  틈 %3d' % (u - runs[k - 1][1] - 1)
        print('  %2d  x %4d ~ %4d  잉크 %3d%s%s'
              % (k, x0 + u, x0 + v, v - u + 1, pitch, gap))
