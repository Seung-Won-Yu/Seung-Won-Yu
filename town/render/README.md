# 동네를 다시 그리려면

macOS와 Chrome에서 확인했습니다. `pip install numpy pillow opencv-python-headless playwright fonttools brotli`가 필요하고, `bits.py`는 `cwebp`도 씁니다.

```bash
python3 anim.py town 0,1 1752 1232 0 90 90 34 frames   # 이름, 낮·밤, 크기, 첫·끝 장면, 한 바퀴 장면 수, 빛 계산 횟수, 폴더
python3 title.py wide 0,1 1692 0 90 90 30 frames       # 입체 글자 제목. 휴대폰용은 tall
python3 pano.py 0,1 1692 0 96 96 26 frames              # 해안, 철도, 항구가 이어진 긴 장면
python3 gacha.py machine 0,1 800 0 72 72 28 frames      # 뽑기 기계. 캡슐은 red,yellow,blue 0,1 800 0 54 54 26 frames
python3 packall.py all                                 # frames의 그림을 846px 격자에 맞춰 자르고 out에 투명 AVIF로 묶기
python3 extras.py map ../../assets/town                # 누르는 지도. 숨은 그림은 seek, 낮밤 바꾸기는 dusk
python3 bits.py ../sprites                             # 밭, 작물, 입주민 집, 제목 옆 소품
python3 signs.py <Paperlogy 글꼴 폴더> ../../assets/ui   # 글, 버튼, 성과 그림
cd ../.. && python3 town/render/readme.py              # 프로필 README.md
```

- `models.py` 건물 열다섯 채와 광장, 기차, 열기구, 연, 불꽃놀이. 시간 `t`가 0에서 1로 가면 한 바퀴를 돌아 처음으로 이어집니다.
- `trace.html` WebGL2 경로 추적기. 라이브러리를 쓰지 않습니다.
- `title.py` 입체 글자 '나의 놀이터'와 나무 그네, 시소, 미끄럼틀, 그 앞을 지나는 기차.
- `gacha.py` 뽑기 기계와 캡슐. 캡슐은 한 번만 재생하고 마지막 장면에서 멈춥니다.
- `extras.py` 그림 한 장을 건물 모양대로 조각내 누르는 지도로 만들고, 숨은 그림 정답과 낮밤이 바뀌는 장면도 만듭니다.
- `signs.py` 프로필의 모든 글자를 윤곽선 SVG로 만듭니다. 본문 846px를 12칸으로 나눈 선 위에만 놓고, PC와 휴대폰, 낮과 밤을 따로 그립니다. `Paperlogy-5Medium.woff2`, `6SemiBold`, `8ExtraBold`가 필요합니다.
- `font.ttf`, `font6.ttf` [Paperlogy](https://freesentation.blog/paperlogyfont)에서 필요한 글자만 남긴 파일입니다. `font6.ttf`는 획이 많은 '놀'에만 쓰는 한 단계 얇은 글꼴입니다. SIL Open Font License 1.1을 따릅니다.
