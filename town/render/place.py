"""out에 묶은 그림을 프로필이 쓰는 이름으로 옮기고 멈춘 그림을 만든다. 이 폴더에서 실행한다."""
import shutil,os,subprocess
from concurrent.futures import ThreadPoolExecutor
from PIL import Image,ImageDraw
O='out/';D='../../assets/town/';os.makedirs(D,exist_ok=True)
SMALL='rune workroom blog coloring car apple pang pyxis'.split();N='town autolabel hanbatang pocket claude codex portfolio sorcerer pano machine cap-red cap-yellow cap-blue'.split()+SMALL
def web(src,dst,q): subprocess.run(['cwebp','-quiet','-q',str(q),'-alpha_q','90','-m','6',src,'-o',dst],check=True)
def go(a):
    n,k=a;t=('day','night')[k];f=f'{O}{n}{k}'
    if not os.path.exists(f+'.avif'): return print('없음',f)
    shutil.copy(f+'.avif',f'{D}{n}-{t}.avif');web(f+'-still.png',f'{D}{n}-{t}.webp',84)
    if n!='pano': shutil.copy(f+'-s.avif',f'{D}{n}-{t}-s.avif')
    if n in SMALL: web(f+'-s-still.png',f'{D}{n}-{t}-s.webp',82)
with ThreadPoolExecutor(6) as e: list(e.map(go,[(n,k) for n in N for k in (0,1)]))
for k,t in enumerate(('day','night')):
    for n in ('wide','tall'):
        if os.path.exists(f'{O}{n}{k}.avif'): shutil.copy(f'{O}{n}{k}.avif',f'{D}title-{n}-{t}.avif');web(f'{O}{n}{k}-still.png',f'{D}title-{n}-{t}.webp',86)
s={x:os.path.getsize(D+x) for x in os.listdir(D) if os.path.isfile(D+x)}
for t in ('day','night'): print(t,'PC',round(sum(v for x,v in s.items() if x.endswith(t+'.avif'))/1e6,2),'MB / 휴대폰',round(sum(v for x,v in s.items() if x.endswith(t+'-s.avif'))/1e6,2),'MB')
print('폴더 전체',round(sum(s.values())/1e6,2),'MB, 지도',round(sum(os.path.getsize(D+'map/'+x) for x in os.listdir(D+'map'))/1e6,2) if os.path.isdir(D+'map') else 0)
