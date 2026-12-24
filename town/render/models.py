"""저장소 동네의 모형. 칸 하나는 36x36 복셀이고 +x는 화면 왼쪽 아래, +y는 오른쪽 아래를 향한다."""
import math, numpy as np
from PIL import Image, ImageDraw, ImageFont
T=36; G=4; H=48; B=6           # 칸, 길, 높이, 받침 두께
FN=1                          # 칸 하나를 몇 개로 쪼개 그릴지. 자리와 크기는 언제나 원래 칸으로 적는다
PAL=[None]; KEY={}
def M(c,day=0.,night=0.,f=0.,r=.4,metal=0.):
    k=(c,day,night,f,r,metal)
    if k not in KEY:
        KEY[k]=len(PAL); PAL.append(k)
    return KEY[k]
def lin(h):
    h=h.lstrip('#'); return [((int(h[i:i+2],16)/255+.055)/1.055)**2.4 if int(h[i:i+2],16)>10 else int(h[i:i+2],16)/255/12.92 for i in (0,2,4)]
def paint(v,lo,hi,fn,m):
    x,y,z=np.meshgrid(*[(np.arange(l,h)+.5)/FN for l,h in zip(lo,hi)],indexing='ij',sparse=True);k=np.broadcast_to(fn(x,y,z),v.shape)
    if callable(m): q=np.broadcast_to(m(x,y,z),v.shape);k=k&(q>0);v[k]=q[k]
    else: v[k]=m
class V:
    """칸 하나를 그리는 붓"""
    def __init__(s,a,ox,oy,oz,n=(T,T)): s.a=a;s.o=(ox,oy,oz);s.n=n;s.q=[]
    def b(s,x0,y0,z0,x1,y1,z1,m):
        c=[max(0,min(n*FN,int(round(v*FN)))) for v,n in ((x0,s.n[0]),(x1,s.n[0]),(y0,s.n[1]),(y1,s.n[1]),(z0,H),(z1,H))];o=[v*FN for v in s.o]
        s.a[o[0]+c[0]:o[0]+c[1],o[1]+c[2]:o[1]+c[3],o[2]+c[4]:o[2]+c[5]]=m
    def f(s,fn,m,lo=(0,0,0),hi=None):
        """fn(x,y,z)가 참인 곳을 칠한다. m은 재질이거나, 자리마다 재질을 돌려주는 함수(0은 비움)"""
        lim=[s.n[0]*FN,s.n[1]*FN,min(H*FN-1,s.a.shape[2]-s.o[2]*FN)];hi=[v/FN for v in lim] if hi is None else hi
        lo=[max(0,int(v*FN)) for v in lo];hi=[min(k,int(math.ceil(v*FN))) for v,k in zip(hi,lim)]
        if any(h<=l for h,l in zip(hi,lo)):return
        paint(s.a[tuple(slice(o*FN+l,o*FN+h) for o,l,h in zip(s.o,lo,hi))],lo,hi,fn,m)
    def sph(s,x,y,z,r,m,sq=(1,1,1)):
        rx,ry,rz=[r*k for k in sq];s.f(lambda a,b,c:((a-x)/rx)**2+((b-y)/ry)**2+((c-z)/rz)**2<=1,m,(x-rx,y-ry,z-rz),(x+rx+1,y+ry+1,z+rz+1))
    def cyl(s,x,y,z0,z1,r,m,r1=None):
        r1=r if r1 is None else r1;R=max(r,r1)
        s.f(lambda a,b,c:(a-x)**2+(b-y)**2<=(r+(r1-r)*(c-z0)/max(z1-z0,1e-6))**2,m,(x-R,y-R,z0),(x+R+1,y+R+1,z1))
    def seg(s,p,q,r,m):
        p,q=np.array(p,float),np.array(q,float);d=q-p;L=max((d*d).sum(),1e-6)
        def fn(x,y,z):
            k=np.clip(((x-p[0])*d[0]+(y-p[1])*d[1]+(z-p[2])*d[2])/L,0,1)
            return (x-p[0]-k*d[0])**2+(y-p[1]-k*d[1])**2+(z-p[2]-k*d[2])**2<=r*r
        s.f(fn,m,np.minimum(p,q)-r-1,np.maximum(p,q)+r+1)
    def quad(s,o,u,v,tex,e=(0,0),sub=None): s.q.append(dict(o=[a+b for a,b in zip(o,s.o)],u=u,v=v,tex=tex,e=e,sub=sub))
    def ground(s,m,edge=None):
        s.b(0,0,0,s.n[0],s.n[1],1,m)
        if edge:
            n=s.n[0];s.b(0,0,0,n,1,1,edge);s.b(0,0,0,1,n,1,edge);s.b(n-1,0,0,n,n,1,edge);s.b(0,n-1,0,n,n,1,edge)
    def man(s,x,y,z,top,leg='#2b3345',hair='#2a2020',skin='#f0c09a',step=0):
        a=1 if step else 0
        s.b(x,y,z,x+2,y+1,z+2,M(leg));s.b(x,y+2,z,x+2,y+3,z+2,M(leg))
        if step: s.b(x+1,y,z,x+3,y+1,z+1,M(leg))
        s.b(x,y,z+2,x+2,y+3,z+5,M(top));s.b(x-.0,y,z+5,x+3,y+3,z+8,M(skin));s.b(x,y,z+7,x+3,y+3,z+9,M(hair));s.b(x,y,z+6,x+1,y+3,z+8,M(hair))
W='#f5f2ea'; INK='#1b2130'
S=lambda t,k=1,p=0:math.sin(2*math.pi*(t*k+p))
def pulse(t,a,b): return a<=t%1<b
def ease(t,a,b,k=2.):
    """a에서 b까지 0에서 1로 천천히 출발해 천천히 멈춘다."""
    p=min(1,max(0,(t-a)/(b-a)));return p**k/(p**k+(1-p)**k)
def tree(s,x,y,z=1,h=9,r=4,c='#4f9a4a',c2='#66b058'):
    s.b(x,y,z,x+1,y+1,z+h-r,M('#6b4a34'));s.sph(x+.5,y+.5,z+h-1,r,M(c));s.sph(x+1.2,y-.2,z+h+.4,r*.62,M(c2))
def pine(s,x,y,h,c='#1f5a4a',c2='#2b7159'):
    s.cyl(x,y,1,4,1.1,M('#4a3427'));n=3
    for i in range(n):
        z=3+i*(h-4)/n;s.cyl(x,y,z,z+(h-4)/n+2,(4.6-i*1.15)*h/20+.6,M(c if i%2==0 else c2),.4)

def pocket(s,t):
    s.ground(M('#9dbbe6'),M('#84a6d8'))
    d=M('#14171d',f=.05,r=.25);s.b(12,3,1,24,11,2,d);s.b(16,5,2,20,7,11,d);s.b(1,6,9,35,9,31,d)
    # 창을 끌어다 놓고, 새로고침으로 화면이 깜빡여도 창은 놓은 자리에 그대로 있다
    k=ease(t,.06,.2)-ease(t,.8,.94);blink=pulse(t,.47,.505);gone=pulse(t,.47,.53)
    s.quad((34,9.03,10),(-32,0,0),(0,0,19.6),'desk',(1.9,2.8) if blink else (1.0,1.6))
    if not gone: s.quad((30-13*k,9.25,12.4+4.4*k),(-13,0,0),(0,0,9.6),'app',(.95,1.7))
    key=M('#f7f8fa');s.b(9,17,1,31,27,2,M('#8d99ab'));typing=pulse(t,.25,.45) or pulse(t,.56,.78)
    for i in range(7):
        for j in range(3):
            dn=typing and (i*5+j*3+int(t*36))%9==0;s.b(10+i*3,18+j*3,2,12+i*3,20+j*3,2 if dn else 3,key if (i,j)!=(0,2) else M('#1f7bff'))
            if dn: s.b(10+i*3,18+j*3,1,12+i*3,20+j*3,2,M('#c9d3e2'))
    mx=3+round(4*(ease(t,.03,.17)-ease(t,.77,.91)));s.b(mx-1,18,1,mx+3,24,3,key);s.b(mx+1,18,3,mx+2,20,4,M('#1f7bff'))
    s.cyl(31.5,31,1,6,2.6,M('#ff8a3c'));s.cyl(31.5,31,5,6,1.8,M('#4a2c1c'));s.man(13,30,1+(1 if pulse(t,.55,.58) else 0),'#1f7bff')
