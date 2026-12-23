"""입체 제목. 글자를 정육면체로 세우고 차례로 뛰게 한다. title.py <wide|tall> <낮밤 0,1> <한 칸 픽셀> <시작> <끝> <전체> <패스> <출력>"""
import sys,os,math,time
from render import *
import models
from models import M,V,S,fill,dot,ease
models.H=150                       # 건물 한 채보다 높이 쌓는다
FONT=HERE+'/'+('font.ttf' if os.path.exists(HERE+'/font.ttf') else 'kd.ttf')
COL=dict(zip('나의놀이터',('#ff6a1f','#ffc21f','#2f7bff','#22a565','#ff6fae')))
TILT=dict(zip('나의놀이터',(-5,4,-2,6,-5)))
SIDE=dict(zip('나의놀이터',('#b8400a','#c98500','#1450c4','#0f6e3f','#d23f80')))
PX=50; DEP=6; PAD=10               # 글자 크기, 두께, 양끝 굴 자리
TALL=dict(놀=1.1);SEMI=dict(놀=HERE+'/font6.ttf')      # 획이 많은 글자는 조금 늘이고 한 단계 얇은 글꼴을 써서 획 사이를 벌린다
def glyph(ch):
    """글자 하나를 기울여 그린 뒤 빈 가장자리를 뗀 칸 배열로 돌려준다."""
    k=8;f=ImageFont.truetype(SEMI.get(ch,FONT),PX*k);im=Image.new('L',(PX*k*2,PX*k*2),0);ImageDraw.Draw(im).text((PX*k,PX*k),ch,font=f,fill=255,anchor='mm')
    im=im.resize((im.width,round(im.height*TALL.get(ch,1)))).rotate(TILT[ch],Image.BICUBIC);x0,y0,x1,y1=im.getbbox();w,h=round((x1-x0)/k),round((y1-y0)/k)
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
def brush(a,z=0): return V(a,0,0,z,a.shape[:2])
def rider(v,x,y,z,top,hair,leg='#2b3345'):
    """앉은 아이. 다리는 앞으로 뻗는다."""
    sk=M('#f0c09a');h=M(hair);v.b(x-1,y-1,z,x+1,y+2,z+4,M(top));v.b(x-1,y+1,z,x+1,y+4,z+1,M(leg));v.b(x-1,y-1,z+4,x+2,y+2,z+7,sk);v.b(x-1,y-1,z+6,x+2,y+2,z+8,h);v.b(x-1,y-1,z+5,x,y+2,z+7,h)
def swing(a,x,y,t,z=0):
    """나뭇가지에 매단 그네. y는 줄기 자리이고 그네는 오른쪽에서 흔들린다."""
    v=brush(a,z);br=M('#8a5a36',0,.12);b2=M('#6b4228');g=[M(c,0,.16) for c in ('#3f9a4d','#55b45f','#2f8340')]
    v.f(lambda p,q,r:(p-x)**2+(q-y+.05*r)**2<=(3.1-.03*r+2.2*np.exp(-r/2.2))**2,br,(x-7,y-7,0),(x+7,y+7,36));v.b(x+2,y-1,4,x+4,y,30,b2);v.b(x+2,y+1,12,x+4,y+2,22,b2)
    v.seg((x,y,25),(x+3,y+20,33),1.7,br);w=.5*math.sin(2*math.pi*t)
    for p,q,r,k,c in ((-2,-5,41,8.5,2),(0,4,45,9.5,0),(2,-3,48,7,1),(3,9,41,6,1),(-3,13,43,6.5,2),(2,19,38,5,0),(4,1,40,5.5,1)): v.sph(x+p,y+q+w*(r-38)*.12,r,k,g[c],(1,1,.86))
    for p,q,r in ((9,-2,43),(7,8,39),(8,3,49),(6,19,38)): v.sph(x+p,y+q,r,1.5,M('#ef3b34',.05,.4))
    th=math.radians(27)*math.sin(2*math.pi*3*t);L=22;h=31;yc=y+14;sy,sz=yc+L*math.sin(th),h-L*math.cos(th)
    for e in (1.5,5.5): v.seg((x+e,yc,h),(x+e,sy,sz),.55,M('#e8dcc0'))
    v.b(x+1,sy-2,sz-1,x+6,sy+3,sz,M('#ef3b34'));rider(v,x+3.5,sy,sz,'#19a7e0','#2a2020')
