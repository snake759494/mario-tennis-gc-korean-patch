# 재빌드

필요한 것: Python 3.12 이상, Pillow, NumPy, opencv-python, capstone, xdelta3, 원본 ISO(MD5 `60a52be1d4d5fadc3838d73d6de200f5`), 글꼴(`docs/FONT_CREDITS.md`).

1. 원본 ISO를 `work/orig.iso`에 두고 `tools/py/iso.py`로 파일을 `work/ext`에 추출합니다. LZ02로 압축된 파일은 `tools/py/lz02.py`로 풀어 `work/dec`에 같은 경로로 둡니다.
2. 텍스처 목록: `work/dec` 안의 텍스처 아카이브(magic `0020AF30`)를 `tools/py/gxtex.py`로 풀어 PNG(`work/texall`)와 그룹 목록(`work/texgroups.json`)을 만듭니다.
3. 메시지: `cd tools/py && python build_text.py ../../work/ext/sys/main.dol ../../work/build/main.dol ../../text/dol_ko.txt`
4. 그림 글자: `text/tex_ko.txt`를 `work/text/`에, `text/labels/*`를 `work/lab/`에 두고
   - `python texko.py render` (메뉴·이름 등)
   - `python labels.py apply` (규칙·조작·말풍선)
   - `python texko.py build` (CMPR/RGB5A3 재인코딩 + LZ02 재압축 → `work/build/files`)
5. ISO: `python build_iso.py ../../work/orig.iso "<결과 ISO>" --fresh`
6. xdelta: `xdelta3 -e -0 -f -s work/orig.iso "<결과 ISO>" MarioTennisGC_KR_v1.0.xdelta`
