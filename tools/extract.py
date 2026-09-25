# -*- coding: utf-8 -*-
"""Soul Edge (PS1 JP Rev1) — 필요한 파일만 뽑는다.

디스크: 단일 트랙 MODE2/2352, 500,362,128 B (212,738 섹터)
  /SYSTEM.CNF        LBA     23         69 B
  /SLPS_005.55       LBA     24  1,030,144 B   ← 실행파일
  /SOULSYS.BNS       LBA    527    737,280 B
  /SOULXA.XAS        LBA    887 398,993,408 B  ← XA 음성/동영상 (건너뜀)
  /SOUL.BNS          LBA 195708 25,815,040 B
  /SOULOVL.BNS       LBA 208313  4,595,712 B   ← 오버레이
  /3MIN.DMY          LBA 210557  4,161,536 B   ← 더미
"""
import os, sys

SEC, USER = 2352, 2048
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG = ("F:/hospi/roms/ps roms/Soul Edge (Japan) (Rev 1)/"
       "Soul Edge (Japan) (Rev 1)/Soul Edge (Japan) (Rev 1).bin")

WANT = [('SYSTEM.CNF', 23, 69),
        ('SLPS_005.55', 24, 1030144),
        ('SOULSYS.BNS', 527, 737280),
        ('SOUL.BNS', 195708, 25815040),
        ('SOULOVL.BNS', 208313, 4595712)]


def read(f, lba, size):
    out = bytearray()
    while len(out) < size:
        f.seek(lba * SEC + 24)
        out += f.read(USER)
        lba += 1
    return bytes(out[:size])


if __name__ == '__main__':
    out = os.path.join(ROOT, 'work', 'iso')
    os.makedirs(out, exist_ok=True)
    with open(IMG, 'rb') as f:
        for name, lba, size in WANT:
            d = read(f, lba, size)
            open(os.path.join(out, name), 'wb').write(d)
            print('%-14s %10d B' % (name, len(d)))
