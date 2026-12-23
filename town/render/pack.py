"""프레임을 앞뒤로 섞어 노이즈를 없애고 투명 AVIF로 묶는다. pack.py <폴더> <출력.avif> <fps> <화질> [폭] [순환=1]"""
import sys,glob,os,numpy as np,cv2
d,out,fps,crf=sys.argv[1],sys.argv[2],sys.argv[3],sys.argv[4];W=int(sys.argv[5]) if len(sys.argv)>5 else 0;loop=int(sys.argv[6]) if len(sys.argv)>6 else 1
cv2.setNumThreads(5)
fs=sorted(glob.glob(d+'/*.png'));F=[]
for f in fs:
    a=cv2.imread(f,cv2.IMREAD_UNCHANGED).astype(np.float32);a[...,:3]*=a[...,3:]/255;F.append(a)
h,w=F[0].shape[:2];W=W or w;H=round(h*W/w);H-=H%2;W-=W%2;n=len(F);R=min(7,n//3)
small=[cv2.blur(a,(5,5)) for a in F]
def one(i):
    acc=F[i].copy();ws=np.ones((h,w,1),np.float32)
    for k in list(range(-R,0))+list(range(1,R+1)):
        j=i+k
        if not loop and not 0<=j<n: continue
        j%=n;df=np.abs(small[i]-small[j]).max(-1);df=cv2.dilate(df,np.ones((3,3)));k_=np.exp(-(df/float(os.environ.get('SIG','6')))**2)[...,None];acc+=F[j]*k_;ws+=k_
    o=acc/ws;c=1-np.clip((ws-1)/6,0,1)      # 섞을 이웃이 없는 움직이는 곳만 공간 방향으로 정리
    if c.max()>.05:
        b=cv2.bilateralFilter(np.clip(o[...,:3],0,255),5,16,2.2);o[...,:3]=o[...,:3]*(1-c*.8)+b*c*.8
    return cv2.resize(o,(W,H),interpolation=cv2.INTER_AREA)
from PIL import Image
def frames():
    for i in range(n):
        o=one(i);al=np.clip(o[...,3:],0,255);al=np.where(al<44,al*al/44,al);rgb=np.where(al>0,o[...,:3]*255/np.maximum(al,1),0).clip(0,255)
        mk=(al[...,0]>8).astype(np.uint8);bl=cv2.blur(rgb*mk[...,None],(9,9))/np.maximum(cv2.blur(mk.astype(np.float32),(9,9)),1e-3)[...,None];rgb=np.where(mk[...,None]>0,rgb,bl)
        im=np.concatenate([rgb[...,::-1],al],-1).round().clip(0,255).astype(np.uint8)
        yield Image.fromarray(im)
from PIL import ImageDraw,ImageFont
LABEL=os.environ.get('LABEL')
def labeled(it):
    """그림 아래에 이름을 붙인다. 글자는 움직이지 않아 용량이 거의 늘지 않는다."""
    if not LABEL: yield from it;return
    f=ImageFont.truetype(os.path.dirname(os.path.abspath(__file__))+'/font.ttf',46);ink=(240,246,252) if d.rstrip('/').endswith('1') else (31,35,40)
    m=Image.new('L',(W*2,72*2),0);ImageDraw.Draw(m).text((W,72),LABEL,font=f.font_variant(size=92),fill=255,anchor='mm');m=m.resize((W,72),Image.LANCZOS)
    t=Image.new('RGBA',(W,72),ink+(0,));t.putalpha(m)
    for im in it: o=Image.new('RGBA',(W,H+72),(0,0,0,0));o.paste(im,(0,0));o.paste(t,(0,H));yield o
g=labeled(frames());a=next(g);a.save(out.rsplit('.',1)[0]+'-still.png')
a.save(out,save_all=True,append_images=g,duration=round(1000/float(fps)),quality=int(crf),speed=6,subsampling='4:2:0',codec='aom',max_threads=5)
print(out,n,'프레임',W,H,os.path.getsize(out)//1024,'KB')