def rune(s,t):
    s.ground(M('#2c5b48'),M('#234a3b'))
    for x,y,h in [(5,5,27),(14,4,31),(5,15,24),(4,26,22),(24,4,25),(31,6,20),(12,12,18)]: pine(s,x,y,h)
    st=M('#8a8f98');st2=M('#737985')
    s.b(13,12,1,17,15,18,st);s.b(13,28,1,17,31,18,st);s.b(13,12,17,17,31,21,st2);s.b(12,11,20,18,32,22,st);s.b(17,20,18,18,23,20,M('#ffb13d',.6,6))
    fl=[M('#ffb13d',1.2,9),M('#ff7a2a',1.2,7)]
    s.cyl(29,8,1,2,3.4,st2);h=max(5,6+1.6*S(t,3)+S(t,5));s.cyl(29,8,2,2+h,2.4,fl[1],.3);s.cyl(30,8.6,2,1+h*.7,1.6,fl[0],.2)
    # 잿빛 검사: 칼을 뒤로 젖혔다가 앞으로 크게 벤다. 한 바퀴에 두 번, 간격은 다르게
    q=next(((t-a) for a in (.08,.5) if 0<=t-a<.4),None);wind=0 if q is None else ease(q,0,.075)-ease(q,.075,.085);cut=0 if q is None else ease(q,.08,.115)-ease(q,.27,.38)
    z=1+(1 if q is not None and .085<=q<.12 else 0);x,y=25+(2 if cut>.5 else 0),18;sk=M('#eab58c');hr=M('#d4d0cc');hd=M('#aaa5a3');gr=M('#1c6f69');gd=M('#15544f')
    s.b(x,y+1,1,x+3,y+4,5,M('#4a3a30'));s.b(x,y+6,1,x+3,y+9,5,M('#4a3a30'));s.b(x,y+1,z+4,x+4,y+9,z+9,M('#e2d3b6'));s.b(x,y+1,z+5,x+5,y+9,z+6,M('#7a5330'));s.b(x+4,y+4,z+5,x+5,y+6,z+6,M('#ffc04d',.2,3))
    s.b(x-2,y,z+2,x,y+10,z+10,gd);s.b(x-1,y,z+8,x+4,y+10,z+10,gr);s.b(x+4,y+4,z+8,x+5,y+6,z+10,M('#ffb13d',.4,4))
    s.b(x-1,y,z+10,x+6,y+10,z+18,sk);s.b(x-2,y-1,z+12,x+3,y+11,z+19,hd);s.b(x-1,y-1,z+17,x+7,y+11,z+20,hr);s.b(x+0,y+1,z+20,x+5,y+9,z+21,hr);s.b(x+1,y+3,z+21,x+3,y+6,z+23,hr)
    for k,l in ((0,4),(1,3),(3,2),(4,3),(5,2),(8,2),(9,4)): s.b(x+6,y+k,z+17-l+1,x+7,y+k+1,z+18,hr)
    s.b(x+3,y-1,z+12,x+6,y,z+18,hr);s.b(x+3,y+10,z+12,x+6,y+11,z+18,hr)
    for k in (2,7): s.b(x+6,y+k,z+12,x+7,y+k+1,z+14,M('#8a3a0c'));s.b(x+6,y+k,z+14,x+7,y+k+1,z+15,M('#2a1810'))
    s.b(x+6,y+4,z+11,x+7,y+6,z+12,M('#c98560'))
    def aim(c,w): v=np.array([.12,.2,.97])*(1-w)+np.array([-.75,.35,.55])*w;e=np.array([.62,-.72,.12]);v=v*(1-c)+e*c+np.array([.7,.1,.25])*(c*(1-c)*3);return v/np.linalg.norm(v)
    hand=np.array([x+5,y+11-7*cut,z+7.5]);d=aim(cut,wind);gold=M('#ffc04d',.2,3,f=.12,r=.2)
    s.b(x+3,y+9,z+5,x+6,y+12,z+8,sk) if cut<.5 else s.b(x+4,y+4,z+6,x+7,y+8,z+8,sk);s.seg(hand,hand+d*11,1.25,gold);p_=np.cross(d,[0,0,1]);p_/=max(np.linalg.norm(p_),1e-6);s.seg(hand+d*1.6-p_*2,hand+d*1.6+p_*2,.8,M('#b57a1f'))
    if q is not None and .085<=q<.21:                      # 칼이 지나간 자리에 남는 초승달. 보는 쪽으로 당겨 몸에 가리지 않게 한다
        f=(q-.085)/.125;c0=np.array([x+3,y+5,z+8])+7*np.array([.565,.565,.6]);R0=np.array([-.707,.707,0]);U0=np.array([-.425,-.425,.8])
        for k in np.linspace(max(0,f*1.35-.35),min(1,f*4),60):
            g=math.radians(80-235*k);w=2.6*math.sin(math.pi*min(1,.12+k*.88))*(1-f*.55)
            for r_ in np.arange(12-w,12.01,.7): s.sph(*(c0+r_*(math.cos(g)*R0+math.sin(g)*U0)),.62,M('#fff0b8',1.2,10) if r_>11 else M('#ffc04d',.9,7))
    fox(s,8,30,t)
def rift(s,t):
    s.ground(M('#c9a873'),M('#b08f5c'))
    n=s.n[0];wa=M('#1d6f94',f=.06,r=.08);wb=M('#3b93b4',f=.06,r=.08);o=s.o
    s.b(0,23,0,n,n,1,wa)
    for i in range(0,n,2):
        for j in range(24,n,3):
            if math.sin(i*.55+j*.9+2*math.pi*t)>.72: s.b(i,j,0,i+2,j+1,1,wb)
    s.b(0,21,0,n,23,2,M('#6b5136'));[s.b(i,21,1,i+1,23,3,M('#4c3826')) for i in range(2,n,8)]
    c=M('#e4682a');c2=M('#b94e1c')
    for x in (4,12):
        for y in (4,12): s.b(x,y,1,x+2,y+2,20,c)
    s.b(4,4,19,14,14,21,c2);s.b(4,4,10,14,5,11,c);s.b(4,4,10,5,14,11,c);s.b(6,6,21,12,12,27,c);s.b(12,7,23,13,11,26,M('#bfe6ff',.1,4))
    s.b(8,0,27,10,35,28,c);s.b(8,2,31,10,33,32,c2);[s.b(8,q,28,10,q+1,31,c) for q in range(2,35,5)];s.b(8,0,24,10,3,27,M('#4b5160'))
    # 줄이 먼저 움직이고 컨테이너는 조금 늦게 따라온다
    y=29+1.6*S(t-.03);yr=29+1.6*S(t);z=11+3*S(t,1,.25);s.seg((9,30,27),(9,(y+yr)/2,(z+32)/2),.9,M('#2b2b30'));s.seg((9,(y+yr)/2,(z+32)/2),(9,y,z+5),.9,M('#2b2b30'));s.b(7,y-1,z+5,11,y+1,z+6,M('#4b5160'))
    s.b(5,y-3,z,13,y+3,z+5,M('#2f6fd0'));s.b(5,y-1,z,13,y,z+5,M('#2458a8'))
    for (x,y,k) in [(16,3,0),(16,8,0),(16,5,5),(4,16,0)]: s.b(x,y,1+k,x+5,y+5,6+k,M('#7c7438'));s.b(x+4,y+2,1+k,x+5,y+3,6+k,M('#ffc53a'))
    s.b(18,8,11,19,9,20,M('#d8d8d8'));w=1 if S(t,2)>0 else 0;s.b(18,9,16,19,13,20,M('#ffc53a'));s.b(18,13,16+w,19,16,19+w,M('#ffc53a'))
    duck(s,17,28,t)
    # 마르코: 달려 나가며 세 발씩 끊어 쏜다
    x,y=27,8;st=S(t,3)>0;fire=pulse(t*2,.12,.62);kick=1 if fire and pulse(t*18,0,.4) else 0
    s.b(x,y+(0 if st else 1),1,x+3,y+2,5,M('#8b6b3e'));s.b(x,y+(4 if st else 3),1,x+3,y+6,5,M('#8b6b3e'));s.b(x,y,5,x+4,y+6,11,M('#a5281e'));s.b(x+3,y+1,6,x+4,y+5,10,M('#e9b184'))
    s.b(x-1,y,11,x+4,y+6,16,M('#e9b184'));s.b(x-1,y-1,14,x+5,y+6,16,M('#c8202a'));s.b(x-1,y-1,16,x+4,y+6,19,M('#f3c33c'));s.b(x,y-3,14,x+1,y-1,15,M('#c8202a'));s.b(x+4,y+4,12,x+5,y+5,14,M(INK))
    s.b(x+4,y+3-kick,8,x+6,y+13-kick,10,M('#3a3f48',f=.2,r=.3))
    for h_ in (0,.5):
        for k in range(3):
            p=((t-h_-.07-k*.075)%1)/.16
            if 0<=p<1: yy=y+14+p*16;s.b(x+4,yy,8,x+6,yy+3,9,M('#ffd35a',1.5,10))
            if 0<=p<.12: s.b(x+3,y+13,7,x+7,y+15,11,M('#ffd35a',1.5,10))
def fox(s,x,y,t):
    o_,w_,k_=M('#f0752a'),M('#fff4e6'),M('#2a1c18');s.b(x,y,1,x+4,y+3,4,o_);s.b(x+3,y,1,x+4,y+3,3,w_);s.b(x+2,y-0,4,x+5,y+3,7,o_);s.b(x+4,y+1,4,x+6,y+2,5,w_)
    for q in (0,2): s.b(x+2,y+q,7,x+3,y+q+1,8,k_);s.b(x+4,y+q,5,x+5,y+q+1,6,k_)
    w=1 if S(t,3)>0 else 0;s.b(x-3,y+w,2,x,y+2+w,4,o_);s.b(x-4,y+w,3,x-2,y+2+w,5,w_)
