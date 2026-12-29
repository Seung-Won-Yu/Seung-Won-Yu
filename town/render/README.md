# 동네를 다시 그리려면

macOS와 Chrome에서 확인했습니다. `pip install numpy pillow opencv-python-headless playwright fonttools brotli`가 필요하고, `cwebp`도 씁니다.

```bash
python3 anim.py town 0,1 1782 1254 0 90 90 26 frames   # 이름, 낮·밤, 크기, 첫·끝 장면, 한 바퀴 장면 수, 빛 계산 횟수, 폴더
python3 anim.py autolabel 0,1 960 940 0 72 72 22 frames                          # 큰 건물
python3 anim.py portfolio,claude,codex 0,1 960 830 0 72 72 22 frames
python3 anim.py hanbatang,pocket,sorcerer 0,1 960 960 0 72 72 22 frames
python3 anim.py rune,workroom,blog,coloring,car,apple,pang,pyxis 0,1 640 700 0 72 72 22 frames      # 작은 건물
python3 title.py wide 0,1 5 0 90 90 26 frames          # 입체 글자 제목. 모형 한 칸이 5픽셀
python3 title.py tall 0,1 7 0 90 90 26 frames          # 휴대폰용 두 줄 제목. 한 칸이 7픽셀
python3 pano.py 0,1 1744 0 96 96 22 frames              # 장터골, 갈대나루, 가문 산성이 이어진 긴 장면
python3 gacha.py machine 0,1 1000 0 72 72 22 frames      # 뽑기 기계. 캡슐은 red,yellow,blue 0,1 1000 0 54 54 22 frames
python3 packall.py all                                 # frames의 그림을 846px 격자에 맞춰 자르고 out에 투명 AVIF로 묶기
python3 place.py                                       # out의 그림을 프로필이 쓰는 이름으로 assets/town에 옮기기
python3 half.py                                        # 배율 1인 모니터에 보낼 낮 그림을 표시 폭에 1:1로 줄이기
python3 extras.py map ../../assets/town                # 누르는 지도. 숨은 그림은 seek, 낮밤 바꾸기는 dusk
python3 bits.py ../sprites                             # 밭, 작물, 입주민 집, 제목 옆 소품
python3 signs.py <Paperlogy 글꼴 폴더> ../../assets/ui   # 글, 버튼, 성과 그림
cd ../.. && python3 town/render/readme.py              # 프로필 README.md
```

- `models.py` 건물 열다섯 채와 광장, 기차, 열기구, 연, 불꽃놀이. 시간 `t`가 0에서 1로 가면 한 바퀴를 돌아 처음으로 이어집니다.
- 모형의 자리와 크기는 한 칸을 1로 적고, 그릴 때 `models.FN`배로 잘게 쪼갭니다. 동네와 파노라마는 2, 나머지는 3입니다. 값을 키우면 고양이나 열기구처럼 둥근 것이 더 매끈해집니다.
- `trace.html` WebGL2 경로 추적기. 라이브러리를 쓰지 않습니다.
- `title.py` 입체 글자 '나의 놀이터'와 나무 그네, 시소, 미끄럼틀, 그 앞을 지나는 기차. 글자는 블록으로 쌓지 않고 윤곽까지의 거리를 재어 모서리가 둥근 입체로 바로 그립니다.
- 그림은 표시 폭의 배수로 만듭니다. PC는 846px의 두 배인 1692px, 휴대폰은 화면 배율이 세 배라 880~1058px입니다. 자른 폭이 표시 폭과 같으면 `pack.py`가 크기를 바꾸지 않고 픽셀 그대로 넣습니다.
- `half.py` 일반 모니터용 낮 그림. 밤 그림은 만들지 않습니다. GitHub이 배율 조건과 어두운 테마 조건을 한 줄에 섞으면 배율 조건을 지워서, 테마를 직접 고른 사람에게 작은 그림이 나가기 때문입니다.
- `gacha.py` 뽑기 기계와 캡슐. 캡슐은 한 번만 재생하고 마지막 장면에서 멈춥니다.
- `extras.py` 그림 한 장을 건물 모양대로 조각내 누르는 지도로 만들고, 숨은 그림 정답과 낮밤이 바뀌는 장면도 만듭니다.
- `signs.py` 프로필의 모든 글자를 윤곽선 SVG로 만듭니다. 본문 846px를 12칸으로 나눈 선 위에만 놓고, PC와 휴대폰, 낮과 밤을 따로 그립니다. `Paperlogy-5Medium.woff2`, `6SemiBold`, `8ExtraBold`가 필요합니다.
- `font.ttf`, `font5.ttf`, `font6.ttf` [Paperlogy](https://freesentation.blog/paperlogyfont)에서 필요한 글자만 남긴 파일입니다. `font5.ttf`는 휴대폰 이름표의 한 줄 소개에, `font6.ttf`는 획이 많은 '놀'에만 씁니다. SIL Open Font License 1.1을 따릅니다.
