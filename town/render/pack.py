"""프레임의 노이즈를 지우고 투명 AVIF로 묶는다.
pack.py <프레임 폴더> <출력 이름> <fps> <폭:화질[,폭:화질…]> [시작 지점 0~1]
출력: <이름>.avif, <이름>-s.avif(둘째 크기, 휴대폰용), <이름>-still.png(움직임을 끈 사람이 보는 첫 장면)
환경 변수 LABEL은 휴대폰 그림 아래 간판(이름|한 줄 소개|벽돌색|글자색), ONCE는 한 번만 재생하고 마지막 장면에 멈추기, BOX는 자를 위,아래,왼,오른쪽 좌표, ROUND는 불빛을 타원으로 옅게 하기, SUB는 그 안에서 크기마다 다시 자를 왼:폭[,왼:폭]"""
import sys,glob,os,numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
HERE=os.path.dirname(os.path.abspath(__file__))
def box(dirs,step=6):
    """여러 폴더를 함께 봐서 빈 가장자리를 뺀 공통 영역을 구한다. 좌우는 가운데를 지킨다."""
    al=None
    for d in dirs:
        for f in sorted(glob.glob(d.rstrip('/')+'/*.png'))[::step]:
            a=cv2.imread(f,cv2.IMREAD_UNCHANGED)[...,3]>12;al=a if al is None else al|a
    h,w=al.shape;ys=np.where(al.any(1))[0];xs=np.where(al.any(0))[0];m=max(0,min(xs[0],w-1-xs[-1])-4)
    return max(0,int(ys[0])-6),min(h,int(ys[-1])+7),int(m),int(w-m)
def once(p):
    """되풀이 표시(elst의 첫 비트)를 색과 투명도 양쪽에서 끈다. 그러면 한 번만 재생되고 마지막 장면에서 멈춘다."""
    z=bytearray(open(p,'rb').read());e=z.find(b'elst')
    while e>0: z[e+7]&=254;e=z.find(b'elst',e+4)
    open(p,'wb').write(z)
def tips(d):
    """건물 바닥의 왼쪽 끝과 오른쪽 끝. 그림자를 빼고 재서 화면의 정렬선에 정확히 댄다."""
    s=np.max([cv2.imread(f,cv2.IMREAD_UNCHANGED)[...,3] for f in sorted(glob.glob(d+'/*.png'))[::12]],0)>=250;x=np.where(s.any(0))[0];return int(x[0]),int(x[-1])+1