def duck(s,x,y,t):
    z=1+(1 if S(t,2)>0 else 0);d_=M('#ffd21f',0,.5);s.b(x,y,z-1,x+4,y+5,z+2,d_);s.b(x,y-1,z+1,x+4,y,z+2,d_);s.b(x+1,y+2,z+2,x+4,y+5,z+5,d_);s.b(x+1,y+5,z+2,x+4,y+7,z+3,M('#ff7a1a'));s.b(x+4,y+3,z+3,x+5,y+4,z+4,M('#1b2130'))
def workroom(s,t):
    s.ground(M('#b9a7ea'),M('#a48fdd'))
    wall=M('#dfe5ee');sl=M('#eef1f6');rf=M('#cdd6e3')
    cols=[('#f2b84b','#ffd88a'),('#3b7bff','#9fc0ff'),('#17a27a','#8fe0c8')]
    # 승강기: 층마다 섰다가 맨 위에서 상자를 들여보낸다
    z=2+11*(ease(t,.1,.19)+ease(t,.32,.41)-2*ease(t,.74,.92));z=round(z);send=ease(t,.5,.6);up=pulse(t,.6,.64);nod=[pulse(t,.03,.07),pulse(t,.24,.28),up]
    for i,(c,l) in enumerate(cols):
        h=1+i*11;s.b(4,3,h,31,24,h+1,sl);s.b(30,3,h,31,24,h+1,M(c,.1,2));s.b(4,23,h,31,24,h+1,M(c,.1,2));s.b(4,3,h+1,5,24,h+11,wall);s.b(4,3,h+1,31,4,h+11,M(c));s.b(30,3,h+1,31,5,h+11,sl);s.b(4,23,h+1,6,24,h+11,sl)
        for k in range(3): s.b(8+k*8,3,h+4,13+k*8,4,h+8,M(l,.2,5))
    s.b(4,3,34,31,24,35,rf);s.b(4,3,35,31,4,37,wall);s.b(4,3,35,5,24,37,wall);s.b(30,3,34,31,24,36,M('#8d9bb0'));s.b(4,23,34,31,24,36,M('#8d9bb0'))
    dk=M('#8a6a4a');lap=M('#cfe3ff',.5,5)
    for k in range(3):
        s.b(8+k*8,9,2,13+k*8,13,5,dk);s.b(9+k*8,9,5,12+k*8,10,7,lap);s.b(6+k*8,4,2,7+k*8,20,8,M('#f7e3b8'));s.man(9+k*8,15,2+(1 if nod[0] and k==2 else 0),cols[0][0])
    s.b(9,9,13,26,17,16,dk);s.b(15,12,16,19,14,17,M('#ffffff',.3,2));[s.man(x,y,13+(1 if nod[1] and x==26 else 0),'#3b7bff') for x,y in ((7,19),(17,19),(26,12))]
    lit=pulse(t,.62,.95)
    for k in range(3): s.b(8+k*5,6,24,12+k*5,11,32,M('#2a3140'));[s.b(12+k*5-1,7+q,26+q*2,12+k*5,8+q,27+q*2,M('#3dffb0',.8,6)) for q in range(3) if lit or pulse(t*2+k*.3+q*.2,0,.35)]
    s.man(25,11,24+(2 if up else 0),'#17a27a')
    s.b(27,25,1,28,26,34,M('#8d9bb0'));s.b(22,25,z,32,31,z+1,M('#8d9bb0'));by=27-10*send;bz=max(z+1,25) if send>0 else z+1
    if t<.9: s.b(24,by-1,bz,30,by+4,bz+4,M('#3b7bff'));s.b(24,by+1,bz,30,by+2,bz+4,M('#cfe0ff',.1,1))
    s.b(10,8,35,20,14,38,M('#9fb0c6'));tree(s,8,30,h=8,r=3)
def autolabel(s,t):
    s.ground(M('#b7c0cc'),M('#a2adbb'));s.b(2,2,1,34,34,4,M('#1c5a45'));s.b(1,1,1,35,35,2,M('#2a303a'))
    s.quad((33,3,4.04),(0,30,0),(-30,0,0),'pcb',(0,.35))
    k=ease(t,.03,.45)-ease(t,.52,.9);bx=4+27*k
    al=M('#dfe4ea',f=.25,r=.25);dk=M('#2a303a');back=t>=.49
    s.b(1,0,4,35,2,6,dk);s.b(1,34,4,35,36,6,dk);s.b(bx-1,0,6,bx+3,2,17,al);s.b(bx-1,34,6,bx+3,36,17,al);s.b(bx-1,0,16,bx+3,36,19,al)
    hy=17+9*S(t,2);s.b(bx-2,hy-3,12,bx+4,hy+3,20,M('#1f7bff'));s.cyl(bx+1,hy,9,12,2,dk);s.b(bx,3,4,bx+1,33,5,M('#3dff9a' if back else '#38e1ff',1.5,9))
    # 갈 때는 모델이 초안 상자를 씌우고, 올 때는 지나간 자리부터 초록으로 승인된다
    for n_,(u,v,w,h,c) in enumerate([(.27,.13,.1,.07,'#38b6ff'),(.36,.22,.1,.08,'#ff9a2e'),(.535,.35,.08,.15,'#2f7bff'),(.83,.63,.08,.13,'#ff9a2e'),(.31,.6,.13,.09,'#ff3d3d'),(.66,.7,.09,.09,'#b06bff')]):
        x=3+v*30
        if not (back or bx>x) or t>.93+n_*.01: continue
        ok=back and bx<x;m=M('#25d06c' if ok else c,.9,5);cx,cy=round(3+v*30),round(3+u*30);hx,hy_=max(3,round(h*30)),max(3,round(w*30));x0,x1,y0,y1=cx-hx,cx+hx,cy-hy_,cy+hy_;q=5+(1 if ok and x-bx<4 else 0)
        s.b(x0,y0,4,x0+1,y1,q,m);s.b(x1-1,y0,4,x1,y1,q,m);s.b(x0,y0,4,x1,y0+1,q,m);s.b(x0,y1-1,4,x1,y1,q,m);s.b(x0-1,y0,4,x0,y0+4,6,m)
def blog(s,t):
    s.ground(M('#f3b32c'),M('#dd9d1b'))
    w=M('#f6f1e4');s.b(6,5,1,24,31,8,w);s.b(5,6,2,25,30,7,w)
    for i in range(4): s.b(24,9+i*3,4,26,10+i*3,5,M('#38d267',1.2,8) if pulse(t*2+i*.27,0,.7) else M('#2a6b40'))
    for y in (26,29): s.b(6,y,8,8,y+2,20,w);s.b(6,y,16,8,y+2,18,M('#e2502e'))
    # 잠든 고양이: 숨 쉬고, 한 바퀴에 한 번 귀를 턴다
    k=M('#272a35');k2=M('#3b3f4e');br=.35*S(t,2);tw=1 if pulse(t,.6,.625) or pulse(t,.65,.675) else 0;pk=M('#ff9fb0');mz=M('#f1ece4')
    s.sph(15,22.5,12+br,7,k,(1,1.15,.78+.03*S(t,2)));s.sph(18,13.5,12,5.4,k,(1,1.05,.9))
    for y,f in ((10.2,-tw),(16.6,0)):
        s.cyl(17.6,y+f,14.4,20.4,2.7,k,.35);s.cyl(18.9,y+f,14.6,18.9,1.6,pk,.25)
    s.sph(21.8,12.4,10.2,1.9,mz,(1,1,.85));s.sph(21.8,14.8,10.2,1.9,mz,(1,1,.85));s.sph(23.5,13.6,11.4,.75,pk)       # 밝은 주둥이와 코
    ey=M('#d8d0c0',.05,1)
    for y in (10.5,16.6):                                                                                          # 감은 눈
        for e in np.linspace(-1,1,9): q=y+e*1.15;s.sph(18+5.3*math.sqrt(max(0,1-((q-13.5)/5.67)**2-.05)),q,13.2+.6*e*e,.36,ey)
    s.seg((21,18,9.5),(26,15.5,8.5),1.4,k);s.sph(26.5,15.5,8,1.5,mz)
    a=2*S(t,1);s.seg((12,29,10),(16,33,8),1.4,k);s.seg((16,33,8),(22+a,33,5),1.2,k);s.sph(22.5+a,33,5,1.5,k2)
    r=M('#e2502e');P=[(14,31,2),(20,34,2),(28,33,2),(31,27,2),(28,21,2),(31,14,2),(31,8,2)]
    [s.seg(P[i],P[i+1],1.1,r) for i in range(6)];s.b(29,3,1,34,8,4,M('#cfe0ea',f=.06));s.b(30,2,1,33,3,3,M('#e6b84a'))
    for i in range(3):                                      # 잠꼬대는 올라가며 커진다
        q=(t+i/3)%1
        if q<.85: zz(s,20+q*3,7-q*6,19+q*13,4+int(q*3),M('#6f93e8',.35,3))
