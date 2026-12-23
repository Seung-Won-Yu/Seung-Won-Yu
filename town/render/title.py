"""입체 제목. 글자를 정육면체로 세우고 차례로 뛰게 한다. title.py <wide|tall> <낮밤 0,1> <폭> <높이> <시작> <끝> <전체> <패스> <출력>"""
import sys,os,math,time
from render import *
from models import M,V,S,fill,dot
FONT=HERE+'/'+('font.ttf' if os.path.exists(HERE+'/font.ttf') else 'kd.ttf')
COL=dict(zip('저장소로지은동네',('#ff6a1f','#ffc21f','#2f7bff','#22a565','#ff6fae','#ef3b34','#8450e6','#19a7e0')))
TILT=dict(zip('저장소로지은동네',(-5,4,-3,6,-6,3,-4,5)))
SIDE=dict(zip('저장소로지은동네',('#b8400a','#c98500','#1450c4','#0f6e3f','#d23f80','#a81a1a','#5626ad','#0a74a4')))
PX=44; DEP=6; PAD=11               # 글자 크기, 두께, 양끝 굴 자리
def glyph(ch):
    """글자 하나를 기울여 그린 뒤 빈 가장자리를 뗀 칸 배열로 돌려준다."""
    k=8;f=ImageFont.truetype(FONT,PX*k);im=Image.new('L',(PX*k*2,PX*k*2),0);ImageDraw.Draw(im).text((PX*k,PX*k),ch,font=f,fill=255,anchor='mm')
    im=im.rotate(TILT[ch],Image.BICUBIC);x0,y0,x1,y1=im.getbbox();w,h=round((x1-x0)/k),round((y1-y0)/k)
    return np.array(im.crop((x0,y0,x1,y1)).resize((w,h),Image.BOX))>140
from PIL import ImageDraw,ImageFont
GL={c:glyph(c) for c in COL}
def lay(text,gap=2,space=11):
    x=0;o=[]
    for c in text:
        if c==' ': x+=space;continue
        o.append((c,x));x+=GL[c].shape[1]+gap
    return o,x-gap
def put(a,c,x,y,z,day=.02,night=1.15,sq=0):
    """앞면이 +x를 보는 글자. 앞 한 겹은 밝게 두어 획이 또렷하다. sq는 뛰기 전후로 눌리는 칸 수"""
    g=GL[c]
    if sq: g=np.delete(g,[round(g.shape[0]*k) for k in (.3,.6)[:sq]],0)
    h,w=g.shape;m=M(COL[c],day,night,f=.05,r=.3);d=M(SIDE[c],0,.18)
    for r in range(h):
        for q in np.nonzero(g[r])[0]: a[x-DEP:x-1,y+q,z+h-1-r]=d;a[x-1,y+q,z+h-1-r]=m
def hop(p,amp=9,d=.1):
    """기차가 지나간 뒤 흐른 시간 p(0~1)에 맞춰 (높이, 눌림). 움츠렸다 뛰고, 내려앉아 한 번 작게 튄다."""
    p%=1
    if p>.975: return 0,1 if p<.988 else 2
    if p<d: q=p/d;return round(4*amp*q*(1-q)),0
    if p<d+.02: return 0,2
    if p<d+.07: q=(p-d-.02)/.05;return round(8*q*(1-q)),0
    return 0,0
def when(y,n,t0): return ((y+12)/(n+90)-t0)%1             # 기차 머리가 y를 지나는 때
def loco(a,x,u,z=0,lo=0,hi=999):
    """왼쪽 굴에서 나와 오른쪽 굴로 들어가는 기차"""
    def b(y0,y1,z0,z1,m,w=2.5):
        y0,y1=max(lo,round(u+y0)),min(hi,round(u+y1))
        if y1>y0: a[max(0,round(x-w)):round(x+w),y0:y1,z+z0:z+z1]=m
    rd,yl,k,wh=M('#e5322d',f=.06),M('#ffc53a'),M('#2b2f37'),M('#fbf7ee');sk=M('#f0c09a')
    b(-6,8,1,3,k);b(-1,7,3,8,rd);b(-6,-1,3,12,rd);b(-7,0,12,13,yl,3);b(-5,-2,7,10,M('#d7dce3',.05,3),2.6);b(3,5,8,11,k,1);b(7,8,4,6,M('#fff1c0',1,9),1);b(7,8,1,3,yl,2.5)
    for w0 in (-4,4): b(w0-1,w0+1,0,2,M('#59616f'),3)
    for i,(c,h1,h2) in enumerate((('#2f7bff','#2a2020','#6b3a1c'),('#ffc53a','#e8c15a','#2a2020'),('#2ea56e','#6b3a1c','#20262f'),('#ff6fae','#20262f','#e8c15a'))):
        s=-15-i*15;b(s-6,s+6,1,2,k);b(s-6,s+6,2,5,M(c));b(s-6,s+6,5,6,wh);b(s+6,s+9,2,3,k,1)
        for w0 in (-3,3):
            b(s+w0-1,s+w0+1,0,2,M('#59616f'),3)
            hh=h1 if w0>0 else h2;b(s+w0-1.5,s+w0+1.5,6,9,sk,1.5);b(s+w0-1.5,s+w0+1.5,8,10,M(hh),1.5)