def seesaw(a,x,y,t,z=0,l=15):
    v=brush(a,z);th=math.radians(17)*max(-1,min(1,1.5*math.sin(2*math.pi*3*t)));c,s_=math.cos(th),math.sin(th);h=8
    v.f(lambda p,q,r:(abs(q-y)<=(h-r)*.62+.6)&(abs(p-x)<=2.5),M('#8450e6',0,.4),(x-3,y-6,0),(x+3,y+6,h))
    for e in (-1,1): v.seg((x+e,y-l*c,h-l*s_),(x+e,y+l*c,h+l*s_),1.1,M('#ffc21f',0,.4,f=.08))
    for e,top,hair in ((-1,'#22a565','#6b3a1c'),(1,'#ef3b34','#2a2020')):
        q=(l-3)*e;yy,zz=y+q*c,h+q*s_+1.4;v.seg((x,yy-e*3.4,zz),(x,yy-e*3.4,zz+3),.6,M('#ef3b34'));hh=M(hair)
        v.b(x-1,yy-1,zz,x+1,yy+2,zz+4,M(top));v.b(x-1,yy-1,zz+4,x+2,yy+2,zz+7,M('#f0c09a'));v.b(x-1,yy-1,zz+6,x+2,yy+2,zz+8,hh)
def chute(p,y,h):
    """미끄럼틀 위 p(0~1) 지점의 자리. 위에서 급하고 끝에서 눕는다."""
    return y+27*p,2.2+(h-2.2)*(1-ease(p,-.12,1.02,1.7))
def slide(a,x,y,t,z=0,h=31):
    """왼쪽 사다리로 올라가 오른쪽으로 미끄러져 내려온다."""
    v=brush(a,z);bl=M('#2f7bff',0,.45,f=.08);yl=M('#ffc21f',0,.4,f=.08);rd=M('#ef3b34',0,.45,f=.08);wh=M('#fbf7ee')
    for q in (-5,4):
        for e in (0,9): v.b(x+q,y+e,0,x+q+2,y+e+2,h+(13 if q<0 else 9),rd)
    for k in range(3,h,4): v.b(x-4,y-1,k,x+5,y+1,k+1.4,wh)
    v.b(x-5,y,h-1,x+6,y+11,h+1,yl);v.f(lambda p,q,r:(r-h-9)<=(6-abs(q-y-5.5))*.95,bl,(x-6,y-2,h+9),(x+7,y+13,h+16))
    for k in range(56):
        p=k/55;yy,zz=chute(p,y+10,h);v.b(x-4,yy,zz-1.6,x+5,yy+1,zz,yl)
        for q in (-5,4): v.b(x+q,yy,zz-1.6,x+q+1.6,yy+1,zz+2.4,rd)
    for p0,top,hair in ((0,'#ff6a1f','#2a2020'),(.34,'#22a565','#6b3a1c'),(.67,'#ff6fae','#e8c15a')):
        q=(t+p0)%1
        if q<.4: v.man(x-1,y-4,min(h-3,round(h*q/.4/2)*2),top,hair=hair)
        elif q<.5: v.man(x-1,y+3+round(4*(q-.4)/.1),h+1,top,hair=hair)
        elif q<.66: yy,zz=chute(((q-.5)/.16)**1.5,y+10,h);rider(v,x,yy,zz,top,hair)
        else: k=(q-.66)/.34;v.man(x-11,y+38-round(43*k),round(2*abs(math.sin(k*math.pi*7))),top,hair=hair,step=int(k*14)%2)      # 뒤로 돌아 다시 줄을 선다
def track(a,n,T0,u,t,rx=44):
    for w0 in (-2,2): a[rx+w0:rx+w0+1,:,0]=M('#59616f',f=.2,r=.3)
    for y in range(1,n,4): a[rx-4:rx+5,y:y+2,0]=np.where(a[rx-4:rx+5,y:y+2,0]>0,a[rx-4:rx+5,y:y+2,0],M('#a9845a'))
    loco(a,rx,u,1,T0-2,n-T0+2);tunnel(a,rx,0,T0,1);tunnel(a,rx,n-T0,n,1);smoke(a,rx,u,t,13,T0,n-T0)