def zz(s,x,y,z,n,m):
    """잠꼬대 글자 Z. n은 한 변의 칸 수"""
    s.b(x,y,z,x+1,y+n,z+1,m);s.b(x,y,z+n-1,x+1,y+n,z+n,m)
    e=1/FN;w=2 if n>5 else 1
    for q in np.arange(1,n-1,e): p=(q-1)/(n-2)*(n-w);s.b(x,y+p,z+q,x+1,y+p+w,z+q+e,m)
def apple(s,t):
    s.ground(M('#86c04f'),M('#6fa73d'));s.b(12,13,1,17,17,14,M('#7a5236'));s.b(10,14,1,19,16,3,M('#7a5236'))
    g,g2=M('#3f8a3c'),M('#58a64a')
    for x,y,z,r,c in [(14,15,22,10,g),(8,10,20,6,g),(21,20,20,6.5,g2),(16,8,24,6,g2),(9,21,24,6,g),(15,15,29,6,g2)]: s.sph(x,y,z,r,c)
    a=M('#e0242c',f=.05,r=.3);st=M('#4a2f1c')
    for i,(x,y,z) in enumerate([(23,12,19),(25,20,22),(18,25,20),(20,5,22),(22,14,27),(13,26,26),(15,20,33),(26,17,17)]): s.sph(x,y,z,2,a);s.b(x,y,z+2,x+1,y+1,z+3,st)
    # 익어서 툭 떨어지고, 두 번 튀고, 멈추면 10이 반짝인다
    def drop(p):
        if p<.2: return 19,min(1,p/.12)
        for a0,d,h in ((.2,.1,None),(.3,.085,5.5),(.385,.05,2)):
            if p<a0+d: q=(p-a0)/d;return (19-18*q*q,1) if h is None else (1+4*h*q*(1-q),1)
        return 1,1-ease(p,.88,.96)
    z,r=drop(t);r*=2.4
    if r>.5: s.sph(29.5,19.5,z+2.2,r,a)
    if r>1.8: s.b(29,19,z+4,30,20,z+6,st);s.b(29,20,z+5,30,22,z+6,g2)
    if pulse(t,.3,.36): [s.b(29.5+math.cos(q)*3.6,19.5+math.sin(q)*3.6,1,30.5+math.cos(q)*3.6,20.5+math.sin(q)*3.6,2,M('#c9e59a')) for q in np.linspace(0,2*math.pi,8)[:-1]]
    for i in range(5):
        q=2*math.pi*(t+i/5);R_=11+2.5*(i%2);s.b(15+R_*math.cos(q),15+R_*math.sin(q),9+i*5+2*S(t,2,i*.3),16+R_*math.cos(q),16+R_*math.sin(q),10+i*5+2*S(t,2,i*.3),M('#ffe45c',.15,12))
    w=M('#b98652');s.b(24,2,1,34,13,6,w);s.b(25,3,5,33,12,6,a);[s.sph(x,y,6.5,1.9,a) for x,y in ((27,5),(27,9.5),(31,5),(31,9.5))];[s.b(33,2,z,34,13,z+1,M('#8f6238')) for z in (2,4)]
    # 합이 10인 묶음
    hot=pulse(t,.435,.5) or pulse(t,.55,.62);s.b(24,25,1,33,35,2,M('#28a862',.12,3) if hot else M('#1f7a4a'));dig={'1':['010','110','010','010','111'],'0':['111','101','101','101','111']}
    for k,ch in enumerate('10'):
        for i,row in enumerate(dig[ch]):
            for j,c in enumerate(row):
                if c=='1': s.b(26+i,26.4+k*4+j,2,27+i,27.4+k*4+j,4 if hot else 3,M('#ffe45c',.8,8) if hot else M('#ffffff',.2,2))
def codex(s,t):
    s.ground(M('#ff5a2b'),M('#e2481c'))
    g=M('#cfcbbf',f=.06,r=.35);s.b(3,3,1,17,33,14,g);s.b(4,2,2,16,34,13,g);dk=M('#23211f')
    for z in (11,9,7,5,3):
        for y in (4,6): s.b(16,y,z,17.6,y+1,z+1,dk)
    # 버튼을 누르면 후보 목록을 훑다가 하나에서 멈추고, 뽑힌 종이가 밀려 나온다
    think=pulse(t,.1,.55);s.b(16,9,8,18,20,12,dk);[s.b(17,10+i*2,9,18.4,11+i*2,9+1+(int(2.6*abs(S(t,5+i%3,i*.13))) if think else 2 if t>=.55 and t<.95 else 0),M('#7dff8a',1.2,8)) for i in range(5)]
    for i,c in enumerate(['#f0391f','#1d1c1b','#fbfaf6']):
        z=15 if i==0 and pulse(t,.05,.1) else 17;s.b(5,6+i*9,14,13,13+i*9,z,M(c,f=.05));s.b(8,9+i*9,z,10,10+i*9,z+1,M('#fbfaf6' if i<2 else '#1d1c1b'))
    s.b(16,22,3,18,31,6,dk);s.b(16,9,2,18,31,4,dk)
    pp=M('#fffdf6',.05,.4);ln=M('#b9b4a4');og=M('#ff5a2b',.15,3);feed=round(18*ease(t,.66,.9));s.b(17,10,1,32,30,2,pp)
    rows=[1,4,7,10,13,16];pick=2;p=ease(t,.1,.52);step=int((1-(1-p)**2)*(6*2+pick)+.001)%6 if t<.55 else pick
    for x in range(18,32):
        u=x-18-feed
        for n_,c in enumerate(rows):
            for b0 in (0,-18):
                if u in (c+b0,c+b0+1):
                    on=b0==0 and ((think and n_==step) or (t>=.55 and n_==pick));wide=(9,14,11,13,8,12)[n_];s.b(x,12,1,x+1,14,2,og if on else M('#2247c9'))
                    if u==c+b0 or on: s.b(x,15,1,x+1,15+wide if not on else 29,2,og if on else ln)
    s.b(30,8,1,34,32,5,g);s.b(30,9,4,33,31,5,dk);s.b(29.6,10,1,30,30,3,dk)
def glyph(ch,px,font):
    f=ImageFont.truetype(font,px*4);im=Image.new('L',(px*6,px*6));ImageDraw.Draw(im).text((px*3,px*3),ch,255,f,anchor='mm');im=im.crop(im.getbbox());w=max(1,round(im.width*px/im.height));return np.array(im.resize((w,px),Image.BOX))>120
FONT=None
def claude(s,t):
    s.ground(M('#ff9fd0'),M('#f286bd'));g=glyph('일',22*FN,FONT);h,w=g.shape;e=1/FN;y0=round((T-w*e)/2*FN)*e
    wh=M('#ffffff',0,.55,f=.04);bl=M('#2b35d8',0,.5,f=.04)
    for i in range(h):
        for j in range(w):
            if g[i,j]: y,z=y0+j*e,1+(h-1-i)*e;s.b(9,y,z,14,y+e,z+e,bl);s.b(13,y,z,15,y+e,z+e,wh)
    c=[M('#1f2bd0',0,2.4,f=.05,r=.05),M('#ffffff',0,1.1,f=.05,r=.05),None,M('#ee2f36',0,2.2,f=.05,r=.05)]
    # 한 칸씩 돌고 멈춘다. 맨 앞에 선 구슬이 한 번 튀어 올라 뽑힌다
    f=(t*6)%1;st=int(t*6);tn=st+ease(f,0,.42)+(.045*math.sin(math.pi*(f-.42)/.18) if .42<=f<.6 else 0);up=4*max(0,1-((f-.74)/.14)**2) if .6<f<.88 else 0
    for i in range(6):
        a=2*math.pi*(i+tn)/6;fr=(i+st+1)%6==0;s.sph(24+7.5*math.cos(a),18+13.5*math.sin(a),4+(up if fr else 0),3,c[3] if i==2 else c[0])
    s.sph(24,18,4.2,3.4,c[1]);s.sph(4.5,5,4,3,c[3]);s.sph(4.5,30,4,3,c[0])
def pang(s,t):
    s.ground(M('#7fd4e8'),M('#62bfd6'));s.b(1,1,1,35,35,2,M('#ffe6a8',.1,1.5));s.b(2,2,1,34,34,2,M('#fff3d6'))
    A=[('#a9713f','#8a5a30'),('#ffffff','#f7a8c4'),('#ffab3d','#e88a1c'),('#f4f4f4','#23262e'),('#7ccf52','#5aa838'),('#f7cf5a','#d9a92f')]
    seq=[[0,1,2,1,4],[2,4,1,0,1],[5,5,3,0,2],[3,3,5,2,4],[4,0,1,4,2]]
    # 두 칸을 맞바꾸면 가로 두 줄이 한꺼번에 맞아 터지고, 새 블록이 차례로 떨어진다
    sw=ease(t,.08,.17);pop=ease(t,.27,.34)
    for i in range(5):
        for j in range(5):
            k=seq[i][j];x,y,z,sc=3+i*6,3+j*6,2,1.;hit=i in(2,3) and j<3
            if j==2 and i in(2,3):
                if t<.38: x+=(6 if i==2 else -6)*sw;z+=(5 if i==2 else 0)*math.sin(math.pi*sw)
            if hit and t<.38:
                if t>.2: z+=2*abs(math.sin(math.pi*(t-.2)/.035)) if t<.27 else 0
                sc=1-pop
                if sc<=.15: continue
            if hit and t>=.38:
                p=(t-.38-(j*.035+(3-i)*.02))/.085
                if p<0: continue
                z=2+24*(1-p*p) if p<1 else 2+4*2.2*((p-1)/.7)*(1-(p-1)/.7) if p<1.7 else 2
            cube(s,x,y,z,A[k],k,sc)
    if .28<=t<.42:                                          # 터진 자리에서 튀는 조각
        q=(t-.28)/.14
        for i in (2,3):
            for j in range(3):
                for n_ in range(5): g=n_*1.257+i+j;s.sph(5.5+i*6+math.cos(g)*6*q,5.5+j*6+math.sin(g)*6*q,5+9*q-12*q*q+n_%2,1.1*(1-q)+.3,M(('#ffd93b','#ff7d8e','#ffffff')[n_%3],.8,7))
