# -*- coding: utf-8 -*-
"""배포본(.bin)에 내 변경이 «실제로» 들어갔는지 원본과 대조한다."""
import os

OUT = r"F:\hospi\roms\ps roms\Soul Edge (Japan) (Rev 1)\Soul Edge (Japan) (Rev 1).bin"
ORG = r"F:\hospi\roms\ps roms\Soul Edge (Japan) (Rev 1)\Soul Edge (Japan) (Rev 1)" \
      r"\Soul Edge (Japan) (Rev 1).bin"
AT = 0x1B818F08                     # 블록이 시작하는 raw 오프셋

for p in (ORG, OUT):
    print('%-14s 있음=%s  %s B' % (os.path.basename(os.path.dirname(p))[:12],
                                   os.path.exists(p),
                                   os.path.getsize(p) if os.path.exists(p) else '-'))
a = open(ORG, 'rb').read(AT + 64)[AT:AT + 48]
f = open(OUT, 'rb')
f.seek(AT)
b = f.read(48)
print('원본  ', a.hex())
print('배포본', b.hex())
d = [i for i in range(48) if a[i] != b[i]]
print('블록 앞 48B 중 다른 바이트: %s' % (['+%d: %02X->%02X' % (i, a[i], b[i]) for i in d] or '없음 ★'))