def stand(a,at,TK,t,c,dy,top,hair,bx,z0=0,amp=9):
    """글자 위에 선 아이. 글자보다 높이 떴다가 조금 늦게 내린다."""
    x,(h,g)=at[c];z=z0+h-int(np.nonzero(GL[c][:,dy+1])[0].min());z+=max(hop(t-TK[c],amp)[0],hop(t-TK[c]-.012,amp+4,.13)[0]);brush(a,z).man(bx-5,x+dy,0,top,hair=hair)
def wide(t):
    A,wa=lay('나의');B,wb=lay('놀이터');SW,SS,SL=34,33,38;x0=PAD+SW;x1=x0+wa+SS;n=x1+wb+SL+PAD
    L=[(c,x+x0) for c,x in A]+[(c,x+x1) for c,x in B];a=np.zeros((58,n,74),np.uint16);bx=24
    TK={c:when(x+GL[c].shape[1]/2,n,.42) for c,x in L}
    swing(a,17,PAD+6,t);seesaw(a,24,x0+wa+SS//2,t);slide(a,20,x1+wb+4,t)
    for c,x in L: h_,sq=hop(t-TK[c]);put(a,c,bx,x,h_,sq=sq)
    at={c:(x,GL[c].shape) for c,x in L};stand(a,at,TK,t,'의',14,'#1f6bf2','#2a2020',bx);stand(a,at,TK,t,'놀',20,'#ffc53a','#6b3a1c',bx)
    track(a,n,9,-12+(n+90)*((t*1.0+.42)%1),t)
    return a
def tall(t):
    L1,w1=lay('나의');L2,w2=lay('놀이터');SW=36;n=w2+2*PAD+4;a=np.zeros((58,n,134),np.uint16);bx=24;h2=max(GL[c].shape[0] for c,_ in L2);z1=h2+3;o1=(n-w1-SW)//2
    for c,x in L2: put(a,c,bx,x+(n-w2)//2,0)
    a[bx-DEP-6:bx+4,4:n-4,z1-1:z1+2]=M('#c98a4a');a[bx-DEP-6:bx+4,4:n-4:9,z1-1:z1+2]=M('#b0763b')
    TK={};at={}
    for c,x in L1: x+=o1;TK[c]=when(x+GL[c].shape[1]/2,n,.45);at[c]=(x,GL[c].shape);h_,sq=hop(t-TK[c],7);put(a,c,bx,x,z1+2+h_,sq=sq)
    swing(a,17,o1+w1+12,t,z1+2)
    stand(a,at,TK,t,'의',14,'#1f6bf2','#2a2020',bx,z1+2,7);track(a,n,8,-12+(n+90)*((t+.45)%1),t)
    return a
if __name__=='__main__':
    # 블록 한 칸이 정확히 px 픽셀이 되게 그린다. 모서리가 픽셀 사이에 걸리지 않아 흐려지지 않는다. 깊이 한 칸은 wide 1.5픽셀, tall 2픽셀
    kind=sys.argv[1];nts=[int(v) for v in sys.argv[2].split(',')];px,k0,k1,F,P=[int(v) for v in sys.argv[3:8]];out=sys.argv[8];dp=dict(wide=1.5,tall=2.)[kind];E=math.atan(dp/px)
    with R() as r:
        t0=time.time()
        for k in range(k0,k1):
            a=globals()[kind](k/F);X,Y,Z=a.shape;w=px*Y;h=math.ceil((Z*px+X*dp)/2)*2;zc=Z//2
            for nt in nts:
                im=r.shot(a,[],w,h,nt,(28,Y/2,zc),Y/2,elev=math.degrees(E),yaw=0,passes=round(P*1.6) if nt else P,seed=k,aw=1.,flat=math.cos(E))
                os.makedirs(f'{out}/{kind}{nt}',exist_ok=True);Image.fromarray(im).save(f'{out}/{kind}{nt}/{k:03d}.png',compress_level=1)
        print(kind,w,h,Y,Z,round(time.time()-t0,1),flush=True)
    os._exit(0)