def cube(s,x,y,z,col,k,sc=1.):
    c,e=col;x,y,z=round(x),round(y),round(z)
    if sc<.95: h=2.5*sc;s.b(x+2.5-h,y+2.5-h,z,x+2.5+h,y+2.5+h,z+5*sc,M(c,.35,3));return
    s.b(x,y,z,x+5,y+5,z+5,M(c));s.b(x+1,y,z+5,x+2,y+2,z+7,M(e));s.b(x+1,y+3,z+5,x+2,y+5,z+7,M(e))
    ey=M(INK) if k!=3 else M('#23262e');s.b(x+4,y+1,z+2,x+5,y+2,z+4,ey);s.b(x+4,y+3,z+2,x+5,y+4,z+4,ey);s.b(x+2,y+1,z+4,x+3,y+2,z+5,ey);s.b(x+2,y+3,z+4,x+3,y+4,z+5,ey);s.b(x+4,y+2,z+1,x+5,y+3,z+2,M('#ff7d8e'))
def car(s,t):
    s.ground(M('#4a4f59'),M('#3b3f48'));s.cyl(18,18,1,2,17.5,M('#e9edf2',.4,3));s.cyl(18,18,1,3,16.3,M('#2b2f37',f=.08,r=.2))
    # 손으로 튕긴 듯 빠르게 돌다가 앞모습에서 멈추고 전조등을 두 번 깜빡인다
    p=min(1,t/.72);a=2*math.pi*(1-(1-p)**2.6)+.42;ca,sa=math.cos(a),math.sin(a);flash=pulse(t,.76,.805) or pulse(t,.85,.895);o=M('#ff6a1f',f=.07,r=.12);gl=M('#1b2735',f=.12,r=.05);bk=M('#17191d');rim=M('#d7dce3',f=.3,r=.2);lg=M('#fffbe6',5,26) if flash else M('#fff4cf',.9,5);tl=M('#ff2a2a',.9,6)
    def fn(x,y,z):
        u=(x-18)*ca+(y-18)*sa;v=-(x-18)*sa+(y-18)*ca;h=z-3;m=np.zeros(np.broadcast(x,y,z).shape,np.int32);u,v,h=[np.broadcast_to(q,m.shape) for q in (u,v,h)];av=np.abs(v)
        body=(np.abs(u)<14)&(av<6.2)&(h>2)&(h<7.4)&~((np.abs(u)>12.6)&(av>5.2));m[body]=o
        roof=(u>-11.5-(h-7)*-.35)&(u<6-(h-7)*1.0)&(av<5.6-(h-7)*.12)&(h>=7)&(h<12.4);m[roof]=gl
        m[roof&((h>11.3)|((np.abs(u+3)<.7)&(av>4.5))|(u<-9.6))]=o
        for wu in (-8.2,8.4):
            q=(u-wu)**2+(h-2.8)**2;w=(q<3.3**2)&(av>4.4)&(av<6.9);m[w]=bk;m[w&(q<1.9**2)&(av>5.6)]=rim
        m[(u>13)&(u<14)&(av>3)&(av<5.6)&(h>4.4)&(h<6.6)]=lg;m[(u<-13)&(u>-14.2)&(av>3.4)&(av<5.8)&(h>4.6)&(h<7)]=tl;m[(u>13)&(u<14.2)&(av<2.6)&(h>3)&(h<6)]=bk
        m[(np.abs(u)<14.3)&(av<6)&(h>1.8)&(h<2.8)&(m==0)]=bk
        return m
    s.f(lambda x,y,z:np.ones(np.broadcast(x,y,z).shape,bool),fn,(0,0,3),(T,T,18))
def portfolio(s,t):
    s.ground(M('#1c2c50'),M('#152240'));cv=M('#f7f1df');cv2=M('#e7dfc8');nv=M('#1c2c50');og=M('#ff6a1f')
    s.b(5,2,1,31,34,2,M('#0f1a33'));s.b(6,3,2,30,17,4,cv);s.b(6,19,2,30,33,4,cv);s.b(6,17,2,30,19,3,cv2);s.b(6,16,4,30,17,5,cv);s.b(6,19,4,30,20,5,cv)
    # 왼쪽 쪽: 물때 곡선을 그리고, 연필을 뒤집어 지우개로 지운 뒤 다시 그린다
    pen,rub=ease(t,.03,.46),ease(t,.66,.88);f=lambda k:14.5+3.6*math.sin(k*2*math.pi+.5)
    for i in range(int(90*rub),int(pen*90)+1 if pen>0 else 0):
        if rub>=1: break
        y=4+i/90*11.5;x=f(i/90);s.b(x-.5,y-.5,3,x+.5,y+.5,4,M('#ff6a1f',0,3))
    s.b(24,5,3,25,15,4,nv);s.b(26,5,3,27,11,4,M('#a9b1c4'));s.b(28,5,3,29,13,4,M('#a9b1c4'))
    # 오른쪽 쪽: 화면 설계
    s.b(8,22,3,28,31,4,nv);s.b(9,23,3,27,30,4,cv);s.b(10,24,3,16,29,4,M('#c9d6f2',0,1.4));[s.b(x,24,3,x+1,29,4,M('#a9b1c4')) for x in (18,20)];s.b(23,24,3,26,29,4,M('#ff6a1f',0,2.4))
    at=lambda k:np.array([f(k)+.5,4.7+k*11,4.6]);flip=ease(t,.52,.62)-ease(t,.9,.98)
    p=at(pen)*(1-ease(t,.5,.64))+at(0)*ease(t,.5,.64) if t<.64 else at(rub)*(1-ease(t,.89,.99))+at(0)*ease(t,.89,.99)
    if .66<t<.88: p=p+np.array([1.1*S(t*22),0,0])          # 지우개는 비비며 간다
    d=np.array([-.42,.5,.76]);n=np.array([.766,.643,0]);ph=math.pi*flip;v=d*math.cos(ph)+n*math.sin(ph);v/=np.linalg.norm(v);c=p+d*14+np.array([0,0,3.5*math.sin(ph)]);e=lambda k:c+v*(k-14)
    s.seg(e(0),e(2.5),.7,nv);s.seg(e(2.5),e(5),1.3,M('#efcf9f'));s.seg(e(5),e(24),1.9,og);s.seg(e(24),e(26),1.9,M('#c9ced6',f=.3,r=.2));s.seg(e(26),e(28),1.8,M('#ff9fb0'))
