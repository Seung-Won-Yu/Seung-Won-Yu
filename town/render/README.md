# 동네를 다시 그리려면

macOS와 Chrome에서 확인했습니다. `pip install numpy pillow opencv-python-headless playwright fonttools brotli`가 필요하고, `bits.py`는 `cwebp`도 씁니다.

```bash
python3 anim.py town 0,1 1752 1232 0 90 90 34 frames   # 이름, 낮·밤, 크기, 첫·끝 장면, 한 바퀴 장면 수, 빛 계산 횟수, 폴더
python3 title.py wide 0,1 1692 0 90 90 30 frames       # 입체 글자 제목. 휴대폰용은 tall
python3 packall.py all                                 # frames의 그림을 846px 격자에 맞춰 자르고 out에 투명 AVIF로 묶기
python3 bits.py ../sprites                             # 밭, 작물, 입주민 집, 열기구
python3 signs.py <Paperlogy 글꼴 폴더> ../../assets/ui   # 글, 버튼, 성과 그림
cd ../.. && python3 town/render/readme.py              # 프로필 README.md
```

- `models.py` 건물 열다섯 채와 광장, 기차, 열기구, 연, 불꽃놀이. 시간 `t`가 0에서 1로 가면 한 바퀴를 돌아 처음으로 이어집니다.
- `trace.html` WebGL2 경로 추적기. 라이브러리를 쓰지 않습니다.
- `title.py` 복셀 글자와 그 사이를 지나는 기차.
- `signs.py` 프로필의 모든 글자를 윤곽선 SVG로 만듭니다. 본문 846px를 12칸으로 나눈 선 위에만 놓고, PC와 휴대폰, 낮과 밤을 따로 그립니다. `Paperlogy-5Medium.woff2`, `6SemiBold`, `8ExtraBold`가 필요합니다.
- `font.ttf` [Paperlogy](https://freesentation.blog/paperlogyfont)에서 필요한 글자만 남긴 파일입니다. SIL Open Font License 1.1을 따릅니다.
