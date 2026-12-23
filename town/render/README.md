# 동네를 다시 그리려면

macOS와 Chrome에서 확인했습니다. `pip install numpy pillow opencv-python-headless playwright`가 필요하고, `bits.py`는 `cwebp`도 씁니다.

```bash
python3 anim.py rift 0,1 880 880 0 72 72 28 frames   # 건물, 낮·밤, 크기, 첫·끝 장면, 한 바퀴 장면 수, 빛 계산 횟수, 폴더
python3 pack.py frames/rift0 rift-day.avif 12 54     # 노이즈를 지우고 투명 AVIF로 묶기
python3 bits.py ../sprites                           # 밭, 작물, 입주민 집
```

- `models.py` 건물 열다섯 채와 광장. 시간 `t`가 0에서 1로 가면 한 바퀴를 돌아 처음으로 이어집니다.
- `trace.html` WebGL2 경로 추적기. 라이브러리를 쓰지 않습니다.
- `font.ttf` [Paperlogy](https://freesentation.blog/paperlogyfont)에서 필요한 글자만 남긴 파일입니다. SIL Open Font License 1.1을 따릅니다.