def yard(s,t):
    """동네 안의 작은 놀이터. 그네 둘, 미끄럼틀, 모래밭이 있다."""
    s.ground(M('#8fd3b8'),M('#76c2a4'));rd,yl,bl=M('#ef3b34',0,.45,f=.08),M('#ffc21f',0,.5,f=.08),M('#2f7bff',0,.5,f=.08);wh=M('#fbf7ee');rope=M('#f1e6cf');sk=M('#f0c09a')
    # 그네. 둘이 엇갈려 흔들린다
    X,Z,L=9,20.5,14
    bar=lambda x0,x1,y,z0,z1,w,m:s.f(lambda x,q,z:(np.abs(x-x0-(x1-x0)*(z-z0)/(z1-z0))<=w)&(np.abs(q-y)<=w),m,(min(x0,x1)-w-1,y-w,z0),(max(x0,x1)+w+1,y+w+.4,z1))      # 비스듬한 네모 막대
    for y in (1.9,17.9):
        for e in (-5.2,5.2): bar(X+e,X,y,1,Z,.85,rd)
    s.b(X-1,1,Z-.6,X+1,18.8,Z+1,rd)
    for k in range(4): s.b(X-.7,2.8+k*4.3,Z+1,X+.7,4.2+k*4.3,Z+2.3,M(('#ffe2a0','#ff9d4d')[k%2],.25,9))
    for y,ph,top,hair,seat in ((5.8,0,'#19a7e0','#2a2020',yl),(12.9,.5,'#ff6fae','#6b3a1c',bl)):
        th=math.radians(30)*math.sin(2*math.pi*(3*t+ph));x,z=X+L*math.sin(th),Z-L*math.cos(th)
        for e in (-2.1,2.1): bar(x,X,y+e,z,Z,.36,rope)
        s.b(x-1.5,y-2.4,z-.7,x+1.7,y+2.4,z+.2,seat);h=M(hair)
        s.b(x-1,y-1.5,z,x+1,y+1.5,z+4,M(top));s.b(x+1,y-1.5,z,x+3.6,y-.4,z+1.1,M('#2b3345'));s.b(x+1,y+.4,z,x+3.6,y+1.5,z+1.1,M('#2b3345'))
        s.b(x-1,y-1.5,z+4,x+1.8,y+1.5,z+7,sk);s.b(x-1.3,y-1.6,z+6,x+1.8,y+1.6,z+8,h);s.b(x-1.3,y-1.6,z+4.6,x,y+1.6,z+7,h)
    # 미끄럼틀. 오른쪽 사다리로 올라가 앞으로 내려온다
    h=14;slope=lambda p:(11+20.5*p,2.2+(h-2.2)*(1-ease(p,-.12,1.02,1.7)))
    for x in (5,10):
        for y in (25.5,31): s.b(x,y,1,x+1.3,y+1.3,h+8,rd)
    s.b(5,25.5,h-1,11.3,32.3,h+.3,yl);s.f(lambda x,y,z:(z-h-8)<=(4.6-np.maximum(np.abs(x-8.1),np.abs(y-28.9)))*1.25,bl,(3.5,24,h+8),(13,34,h+14))
    s.b(7.4,28.2,h+13.3,8.8,29.6,h+14.8,M('#ffe2a0',.25,10))
    for x in (6.4,9.6): s.b(x,33,1,x+.8,33.8,h+3,rd)
    for z in range(3,h,2): s.b(6.4,33,z,10.4,33.8,z+.7,wh)
    n=round(20.5*FN)
    for k in range(n):
        x,z=slope(k/n);d=1/FN;s.b(x,26.4,z-1.4,x+d,31.4,z,yl)
        for y in (25.7,31.1): s.b(x,y,z-1.4,x+d,y+1,z+1.7,rd)
    for ph,top,hair in ((.05,'#ff6a1f','#2a2020'),(.55,'#8450e6','#e8c15a')):
        q=(t+ph)%1
        if q<.3: s.man(7.4,33,1+(h-1)*q/.3,top,hair=hair,step=int(q*40)%2)
        elif q<.38: s.man(7.4,33-5.6*(q-.3)/.08,h,top,hair=hair)
        elif q<.54:
            x,z=slope(((q-.38)/.16)**1.5);y=28.9;H_=M(hair);s.b(x-1,y-1.5,z,x+1,y+1.5,z+4,M(top));s.b(x+1,y-1.4,z,x+3.4,y+1.4,z+1.1,M('#2b3345'));s.b(x-1,y-1.5,z+4,x+1.8,y+1.5,z+7,sk);s.b(x-1.3,y-1.6,z+6,x+1.8,y+1.6,z+8,H_);s.b(x-1.3,y-1.6,z+4.6,x,y+1.6,z+7,H_)
        elif q<.6: s.man(32,28+5*(q-.54)/.06,1,top,hair=hair,step=int(q*50)%2)
        else: s.man(32-24.6*(q-.6)/.4,33,1+int(q*36)%2*.7,top,hair=hair,step=int(q*36)%2)
    # 모래밭. 양동이를 엎을 때마다 성이 한 채씩 서고, 끝에는 평평해진다
    wd=M('#c98a4e');sd=M('#f7dfa2');cs=M('#efc877');s.b(19,3.5,1,34,20,3.4,wd);s.b(20.2,4.7,1,32.8,18.8,3.4,0);s.b(20.2,4.7,1,32.8,18.8,2.6,sd);down=ease(t,.88,.98)
    for k,(x,y) in enumerate(((26,8),(26,14.6),(30,11.3))):
        u=ease(t,.1+k*.24,.16+k*.24)*(1-down)
        if u<=.03: continue
        z=2.6+5.2*u;s.cyl(x,y,2.6,z,2.35,cs)
        if u>.9:
            for a in range(4): s.b(x+(-2,.66,-2,.66)[a],y+(-2,-2,.66,.66)[a],z,x+(-.66,2,-.66,2)[a],y+(-.66,-.66,2,2)[a],z+1.2,cs)
            if k==2: s.b(x-.2,y-.2,z,x+.2,y+.2,z+5,wh);s.b(x-.2,y,z+3,x+.2,y+2.6+.4*S(t*4),z+5,rd)
    pat=.5+.5*S(t,10);s.man(21,10,2.6,'#22a565',hair='#2a2020');s.b(23,12.6,4.8+pat,25,13.6,5.8+pat,sk);s.cyl(22.2,16.8,2.6,5.6,1.6,bl);s.seg((31.5,16.5,2.8),(29,17.6,3.6),.5,rd)
def coloring(s,t):
    s.ground(M('#fff0c9'),M('#f1dca6'));s.b(6,3,1,33,24,2,M('#d9b98c'));s.b(7,4,2,32,23,3,M('#ffffff'))
    # 크레용이 지그재그로 지나간 칸만 색이 드러난다
    N_=7;p=ease(t,.04,.7,1.25);new=ease(t,.9,.98);k=p*N_;i=min(N_-1,int(k));f=k-i;y0,x0,L,Hh=4.5,31.5,18,24;row=Hh/N_
    s.quad((x0,y0,3.04),(0,L,0),(-Hh,0,0),'sheep',(0,.4))
    if p>0 and new<1:
        top=new;full=1. if p>=1 else i/N_
        if full>top: s.quad((x0-Hh*(1-full),y0,3.06),(0,L,0),(-Hh*(full-top),0,0),'sheepc',(0,.4),sub=(0,1-full,1,1-top))
        if p<1 and f>.02:
            a,b=(0,f) if i%2==0 else (1-f,1);s.quad((x0-Hh+row*(i+1),y0+L*a,3.06),(0,L*(b-a),0),(-row,0,0),'sheepc',(0,.4),sub=(a,1-(i+1)/N_,b,1-i/N_))
    cs=['#ef3e36','#ff9d2e','#ffd93b','#3fb768','#2f8dff','#7a55e0'];use=(2,2,1,4,3,5,0)[i] if p<1 else 0
    for n_,c in enumerate(cs):
        y=4+n_*5.4;h=9+(n_*7%5);s.cyl(3,y,1,h,2.1,M(c));s.b(1,y-2,4,5.4,y+2.4,5,M('#23262e'));s.cyl(3,y,h,h+4,1.6,M(c,0,1.6),.4)
    rest=ease(t,.7,.78)-ease(t,.96,1.);x=x0-Hh+row*(i+.5);y=y0+L*(f if i%2==0 else 1-f);tip=np.array([x,y,3.2+.5*abs(S(t*9))]);tip=tip*(1-rest)+np.array([31,27,3.2])*rest;tip=tip if t<.96 else tip
    if t>=.96: tip=np.array([31,27,3.2])*(1-ease(t,.96,1.))+np.array([x0-Hh+row*.5,y0,3.2])*ease(t,.96,1.)
    c=M(cs[use]);d=np.array([.3,.62,.72]);s.seg(tip,tip+d*3,1,c);s.seg(tip+d*3,tip+d*15,1.9,c);s.seg(tip+d*5,tip+d*6,2.1,M('#23262e'));s.seg(tip+d*12.5,tip+d*13.5,2.1,M('#23262e'))
    for n_,c in enumerate(cs[:5]): s.cyl(9+n_*4.3,31.5,1,3,2.1,M('#ffffff'));s.cyl(9+n_*4.3,31.5,2,3,1.5,M(c,0,3))
def pyxis(s,t):
    s.ground(M('#28505a'),M('#1f414a'));br=M('#d9a441',f=.35,r=.25,metal=.7)
    s.cyl(18,18,1,6,15.5,br);s.cyl(18,18,5,6,13.5,M('#f6efdc'))
    s.f(lambda x,y,z:((x-18)**2+(y-18)**2<=15.6**2)&((x-18)**2+(y-18)**2>=13.6**2),br,(0,0,5),(36,36,8))
    for i in range(16):
        a=i*math.pi/8;r0=10.3 if i%4 else 8.2;s.seg((18+r0*math.cos(a),18+r0*math.sin(a),5.5),(18+12*math.cos(a),18+12*math.sin(a),5.5),.6,M(INK) if i%4 else M('#c2352b'))
    # 바늘이 건물 하나를 향해 넘쳤다가 잦아들고, 가리킨 건물에만 불이 켜진다
    k=int(t*4);f=t*4-k;a=math.pi/4+math.pi/2*(k+(1-math.exp(-6.5*f)*math.cos(9.5*f)));c,q=math.cos(a),math.sin(a);lit=(k+1)%4 if f>.3 else None
    def nd(sg): 
        def f_(x,y,z):
            u=((x-18)*c+(y-18)*q)*sg;v=-(x-18)*q+(y-18)*c;return (u>=0)&(u<11.5)&(np.abs(v)<2.6*(1-u/11.8))
        return f_
    s.f(nd(1),M('#e2352b',.1,2),(0,0,7),(36,36,8));s.f(nd(-1),M('#2a3a4a'),(0,0,7),(36,36,8));s.cyl(18,18,6,9,1.8,br)
    for n_,(x,y,h) in enumerate(((30,30,7),(2,29,12),(2,2,15),(29,2,10))):
        on=n_==lit;h+=1 if on and f<.42 else 0;s.b(x,y,1,x+4,y+4,h,M('#e9eef0'));w=M('#ffc94a',1.3,9) if on else M('#8fa3b0')
        for z in range(3,h-1,2): [s.b(x+3,y+1+j*2-(1 if j else 0),z,x+4,y+2+j*2-(1 if j else 0),z+1,w) for j in (0,1)];[s.b(x+1+j*2-(1 if j else 0),y+3,z,x+2+j*2-(1 if j else 0),y+4,z+1,w) for j in (0,1)]
        s.b(x+1,y+1,h,x+3,y+3,h+2,M('#ff4a3d',1.6,12) if on else M('#7a2a26'))