def tunnel(a,x,y0,y1,z=0):
    st,st2,gr=M('#8d97a8'),M('#aab3c2'),M('#58a64a')
    a[x-7:x+7,y0:y1,z:z+18]=st;a[x-4:x+4,y0:y1,z:z+15]=0
    a[x-6:x+6,y0:y1,z+18:z+19]=gr;a[x-4:x+4,y0:y1,z+19:z+20]=gr
    for k in range(0,18,4): a[x+6:x+7,y0+(k//4%2):y1:3,z+k:z+k+2]=st2
def smoke(a,x,u,t,z=11,lo=0,hi=999):
    for k in range(3):
        q=(t*8+k/3)%1;y=u+4-q*14;r=1+q*2
        if lo+3<y<hi-3: fill(a,lambda p,c,d:(p-x)**2+(c-y)**2+(d-z-q*8)**2<=r*r*(1 if q<.8 else (1-q)/.2),M('#ffffff',.1,.4),(x-4,y-4,z+q*8-4),(x+5,y+5,z+q*8+5))
def props(a,t,L,x):
    """글자 위와 앞에서 노는 주민들"""
    v=V(a,0,0,0,a.shape[:2]);return v
def wide(t):
    L,w=lay('저장소로 지은 동네');L=[(c,x+PAD) for c,x in L];n=w+2*PAD;a=np.zeros((58,n,72),np.uint16);bx=24
    TK={c:when(x+GL[c].shape[1]/2,n,.42) for c,x in L}
    for c,x in L: h_,sq=hop(t-TK[c]);put(a,c,bx,x,h_,sq=sq)
    at={c:(x,GL[c].shape) for c,x in L}
    v=V(a,0,0,0,a.shape[:2])
    def on(c,dy,k,top,hair,col=None):
        x,(h,g)=at[c];y=x+dy;z=h-int(np.nonzero(GL[c][:,dy+1])[0].min());z+=max(hop(t-TK[c])[0],hop(t-TK[c]-.012,13,.13)[0])   # 글자보다 높이 떴다가 조금 늦게 내린다
        v2=V(a,0,0,z,a.shape[:2]);v2.man(bx-5,y,0,top,hair=hair)
    on('저',5,0,'#1f6bf2','#2a2020');on('로',14,3,'#ffc53a','#6b3a1c');on('동',14,6,'#2ea56e','#e8c15a')
    # 선로와 굴
    rx=44;T0=9
    for w0 in (-2,2): a[rx+w0:rx+w0+1,:,0]=M('#59616f',f=.2,r=.3)
    for y in range(1,n,4): a[rx-4:rx+5,y:y+2,0]=np.where(a[rx-4:rx+5,y:y+2,0]>0,a[rx-4:rx+5,y:y+2,0],M('#a9845a'))
    u=-12+(n+90)*((t*1.0+.42)%1);loco(a,rx,u,1,T0-2,n-T0+2);tunnel(a,rx,0,T0,1);tunnel(a,rx,n-T0,n,1);smoke(a,rx,u,t,13,T0,n-T0)
    return a
def tall(t):
    L1,w1=lay('저장소로');L2,w2=lay('지은 동네');n=max(w1,w2)+2*PAD;a=np.zeros((58,n,124),np.uint16);bx=24;h2=max(GL[c].shape[0] for c,_ in L2);z1=h2+3
    for k,(c,x) in enumerate(L2): put(a,c,bx,x+(n-w2)//2,0)
    a[bx-DEP-1:bx+1,4:n-4,z1-1:z1+2]=M('#c98a4a');a[bx-DEP-1:bx+1,4:n-4:9,z1-1:z1+2]=M('#b0763b')
    TK={}
    for c,x in L1: x+=(n-w1)//2;TK[c]=when(x+GL[c].shape[1]/2,n,.45);h_,sq=hop(t-TK[c],7);put(a,c,bx,x,z1+2+h_,sq=sq)
    rx=44;T0=8
    for w0 in (-2,2): a[rx+w0:rx+w0+1,:,0]=M('#59616f',f=.2,r=.3)
    for y in range(1,n,4): a[rx-4:rx+5,y:y+2,0]=np.where(a[rx-4:rx+5,y:y+2,0]>0,a[rx-4:rx+5,y:y+2,0],M('#a9845a'))
    u=-12+(n+90)*((t+.45)%1);loco(a,rx,u,1,T0-2,n-T0+2);tunnel(a,rx,0,T0,1);tunnel(a,rx,n-T0,n,1);smoke(a,rx,u,t,13,T0,n-T0)
    g=GL['저'];x=dict(L1)['저']+(n-w1)//2+6;zs=z1+2+g.shape[0]-int(np.nonzero(g[:,7])[0].min())+max(hop(t-TK['저'],7)[0],hop(t-TK['저']-.012,11,.13)[0]);V(a,0,0,zs,a.shape[:2]).man(bx-5,x,0,'#1f6bf2',hair='#2a2020')
    return a
if __name__=='__main__':
    kind=sys.argv[1];nts=[int(v) for v in sys.argv[2].split(',')];w,k0,k1,F,P=[int(v) for v in sys.argv[3:8]];out=sys.argv[8];E=17
    with R() as r:
        t0=time.time()
        for k in range(k0,k1):
            a=globals()[kind](k/F);X,Y,Z=a.shape;half=Y/2;e=math.radians(E);top=Z*math.cos(e)-(-X/2+18)*math.sin(e)*0;H_=(Z*math.cos(e)+X*math.sin(e))/2;h=round(w*H_/half)
            for nt in nts:
                im=r.shot(a,[],w,h,nt,(X/2,Y/2,Z/2),half,elev=E,yaw=0,passes=round(P*1.6) if nt else P,seed=k)
                os.makedirs(f'{out}/{kind}{nt}',exist_ok=True);Image.fromarray(im).save(f'{out}/{kind}{nt}/{k:03d}.png',compress_level=1)
        print(kind,w,h,Y,Z,round(time.time()-t0,1),flush=True)
    os._exit(0)
