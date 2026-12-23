# -*- coding: utf-8 -*-
"""디스크 굽기 — `work/out/` 의 파일들을 트랙에 되쓴다.

디스크: 단일 트랙 **MODE2/2352**. 데이터는 Form1 (24 헤더 + 2048 + EDC/ECC).
⚠MODE2 Form1 도 EDC/ECC 를 다시 계산해야 한다 → Tobal 2 의 `cdecc.py` 재사용.
★기록 뒤 «디스크에서 되읽어» 대조한다 — 배포본에 구버전이 남은 걸 모르고 몇 시간을 태운 적이 있다.
"""
import io, os, shutil, sys, struct

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, r"C:\claude\project\tobal2-kr-patch\tools")

# ⛔안쪽 중첩 폴더가 «무수정 원본» — 절대 덮지 말 것.
#   바깥 폴더가 패치본 자리다 (사용자 지시 2026-08-29).
SRC_DIR = "D:/hospi/My Documents/한글패치/PS1/ps/Soul Edge (Japan) (Rev 1)"   # 12-11: F: 안쪽 원본 폴더 없어짐 → D: 원본(읽기만, md5 31225f5b…)
OUT_DIR = "F:/hospi/roms/ps roms/Soul Edge (Japan) (Rev 1)"
BASE = "Soul Edge (Japan) (Rev 1)"
SEC, USER, HDR = 2352, 2048, 24

LBA = {                       # 파일 -> 시작 LBA
    'SYSTEM.CNF':   23,
    'SLPS_005.55':  24,
    'SOULSYS.BNS':  527,
    'SOUL.BNS':     195708,
    'SOULOVL.BNS':  208313,
}
OUTD = os.path.join(ROOT, 'work', 'out')


def write_file(track, lba, data):
    """파일 내용을 Form1 섹터에 되쓴다. 바뀐 섹터만 EDC/ECC 갱신."""
    import cdecc
    n = 0
    with open(track, 'r+b') as f:
        for k in range(0, len(data), USER):
            sec = lba + k // USER
            f.seek(sec * SEC)
            raw = bytearray(f.read(SEC))
            chunk = data[k:k + USER].ljust(USER, b'\x00')
            if raw[HDR:HDR + USER] == chunk:
                continue
            raw[HDR:HDR + USER] = chunk
            cdecc.fix_any(raw, sec)          # bytearray 를 제자리에서 고친다
            f.seek(sec * SEC)
            f.write(bytes(raw))
            n += 1
    return n


def read_back(track, lba, size):
    back = bytearray()
    with open(track, 'rb') as f:
        for k in range(0, size, USER):
            f.seek((lba + k // USER) * SEC + HDR)
            back += f.read(USER)
    return bytes(back[:size])


if __name__ == '__main__':
    jobs = []
    for name in sorted(os.listdir(OUTD)) if os.path.isdir(OUTD) else []:
        if name in LBA:
            jobs.append((name, LBA[name], os.path.join(OUTD, name)))
    if not jobs:
        raise SystemExit('work/out/ 에 구울 파일이 없다 — 먼저 build_se.py --write')

    import subprocess                  # ★압축 끝 표시·풀린 크기 전수 검사를 통과해야만 굽는다(12-23 대전 멈춤)
    if subprocess.run([sys.executable, '-P', os.path.join(ROOT, 'tools', 'check_selz.py')]).returncode:
        raise SystemExit('압축 검사 실패 — 굽지 않음')
    src = os.path.join(SRC_DIR, '%s.bin' % BASE)
    tgt = os.path.join(OUT_DIR, '%s.bin' % BASE)
    assert os.path.abspath(src) != os.path.abspath(tgt), '원본을 덮으려 한다'
    print('원본 -> 패치본 복사 중 (%.0f MB) …' % (os.path.getsize(src) / 1e6))
    shutil.copyfile(src, tgt)
    shutil.copyfile(os.path.join(SRC_DIR, '%s.cue' % BASE),
                    os.path.join(OUT_DIR, '%s.cue' % BASE))

    for name, lba, path in jobs:
        data = open(path, 'rb').read()
        n = write_file(tgt, lba, data)
        print('%-12s 기록 — 갱신 섹터 %d개' % (name, n))

    ok = True
    for name, lba, path in jobs:
        want = open(path, 'rb').read()
        bad = [i for i, (x, y) in enumerate(zip(read_back(tgt, lba, len(want)), want))
               if x != y]
        print('되읽기 검증 %-12s %s' % (name, '일치 ✓' if not bad
                                       else '★불일치 %d B (첫 0x%X)' % (len(bad), bad[0])))
        ok &= not bad
    if not ok:
        raise SystemExit('디스크에 제대로 안 들어갔다 — 배포 중단')
    print('-> %s' % tgt)
