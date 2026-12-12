# -*- coding: utf-8 -*-
r"""배포 묶음 — dist/<NAME>/ : 디스크 xdelta + 한글 BIOS xdelta(v0.8 그대로) + xdelta.exe + readme.txt(CP949) + 한글패치_적용.bat(CP949)
  (soulcalibur-kr-patch tools/make_dist.py 를 옮김, 2026-12-11)
  검증: 원본 bin → xdelta 적용 → md5 = 빌드(= F: 설치본, build_iso.py 출력). readme «패치md5» = 결과 bin md5.
  python tools/make_dist.py"""
import hashlib, os, shutil, subprocess, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)

VER = 'v0.9'    # 12-11 하스피 «소울엣지는 0.9»
XDELTA = r'C:\claude\utils\xdelta.exe'
SRC = r'D:\hospi\My Documents\한글패치\PS1\ps\Soul Edge (Japan) (Rev 1)\Soul Edge (Japan) (Rev 1).bin'   # 원본(읽기만)
OUT = r'F:\hospi\roms\ps roms\Soul Edge (Japan) (Rev 1)\Soul Edge (Japan) (Rev 1).bin'                    # build_iso.py 결과(설치본)
BIOS_X = os.path.join(ROOT, 'dist', 'SCPH1001K_SE.xdelta')                                               # 한글 BIOS 패치(v0.8 부터 같음)
NAME = 'souledge_KR_' + VER
TITLE = '소울 엣지 (PS1 일본판 Rev 1) 한글 패치 ' + VER

README = """1개의 트랙으로 이루어진 {bin} 의 트랙 1번에 패치하시면 됩니다.

원본md5 : {o}
패치md5 : {d}

입니다


{title}
{line}

[ 적용 방법 ]

  1) 원본 {bin} 을 이 폴더에 복사
  2) 한글패치_적용.bat 실행 → 이름 끝에 [KR] 이 붙은 파일이 만들어집니다
  3) 만든 파일 이름을 원본 이름으로 바꿔 넣고, cue 는 원본 그대로 쓰세요

  직접 적용:
    xdelta.exe -d -s "원본 파일" "{name}.xdelta" "결과 파일"
  (Delta Patcher 같은 xdelta3 GUI 도구로 적용해도 됩니다. 원본이 다르면 xdelta 가 적용을 거부합니다.)

  ★한글 글자는 BIOS 글꼴 자리를 씁니다. 에뮬레이터 BIOS 에 SCPH1001K_SE.xdelta 를 적용해 쓰세요
    (SCPH-1001 BIOS 에 적용, v0.8 부터 바뀌지 않음).
    xdelta.exe -d -s "SCPH-1001 BIOS" "SCPH1001K_SE.xdelta" "SCPH1001K_SE.BIN"


[ 바뀌는 것 ]

  - 에지 마스터 모드 책(이야기·프로필), 메뉴 등 게임 안 글자
  - 기술표(커맨드 리스트) 기술 이름 650개 - 소울칼리버 II·III 정식 한글판 표기에 맞춤
    (일본식 한자 기술명은 한자음, 외래어는 정식판 표기)


[ 알려진 점 ]

  - 시험 단계 패치입니다. 전체 플레이 검증을 마치지 않았습니다. 잘못된 곳을 알려 주시면 고치겠습니다.
  - 음성은 원본 일본어 그대로입니다.
  - 기술표 글자 판 칸이 모자라 볼도의 "휠 오브 포춘", "뮤트 로킥" 두 개는 정식판 표기로 바꾸지 못했습니다.
"""
BAT = r"""@echo off
chcp 949 >nul
set "XD=%~dp0xdelta.exe"
set OK=0
if exist "%~dp0{bin}" (
  "%XD%" -d -f -s "%~dp0{bin}" "%~dp0{patch}" "%~dp0{kbin}"
  if errorlevel 1 (
    echo   [오류] 패치 실패 - 원본이 다를 수 있습니다 - readme 의 원본md5 확인.
  ) else (
    echo   완료: "{kbin}"
    set OK=1
  )
)
if "%OK%"=="0" echo   [오류] 원본 bin 파일을 이 폴더에 넣어 주세요 - readme 참고.
pause
"""


def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''):
            h.update(b)
    return h.hexdigest().upper()


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    d = os.path.join(ROOT, 'dist', NAME)
    if os.path.isdir(d):
        shutil.rmtree(d)
    os.makedirs(d)
    b = os.path.basename(SRC)
    patch = NAME + '.xdelta'; pp = os.path.join(d, patch)
    subprocess.run([XDELTA, '-e', '-9', '-B', '1073741824', '-f', '-s', SRC, OUT, pp], check=True)
    chk = os.path.join(d, '_check.bin')
    subprocess.run([XDELTA, '-d', '-f', '-s', SRC, pp, chk], check=True)
    o, want, got = md5(SRC), md5(OUT), md5(chk)
    os.remove(chk)
    assert got == want, ('패치 적용 결과가 빌드와 다름', got, want)
    print('원본md5 %s → 패치md5 %s · %s %d B' % (o, want, patch, os.path.getsize(pp)), flush=True)
    shutil.copy2(XDELTA, os.path.join(d, 'xdelta.exe'))
    shutil.copy2(BIOS_X, os.path.join(d, 'SCPH1001K_SE.xdelta'))
    readme = README.format(title=TITLE, line='=' * 60, name=NAME, bin=b, o=o, d=want)
    assert ('패치md5 : ' + want) in readme and md5(pp) not in readme
    open(os.path.join(d, 'readme.txt'), 'wb').write(readme.replace('\n', '\r\n').encode('cp949'))
    open(os.path.join(d, '한글패치_적용.bat'), 'wb').write(BAT.format(bin=b, patch=patch, kbin=b[:-4] + ' [KR].bin').replace('\n', '\r\n').encode('cp949'))
    z = os.path.join(ROOT, 'dist', NAME + '.zip')
    with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(os.listdir(d)):
            zf.write(os.path.join(d, f), NAME + '/' + f)
    print('✅', d)
    for f in sorted(os.listdir(d)):
        print('  %-40s %12d' % (f, os.path.getsize(os.path.join(d, f))))
    print('  zip %s %d B · md5 %s' % (os.path.basename(z), os.path.getsize(z), md5(z)))


if __name__ == '__main__':
    main()