if __name__=='__main__':
    d,out,fps=sys.argv[1].rstrip('/'),sys.argv[2],float(sys.argv[3]);SIZES=[tuple(int(v) for v in s.split(':')) for s in sys.argv[4].split(',')]
    start=float(sys.argv[5]) if len(sys.argv)>5 else 0;LABEL=os.environ.get('LABEL');ONCE=bool(os.environ.get('ONCE'));EDGE=float(os.environ.get('EDGE','.55'));cv2.setNumThreads(3)
    fs=sorted(glob.glob(d+'/*.png'));k0=round(start*len(fs))%len(fs);fs=fs[k0:]+fs[:k0]
    y0,y1,x0,x1=[int(v) for v in os.environ['BOX'].split(',')] if os.environ.get('BOX') else box([d])
    F=[cv2.imread(f,cv2.IMREAD_UNCHANGED)[y0:y1,x0:x1] for f in fs];n=len(F);h,w=F[0].shape[:2]
    def pre(i): a=F[i].astype(np.float32);a[...,:3]*=a[...,3:]/255;return a
    mean=sum(pre(i) for i in range(n))/n
    small=[cv2.blur(pre(i),(5,5)).round().astype(np.uint8) for i in range(n)]
    ms=cv2.blur(mean,(5,5));D=np.zeros((h,w),np.float32)
    night=d.endswith('1');lim=4.2 if night else 2.6;soft=9. if night else 6.       # 밤은 빛이 적어 잔 노이즈가 더 크다
    for i in range(n):                                                            # 앞뒤 다섯 장을 먼저 섞어야 노이즈를 움직임으로 착각하지 않는다
        D=np.maximum(D,cv2.blur(np.abs(sum(small[min(n-1,max(0,i+k)) if ONCE else (i+k)%n].astype(np.float32) for k in (-2,-1,0,1,2))/5-ms).max(-1),(5,5)))
    move=np.clip((cv2.dilate(D,np.ones((5,5)))-lim)/lim,0,1)[...,None]            # 0이면 한 바퀴 내내 멈춘 곳
    floor=(cv2.erode((np.max([f[...,3] for f in F],0)<235).astype(np.uint8),np.ones((3,3)))).astype(np.float32)   # 그림자와 불빛만 비치는 바닥
    fw=np.maximum(cv2.GaussianBlur(floor,(0,0),3.5),1e-3)[...,None]
    OFF=[k for k in list(range(-7,8))+[s*v for v in (10,14,19,25,32) for s in (-1,1)] if k and abs(k)<=n//2]
    def one(i):
        acc=pre(i);ws=np.ones((h,w,1),np.float32);si=small[i].astype(np.int16)
        for k in OFF:
            j=i+k
            if ONCE and not 0<=j<n: continue
            j%=n;df=cv2.dilate(np.abs(si-small[j]).max(-1).astype(np.float32),np.ones((3,3)));q=np.exp(-(df/soft)**2)[...,None];acc+=pre(j)*q;ws+=q
        o=acc/ws;c=1-np.clip((ws-1)/7,0,1)
        if c.max()>.05: b=cv2.bilateralFilter(np.clip(o[...,:3],0,255),5,18,2.4);o[...,:3]=o[...,:3]*(1-c*.85)+b*c*.85
        o=mean*(1-move)+o*move;b=cv2.GaussianBlur(o*floor[...,None],(0,0),3.5)/fw;return np.where(floor[...,None]>0,b,o)   # 멈춘 곳은 모든 장면이 똑같아져 다시 저장되지 않는다
    SUB=[tuple(int(v) for v in q.split(':')) for q in os.environ['SUB'].split(',')] if os.environ.get('SUB') else None
    def frame(o,W,small=False):
        if SUB: a,c=SUB[int(small)];l,q=max(0,-a),max(0,a+c-o.shape[1]);o=np.pad(o,((0,0),(l,q),(0,0)))[:,a+l:a+l+c]
        gw=o.shape[1];gh=o.shape[0];nn=gw*.05;X,Y=np.meshgrid(np.arange(gw),np.arange(gh));dd=np.clip(np.minimum(np.minimum(X,gw-1-X),np.minimum(Y,gh-1-Y))/nn,0,1);dd=(dd*dd*(3-2*dd))[...,None]
        if os.environ.get('ROUND'): rr=np.hypot((X-gw/2)/(gw/2),(Y-gh/2)/(gh/2));rr=np.clip((1.1-rr)/.34,0,1);dd=dd*(rr*rr*(3-2*rr))[...,None]          # 밤 불빛이 네모난 판처럼 보이지 않게 타원으로 옅어진다
        o=np.where(o[...,3:]<250,o*dd,o)                                              # 그림자가 그림 끝에서 네모나게 잘리지 않게 옅어진다
        W-=W%2;d=W-gw
        if abs(d)<=2: l=max(0,d//2);r=max(0,d-l);H=gh-gh%2;o=np.pad(o,((0,0),(l,r),(0,0)))[:H,:W]          # 폭이 맞으면 줄이거나 늘리지 않는다. 다시 맞추는 순간 모서리가 번진다
        else: H=round(gh*W/gw);H-=H%2;o=cv2.resize(o,(W,H),interpolation=cv2.INTER_AREA)
        al=np.clip(o[...,3:],0,255);al=np.where(al<44,al*al/44,al)
        rgb=np.where(al>0,o[...,:3]*255/np.maximum(np.clip(o[...,3:],0,255),1),0).clip(0,255)
        mk=(al[...,0]>8).astype(np.uint8);bl=cv2.blur(rgb*mk[...,None],(9,9))/np.maximum(cv2.blur(mk.astype(np.float32),(9,9)),1e-3)[...,None];rgb=np.where(mk[...,None]>0,rgb,bl)
        g=rgb.mean(-1,keepdims=True);rgb=g+(rgb-g)*(1.12 if night else 1.07);rgb=(rgb/255-.5)*(1.08 if night else 1.03)+.5;rgb*=255          # 색을 조금 진하게
        e=rgb-cv2.GaussianBlur(rgb,(0,0),.9);e*=np.clip((np.abs(e)-1.5)/3,0,1)*(al>200);rgb=(rgb+np.clip(e*EDGE,-16,16)).clip(0,255)        # 모서리만 또렷하게, 면의 잔 노이즈는 그대로 둔다
        im=Image.fromarray(np.concatenate([rgb[...,::-1],al],-1).round().clip(0,255).astype(np.uint8))
        if not (LABEL and small): return im                                           # 이름표는 휴대폰 그림에만 넣는다. PC는 옆에 벡터 글자를 따로 둔다
        # 간판은 바탕색을 스스로 가져 어느 테마에서도 읽힌다. 한 줄 소개는 양쪽 바탕에서 모두 읽히는 회색으로 쓴다
        name,desc,bg,ink=LABEL.split('|');L=round(W*.29);L-=L%2;f=lambda z,a,b:ImageFont.truetype(HERE+'/'+(a if os.path.exists(HERE+'/'+a) else b),round(W*z)*2);f1,f2=f(.09,'font.ttf','kd.ttf'),f(.093,'font5.ttf','kd5.ttf')
        b=Image.new('RGBA',(W*2,L*2),(118,128,140,0));d=ImageDraw.Draw(b);hw=d.textlength(name,font=f1)/2+W*.055;hh=W*.134
        dark=tuple(round(int(bg[k:k+2],16)*.72) for k in (1,3,5));d.rounded_rectangle([W-hw,W*.012,W+hw,W*.012+hh*2],W*.03,fill=dark);d.rounded_rectangle([W-hw,0,W+hw,hh*2-W*.012],W*.03,fill=bg);d.text((W,hh-W*.006),name,font=f1,fill=ink,anchor='mm')
        d.text((W,hh*2+W*.19),desc,font=f2,fill=(139,148,158) if night else (101,109,118),anchor='mm');b=b.resize((W,L),Image.LANCZOS)
        r=Image.new('RGBA',(W,H+L),(0,0,0,0));r.paste(im,(0,0));r.paste(b,(0,H));return r
    den=[one(i).astype(np.float16) for i in range(n)]
    for k,(W,q) in enumerate(SIZES):
        name=out+('' if k==0 else '-s')+'.avif';g=(frame(o.astype(np.float32),W,k>0) for o in den);a=next(g);(frame(den[-1].astype(np.float32),W,k>0) if ONCE else a).save(out+('' if k==0 else '-s')+'-still.png')
        a.save(name,save_all=True,append_images=g,duration=round(1000/fps),quality=q,speed=int(os.environ.get('SPEED','4')),subsampling='4:2:0',codec='aom',max_threads=3,advanced={'tune-content':'screen'})          # 색 면과 곧은 모서리가 많은 그림이라 화면용으로 맞춘다. 같은 용량에서 더 또렷하다
        if ONCE: once(name)          # 되풀이 표시를 끄면 한 번만 재생된다
        print(os.path.basename(name),n,'장',a.size,os.path.getsize(name)//1024,'KB','멈춘 곳',round(float((move<.01).mean()),2),flush=True)