LOGO=None
def plaza(s,t):
    s.ground(M('#0c1a40'),M('#2f7bff',.3,3));n=T;yy=np.arange(n)+.5;L=LOGO;h,w,_=L.shape
    e=1/FN
    for i in np.arange(0,n,e):
        for j in np.arange(0,n,e):
            a,b=i+e/2-n/2,j+e/2-n/2;u=(b-a)/math.sqrt(2);v=(a+b)/math.sqrt(2)
            px=u/34*w+w/2;py=v/34*w*.66+h/2
            if 0<=px<w and 0<=py<h:
                r,g,bl=[int(k) for k in L[int(py),int(px)]]
                if bl>120:
                    lv=min(3,max(0,(g-60)//45));glow=((u*.03+v*.01+.5-t)%1)<.1
                    s.b(i,j,1,i+e,j+e,5,M('#0a3cc2',0,.5));s.b(i,j,5,i+e,j+e,6,M(['#3f97ff','#66b4ff','#93d0ff','#c4e8ff'][lv],.1,1.5) if not glow else M('#ffffff',.25,2.6))
TILES={(0,0):pocket,(1,0):rune,(0,1):rift,(2,0):workroom,(1,1):autolabel,(0,2):blog,(3,0):apple,(2,1):codex,(1,2):claude,(0,3):pang,(3,1):car,(2,2):portfolio,(1,3):yard,(3,2):coloring,(2,3):pyxis,(3,3):plaza}
def rounded(a,z0,z1,m,r,inset=0):
    n0,n1=[v/FN for v in a.shape[:2]];x,y=np.meshgrid((np.arange(a.shape[0])+.5)/FN,(np.arange(a.shape[1])+.5)/FN,indexing='ij');lo=inset
    dx=np.maximum(np.maximum(lo+r-x,x-(n0-lo-r)),0);dy=np.maximum(np.maximum(lo+r-y,y-(n1-lo-r)),0)
    k=(dx*dx+dy*dy<=r*r)&(x>lo)&(y>lo)&(x<n0-lo)&(y<n1-lo);a[k,round(z0*FN):round(z1*FN)]=m;return k
NIGHT=False; TOP=100            # 밤인지, 동네 그림의 높이
def fill(a,fn,m,lo,hi):
    lo=[max(0,int(v*FN)) for v in lo];hi=[min(k,int(math.ceil(v*FN))) for v,k in zip(hi,a.shape)]
    if any(h<=l for h,l in zip(hi,lo)): return
    paint(a[lo[0]:hi[0],lo[1]:hi[1],lo[2]:hi[2]],lo,hi,fn,m)
def box(a,x0,y0,z0,x1,y1,z1,m):
    c=[max(0,int(round(v*FN))) for v in (x0,x1,y0,y1,z0,z1)];a[c[0]:c[1],c[2]:c[3],c[4]:c[5]]=m
def dot(a,x,y,z,m,k=1):
    """한 변이 k인 정육면체. 자리는 모서리다."""
    x,y,z=[int(round(v*FN)) for v in (x,y,z)];k=max(1,int(round(k*FN)))
    if min(x,y,z)>=0: a[x:x+k,y:y+k,z:z+k]=m
def ring(lo,hi,u):
    L=hi-lo;p=(u%1)*4*L;return (lo+p,lo) if p<L else (hi,lo+p-L) if p<2*L else (hi-(p-2*L),hi) if p<3*L else (lo,hi-(p-3*L))
def train(r,t):
    """바깥 철길을 도는 기차 네 대. 똑같은 기차가 한 자리씩 옮겨 가 끊김 없이 이어진다."""
    lo,hi=2,4*(T+G)+2;P=4*(hi-lo);wh=M('#fbf7ee');dk=M('#24303f',f=.1,r=.1);sk=M('#f0c09a')
    def at(u,l,z0,z1,m,w=1.5,f0=None):                    # f0가 있으면 앞(+) 뒤(-) 구간만
        x,y=ring(lo,hi,u);x2,y2=ring(lo,hi,u-.002);ax=abs(x2-x)>=abs(y2-y);sg=1 if (x2-x if ax else y2-y)>0 else -1
        a_,b_=(-l,l) if f0 is None else sorted((sg*f0[0],sg*f0[1]))
        cx,cy=x+.5,y+.5
        r.b(*((cx+a_,cy-w,z0,cx+b_,cy+w,z1) if ax else (cx-w,cy+a_,z0,cx+w,cy+b_,z1)),m)
        return x,y,ax,sg
    for i in range(4):
        u=-(t+i)/4+.03
        rd,yl=M('#e5322d',f=.06),M('#ffc53a')
        at(u,5,1,3,M('#2b2f37'));at(u,0,3,6,rd,f0=(-1,5));at(u,0,3,9,rd,f0=(-5,-1));at(u,0,9,10,yl,w=2,f0=(-5.5,-.5));at(u,0,6,8,M('#d7dce3',.0,2),w=2,f0=(-4,-2));at(u,0,6,9,dk,w=.6,f0=(2,3.4));at(u,0,3,5,M('#fff1c0',1,9),w=.6,f0=(5,6));at(u,0,1,2,yl,w=1.5,f0=(5,6))
        for k,c in enumerate(('#2f7bff','#ffc53a','#2ea56e')):
            v=u+(11.5+k*10)/P;at(v,4,1,2,M('#2b2f37'));at(v,4,2,4,M(c));at(v,4,4,5,wh)
            for q,h in ((-2,('#2a2020','#e8c15a','#6b3a1c')[k]),(2,('#6b3a1c','#2a2020','#20262f')[k])): at(v,0,5,7,sk,w=.9,f0=(q-1,q+1));at(v,0,7,8,M(h),w=.9,f0=(q-1,q+1))
            at(v-5/P,1,2,3,dk,w=.6)
        for k in range(3):                                # 연기는 뒤로 갈수록 커진다
            q=(t*6+k/3)%1;x,y=ring(lo,hi,u+(q*12-2.6)/P);r_=1+q*1.5;r.sph(x+.5,y+.5,10+q*7,r_ if q<.8 else r_*(1-q)/.2,M('#ffffff',.1,.25))
def balloon(a,t,at=(14.5,119.5,70),f=1.):
    """줄무늬 열기구. f는 크기"""
    x,y,z=at[0],at[1],at[2]+2*S(t);g=[M(c,.05,.95) for c in ('#ff5a2b','#fff4e0','#2f7bff','#fff4e0')]
    def sh(p,q,r): rr=np.hypot(p-x,q-y)/f;h=(r-z)/f;return np.where(h>=0,rr**2+h**2<=12.2**2,(h>-15)&(rr<=12.2*np.clip(1-(np.minimum(h,0)/-17)**1.8,0,1)+.6))
    G4=np.array(g,np.uint16);fill(a,sh,lambda p,q,r:G4[((np.arctan2(q-y,p-x)/(2*math.pi)*12+12.5)%12).astype(int)%4],(x-14*f,y-14*f,z-16*f),(x+14*f,y+14*f,z+13*f))
    bk,rp=M('#a8713c'),M('#6b4a34');b=z-15*f-8;cx,cy=int(x),int(y);w=2 if f>.8 else 1
    box(a,cx-w,cy-w,b,cx+w+1,cy+w+1,b+4,bk);box(a,cx-w,cy-w,b+3,cx+w+1,cy+w+1,b+4,rp)
    for i in (-w,w+.5):
        for j in (-w,w+.5): box(a,cx+i,cy+j,b+4,cx+i+.5,cy+j+.5,b+9,rp)
    box(a,cx-1,cy-1,b+4,cx+1,cy+1,b+6,M('#f0c09a'));box(a,cx-1,cy-1,b+6,cx+1,cy+1,b+7,M('#2a2020'))
    if S(t,4)>-.2: box(a,cx,cy,b+8,cx+1,cy+1,b+10,M('#ffb13d',1.2,9))
def kite(a,t):
    x,y,z=130+2*S(t),12+2*S(t,1,.25),80+2*S(t,2);R_,Y_,B_,W_=M('#ff4d3d',.08),M('#ffd23f',.08),M('#2f7bff',.08),M('#fffaf0',.08)
    e=1/FN
    for i in np.arange(-14,9,e):                          # 화면을 마주 보는 마름모
        w=9*(1-i/9) if i>=0 else 9*(1+i/15)
        for j in np.arange(-13,13.1,.5*e):
            if abs(j)*.95<=w:
                m=W_ if abs(j)<.6 or 0<=i<1 else (R_ if j<0 else Y_) if i>0 else (Y_ if j<0 else B_)
                for o in np.arange(0,1,.5*e): dot(a,x-j*.7-o,y+j*.7-o,z+i,m,e)
    for k in range(0,30):                                 # 리본 꼬리
        u=2.4*(k/30)*math.sin(k*.42-2*math.pi*t*2)
        if k%5<3: dot(a,x-u,y+u,z-15-k*.8,(R_,Y_,B_)[k//5%3],1+(k%5==1))
    hx,hy=G+3*(T+G)+21,G+30;st=M('#aab2bf')
    for k in range(0,64,3):
        q=k/63;dot(a,hx+2+(x-hx-2)*q,hy+2+(y-hy-2)*q,B+9+(z-B-9)*q-12*math.sin(math.pi*q),st,.8)
def fireworks(a,t):
    for (x,y,z,R_,t0,nd),(hot,mid,low) in zip(((124,19,80,17,.0,46),(94,16,73,14,.34,38),(145,12,64,11,.67,30)),(('#fff3cf','#ffb648','#ff6a2a'),('#e6f3ff','#5fb4ff','#2f6bff'),('#ffe6f3','#ff86bf','#ff3f8f'))):
        p=(t-t0)%1
        if p<.12:                                         # 올라가는 꼬리
            for k in range(7): dot(a,x,y,z-34*(1-p/.12)**1.6-k*1.5,M('#ffe2a0',1,max(1.6,8-1.2*k)))
        elif p<.56:
            q=(p-.12)/.44;r=R_*(1-math.exp(-4*q))/(1-math.exp(-4))
            for k in range(nd):                           # 공 모양으로 고르게 퍼지는 불꽃
                if q>.62 and (k*7919%100)/100<(q-.62)/.38: continue
                h=1-2*(k+.5)/nd;g=k*2.39996;w=math.sqrt(1-h*h);v=(w*math.cos(g),w*math.sin(g),h)
                L=(1-q)**1.2*8+1
                for e in np.arange(0,L,1.):
                    rr=r-e
                    if rr<1.2: break
                    c=(hot,12) if e<1 and q<.5 else (mid,6) if e<2.5 and q<.8 else (low,2.6);dot(a,x+v[0]*rr,y+v[1]*rr,z+v[2]*rr-9*q*q*(rr/R_),M(c[0],1,c[1]))
def lamps(road):
    """길목의 가로등. 밤에는 그 사이에 색 전구가 켜진다."""
    cs=[M(c,.35,11) for c in ('#ffd27a','#ff9d4d')]
    for i in range(1,4):
        for j in range(1,4):
            x,y=i*(T+G)+2,j*(T+G)+2;road.b(x,y,1,x+1,y+1,13,M('#3b4250'));road.b(x-1,y-1,13,x+2,y+2,15,M('#ffe2a0',.3,14))
            for ax in (0,1):                               # 밤에는 가로등 사이로 전구 줄이 처진다
                if not NIGHT or (i if ax==0 else j)==3 or (i+j+ax)%2: continue
                for k in range(1,T+G):
                    q=k/(T+G);z=round(14-20*q*(1-q));p=(x+k,y) if ax==0 else (x,y+k);on=k%8==4
                    road.b(p[0],p[1],z,p[0]+1,p[1]+1,z+1,M('#2a3040'))
                    if on: road.b(p[0],p[1],z-2,p[0]+1,p[1]+1,z,cs[(k//8+i+j)%2])
def town(t):
    n=4*T+5*G;a=np.zeros((n*FN,n*FN,TOP*FN),np.uint16)
    rounded(a,0,1,M('#c9cfd8'),1,1);rounded(a,1,B-2,M('#f4f2ec'),1);rounded(a,B-2,B-1,M('#2f7bff',.0,2.2),1);rounded(a,B-1,B,M('#98a1b0'),1)
    road=V(a,0,0,B-1,(n,n));q=[]
    for k in range(5):
        c=k*(T+G)
        if k in (0,4):                                    # 바깥은 철길, 안쪽은 찻길
            for i in range(1,n-1,3): road.b(c+1,i,0,c+4,i+1,1,M('#a9845a'));road.b(i,c+1,0,i+1,c+4,1,M('#a9845a'))
            for w in (1,3): road.b(c+w,1,0,c+w+1,n-1,1,M('#59616f',f=.2,r=.3));road.b(1,c+w,0,n-1,c+w+1,1,M('#59616f',f=.2,r=.3))
            continue
        for i in range(6,n-6,6):
            if (i-2)%(T+G)>G: road.b(c+2-.5,i,0,c+2.5,i+3,1,M('#dfe4ea'));road.b(i,c+1.5,0,i+3,c+2.5,1,M('#dfe4ea'))
    lo,hi=T+G+2,3*(T+G)+2
    for i in range(2):                                    # 안쪽 길의 택시. 모퉁이마다 한 번 선다
        g=(t+i*2)/4*2;u=(int(g*2)+ease(g*2%1,.12,.88))/4+.03;x,y=ring(lo,hi,u);x2,y2=ring(lo,hi,u+.004);ax=abs(x2-x)>abs(y2-y);l,w=(3.5,1.5) if ax else (1.5,3.5);fx=1 if (x2-x if ax else y2-y)>0 else -1
        road.b(x-l,y-w,1,x+l,y+w,3,M('#ffc53a'));road.b(x-l*.55,y-w*.99,3,x+l*.55,y+w*.99,4,M('#24303f',f=.1,r=.1));road.b(x-.6,y-.6,4,x+.6,y+.6,5,M('#ffffff',.2,4))
        if ax: road.b(x+fx*l-.5,y-1,1,x+fx*l+.5,y+1,2,M('#fff1c0',1,9))
        else: road.b(x-1,y+fx*l-.5,1,x+1,y+fx*l+.5,2,M('#fff1c0',1,9))
    for (i,j),fn in TILES.items():
        s=V(a,G+i*(T+G),G+j*(T+G),B-1);fn(s,t);q+=s.q
    lamps(road);train(road,t)
    tri=lambda u:1-abs((u%1)*2-1)
    who=[(1,1,0,'#1f6bf2','#2a2020'),(1,2,.3,'#ff6a1f','#6b3a1c'),(0,1,.55,'#2ea56e','#20262f'),(0,2,.8,'#ffc53a','#2a2020'),(1,0,.15,'#8a4fe0','#e8c15a'),(0,3,.65,'#e2502e','#2a2020'),(1,3,.45,'#38b6ff','#8a4a22'),(0,0,.9,'#ff7fb6','#2a2020')]
    for ax,seg,ph,top,hair in who:                       # 차가 다니지 않는 가운데 길만 걷는다
        k=seg*(T+G)+G+3+(T-12)*tri(t+ph);c=2*(T+G);hop=1+(int(k)//2)%2;x,y=(k,c+.5) if ax else (c+.5,k);x,y=round(x),round(y);road.man(x,y,hop,top,hair=hair)
        if seg==2 and ax:                                # 주황 옷 주민을 따라가는 강아지
            f=(t+ph)%1<=.5;dx=x+6*(-1 if f else 1);w_,b_=M('#fbf7ee'),M('#2a2420');road.b(dx,y+1,2,dx+4,y+3,4,w_);road.b(dx,y+1,1,dx+1,y+2,2,w_);road.b(dx+3,y+1,1,dx+4,y+2,2,w_)
            h=dx+3 if f else dx-1;road.b(h,y+1,4,h+2,y+3,6,b_);tl=dx-1 if f else dx+4;road.b(tl,y+1+int(S(t,12)>0),4,tl+1,y+2+int(S(t,12)>0),6,w_)
        if seg==3 and ax:                                # 빨간 풍선을 든 아이
            sw=1.2*S(t,2);road.b(x+1,y+3,hop+4,x+2,y+4,hop+5,M('#f0c09a'));[road.b(x+1+sw*k_/9,y+3,hop+5+k_,x+2+sw*k_/9,y+4,hop+6+k_,M('#8b93a1')) for k_ in range(9)];road.sph(x+1.5+sw,y+3.5,hop+17,3,M('#ff2f3f',.05,1.6,f=.08,r=.1))
    balloon(a,t)
    if NIGHT: fireworks(a,t)
    else:
        kite(a,t);r=V(a,G+3*(T+G),G,B-1);r.man(19,28,1,'#ff6a1f',hair='#2a2020')
    return a,q
def single(fn,t):
    n=T+4;a=np.zeros((n*FN,n*FN,(H+B)*FN),np.uint16)
    rounded(a,0,1,M('#c9cfd8'),1,1);rounded(a,1,B-2,M('#f4f2ec'),1);rounded(a,B-2,B-1,M('#2f7bff',0,2.2),1);rounded(a,B-1,B,M('#98a1b0'),1)
    s=V(a,2,2,B-1);fn(s,t);return a,s.q
