# -*- coding: utf-8 -*-
"""세로 눌림 끄기 — 글리프를 15줄 그대로 그리게 한다.

## 증상
「부」가 「무」로, 「불」이 「물」로 보인다. 폰트·매핑은 정상이다.

## 원인 (실측)
글리프 로더 `0x80091738` 안, 플래그 비트13(`0x2000`)이 켜져 있으면
15줄을 **13줄로 눌러** 그린다 — 두 자리에서 이웃 줄을 OR 로 합친다.

    0x800917EC   or v0, v0, v1   ; row1 | row2   ← ㅂ의 삐침이 윗변에 먹힌다
    0x8009182C   or v0, v0, v1   ; row6 | row7

## 패치
    0x800917BC   beq v0, zero, 0x8009189C   (0x10400037)
 -> 0x800917BC   beq zero, zero, 0x8009189C (0x10000037)   ← 무조건 분기

⇒ 언제나 «누르지 않는 경로»(0x8009189C, 15줄 그대로)로 간다.
⚠️글자가 2픽셀 높아진다. 줄이 서로 닿으면 되돌릴 것.
"""
import os, struct, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE, FOFF = 0x80010000, 0x800
PC = 0x800917BC
OLD, NEW = 0x10400037, 0x10000037


def apply(exe):
    off = FOFF + (PC - BASE)
    (w,) = struct.unpack_from('<I', exe, off)
    if w == NEW:
        return False, '이미 패치됨'
    if w != OLD:
        raise SystemExit('★0x%08X 가 예상과 다르다: %08X (예상 %08X)' % (PC, w, OLD))
    struct.pack_into('<I', exe, off, NEW)
    return True, '0x%08X: %08X -> %08X' % (PC, OLD, NEW)


if __name__ == '__main__':
    p = os.path.join(ROOT, 'work', 'iso', 'SLPS_005.55')
    exe = bytearray(open(p, 'rb').read())
    ok, msg = apply(exe)
    print(msg)
    if ok:
        open(os.path.join(ROOT, 'work', 'SLPS_KR.exe'), 'wb').write(bytes(exe))
        print('-> work/SLPS_KR.exe')
