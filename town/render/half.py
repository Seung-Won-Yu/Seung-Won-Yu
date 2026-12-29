"""배율 1인 모니터에 보낼 낮 그림. PC 그림을 표시 폭에 딱 맞게 줄여 <이름>-day-1x.avif로 묶는다.
half.py [이름 …]  assets/town에 있는 완성된 그림을 읽고 같은 폴더에 쓴다. 표시 폭과 픽셀이 1:1이라 화면에서 다시 줄지 않는다.
밤 그림은 만들지 않는다. GitHub 테마를 직접 고른 사람에게 배율 조건과 어두운 테마 조건을 함께 걸면 엉뚱한 그림이 나간다."""
import os,sys,cv2,numpy as np
from concurrent.futures import ProcessPoolExecutor
from PIL import Image
from pack import once
A=os.path.dirname(os.path.abspath(__file__))+'/../../assets/town/'
W=dict({'title-wide':846,'town':846,'pano':846,'switch-night':846},**{k:398 for k in 'autolabel pocket claude codex sorcerer machine cap-red cap-yellow cap-blue'.split()},**{k:212 for k in 'rune workroom blog coloring car apple pang pyxis'.split()})
Q={846:46,398:50,212:52}                                                          # 작은 그림은 뭉개진 픽셀이 더 잘 보여 화질을 올린다
def one(k):
    n=k if k.startswith('switch') else k+'-day';im=Image.open(f'{A}{n}.avif');w=W[k];h=round(im.height*w/im.width);F=[];T=[]
    for i in range(im.n_frames):
        im.seek(i);a=np.asarray(im.convert('RGBA')).astype(np.float32);T.append(im.info.get('duration') or 0)
        a[...,:3]*=a[...,3:]/255;a=cv2.resize(a,(w,h),interpolation=cv2.INTER_AREA);a[...,:3]*=255/np.maximum(a[...,3:],1);F.append(Image.fromarray(a.round().clip(0,255).astype(np.uint8)))      # 투명도를 곱한 채로 줄여야 가장자리에 어두운 테가 안 생긴다
    p=f'{A}{n}-1x.avif';F[0].save(p,save_all=True,append_images=F[1:],duration=T,quality=Q[w],speed=4,subsampling='4:2:0',codec='aom',max_threads=3,advanced={'tune-content':'screen'})
    if k[:3] in('cap','swi'): once(p)
    return f'{n} {im.size[0]}→{w} {len(F)}장 {T[0]}ms {os.path.getsize(A+n+".avif")//1024}→{os.path.getsize(p)//1024}KB'
if __name__=='__main__':
    with ProcessPoolExecutor(4) as ex:
        for r in ex.map(one,sys.argv[1:] or W): print(r,flush=True)
