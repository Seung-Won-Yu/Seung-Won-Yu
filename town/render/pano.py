"""한바탕의 고을 셋(장터골, 갈대나루, 가문 산성)을 한 줄로 이은 장면. 도깨비가 왼쪽에서 오른쪽으로 뛰며 귀신 떼를 터뜨리고 강철이까지 때린다.
pano.py <낮밤 0,1> <폭> <시작> <끝> <전체> <패스> <출력> [걸러 그리기]"""
import sys,os,math,time
from render import *
import models
from models import M,V,S,H,INK,ease,pulse,duck,rounded,box,taper,flame,ell,dokkaebi,egg,puff,beat,lantern,choga,ginkgo,reeds,jar
FN=models.FN=3                     # 둥근 것이 매끈하도록 칸을 셋으로 쪼갠다
N,D=200,58                                                        # 가로 칸, 앞뒤 칸
ROAD=33                                                           # 도깨비가 뛰는 줄
A1,A2=67,134                                                      # 고을이 바뀌는 자리
IN,OUT=-16,N+18;V_=(OUT-IN)/.88;run=lambda t:IN+V_*t;when=lambda y:(y-IN)/V_
HOPS=((12,36,11),(58,84,11),(100,124,11),(142,172,21))            # 뛰는 자리, 내려치는 자리, 높이
MOBS=[(ROAD+a,b,h) for h,(_,q,_) in enumerate(HOPS[:3]) for a,b in ((3,q+7),(-7,q+11),(8,q+15),(-3,q+18),(5,q+24),(-8,q+23))]
def stall(s,x,y,c,c2):
    """장터의 좌판. 푸른 차양 아래에 과일이 담긴 소쿠리가 있다."""
    wd=M('#8a5a34');[s.b(a,b,1,a+1,b+1,17,wd) for a in (x,x+9) for b in (y,y+17)];s.b(x+2,y-.5,1,x+11,y+18.5,6,M('#a66e40'));s.b(x+2,y-.5,5,x+12,y+18.5,6,M('#c08650'))
    s.f(lambda X,Y,Z:np.abs(Z-(19.5-(X-x+1)*.36))<=.8,lambda X,Y,Z:np.where(np.floor((Y-y+2)/2.75)%2<1,M(c),M(c2)),(x-1.5,y-2,14),(x+13,y+20,22))
    for i,q in enumerate(('#e8392f','#7fbf3a','#f6b52a','#fff3e0','#e8392f','#f08a2a')):
        a,b=x+4.5+(i//3)*4.4,y+3+(i%3)*6;s.cyl(a,b,6,7.2,2.3,M('#d9a75e'),2.6);[s.sph(a+.95*math.cos(v),b+1.05*math.sin(v),7.9,1.,M(q)) for v in (0,1.57,3.14,4.71)];s.sph(a,b,9.1,1.,M(q))
def rope(s,p,q,n,t,ph=0,k=.9):
    """두 기둥 사이에 늘어진 줄에 청사초롱을 단다."""
    p,q=np.array(p,float),np.array(q,float);f=lambda u:p+(q-p)*u-np.array([0,0,7.*u*(1-u)])
    for i in range(24): s.seg(f(i/24),f((i+1)/24),.36,M('#3a2a22'))
    for i in range(n): c=f((i+.5)/n);lantern(s,c[0],c[1],c[2]-.2,k,.5*S(t,2,ph+i*.2))
def wall(s,x0,x1,y0,y1,h):
    """산성의 돌담. 돌마다 빛깔이 조금씩 다르다."""
    c=np.array([M(v) for v in ('#b9a58c','#a8947c','#c6b49b','#9c8871')],np.uint16);dk=M('#7d6a56')
    def st(X,Y,Z): r_=np.floor(Z/3.2);u=(Y+(r_%2)*2.7)/5.4;k=np.floor(u);e=(np.abs(u%1-.5)>.46)|(np.abs((Z/3.2)%1-.5)>.43);return np.where(e,dk,c[((k*7+r_*5)%4).astype(int)])
    s.f(lambda X,Y,Z:(X>=x0)&(X<x1)&(Y>=y0)&(Y<y1)&(Z<h),st,(x0,y0,1),(x1,y1,h))
    for y in np.arange(y0,y1-2,5): s.f(lambda X,Y,Z:Z<h+3.2,st,(x1-3,y,h),(x1,y+3.2,h+3.2))
def gangcheori(s,x,y,z,t,hit=False,mad=0.):
    """가뭄을 부르는 강철이. 검푸른 용 머리에 불꽃 갈기가 있고, 몸은 산성 뒤로 굽이친다."""
    P=lambda a,b,c:(x+a,y+b,z+c);bd=M('#ffffff',.8,7) if hit else M('#2c4a78');dk=M('#ffffff',.8,7) if hit else M('#1c3156');g=M('#ffc04d',.15,2,f=.1,r=.25);F=('#ff5a1f','#ff9a2e','#ffe08a')
    for i,(b,c,l) in enumerate(((0,9,9.),(-5,8,8.),(5,8,8.),(-9.5,4,8.5),(9.5,4,8.5),(-11,-1,7.),(11,-1,7.),(-9.5,-5.5,6.),(9.5,-5.5,6.),(-2.6,9,11.),(2.6,9,11.))): v=np.array([-2.,b,c]);v2=v/np.linalg.norm(v);flame(s,P(-1.5,b*.62,c*.62),P(-2.5,b+v2[1]*l*.75,c+v2[2]*l*.75),2.5,t,i*.13,F,(.3,.6,1.),(4,8,12))
    ell(s,P(0,0,0),8.6,bd,(.9,1.02,.92));ell(s,P(5.6,0,-2.6),6.,bd,(.95,1.02,.72));ell(s,P(5.2,0,-7.2-1.4*mad),4.7,dk,(1.,1.05,.55));ell(s,P(7.4,0,-5.2-.6*mad),4.4,M('#7c1420'),(.92,.98,.5+.22*mad))
    for b in (-3.2,-1.2,1.2,3.2): taper(s,P(10.2-abs(b)*.25,b,-3.8),P(10.8-abs(b)*.25,b,-6.4-(abs(b)>2)*1.3),.8,.25,M('#fff8e6'))
    for b in (-2.4,2.4): taper(s,P(9.4,b,-7.6-1.4*mad),P(9.9,b,-5.2-1.4*mad),.7,.25,M('#fff8e6'))
    for b in (-1,1):
        ell(s,P(10.6,b*2.,-.9),1.15,dk);ell(s,P(6.4,b*4.,2.6),2.05,M('#ffd23f',.6,8),(.7,1.1,.9));ell(s,P(7.9,b*3.7,2.5),.7,M('#1a0c06'),(.6,.7,1.7));taper(s,P(7.6,b*1.4,3.6),P(5.4,b*6.6,6.6),1.2,.6,M('#ff8a2a',.4,6))
        taper(s,P(1.,b*3.6,7.),P(-3.,b*6.4,15.),1.4,.35,M('#e8d2a4'));taper(s,P(-.6,b*4.9,10.6),P(2.2,b*8.2,13.),.8,.3,M('#e8d2a4'))
        w=np.array([10.,b*3.4,-2.2]);
        for i in range(9): u=i/8;v=np.array([10.4-u*1.6,b*(3.4+u*9),-2.2-2.6*math.sin(u*3.1)+u*3.2+.7*S(t,3,u*.4)]);s.seg(P(*w),P(*v),.5,g);w=v
def scene(t):
    tb=beat(t,32);ts=beat(t,16)                               # 흔들리는 것은 세 장, 느린 것은 여섯 장에 한 번만 바뀐다
    a=np.zeros((D*FN,N*FN,66*FN),np.uint16);s=V(a,0,0,0,(D,N))
    rounded(a[:,:,:],0,1,M('#c9cfd8'),1,1);rounded(a,1,4,M('#f4f2ec'),1);rounded(a,4,5,M('#2f7bff',0,2.2),1);rounded(a,5,6,M('#98a1b0'),1)
    models.H=60;g=V(a,0,0,6,(D,N));g1,g1d,g2,g2d,g3,g3d,pt,pt2=[M(v) for v in ('#5c9c55','#4a8648','#3d8f80','#2f7a6e','#cf9558','#a26a3a','#d2a56c','#b98a55')]
    e1=lambda X:A1+2.2*np.sin(X*.23)+1.3*np.sin(X*.61);e2=lambda X:A2+2.*np.sin(X*.27+1)+1.2*np.sin(X*.7)
    def land(X,Y,Z):
        q=(np.sin(X*.33+Y*.17)+np.sin(X*.19-Y*.29+2)+np.sin(Y*.11))>1.15;c=np.where(Y<e1(X),np.where(q,g1d,g1),np.where(Y<e2(X),np.where(q,g2d,g2),g3));p=np.abs(X-ROAD-1.8*np.sin(Y*.07))<=6.3+.7*np.sin(Y*.5);c=np.where(p&(Y<e2(X)),np.where(Y<e1(X),pt,pt2),c)
        u,v=X+3*np.sin(Y*.21),Y+3*np.sin(X*.27);k=(np.abs((u*.105+v*.055)%1-.5)<.035)|(np.abs((u*.06-v*.1)%1-.5)<.032);return np.where((Y>=e2(X))&k,g3d,c)
    g.f(lambda X,Y,Z:Z<1,land,(1,1,0),(D-1,N-1,1))
    wa,wb=M('#2f9fc9'),M('#7fd3ea',.05,.9);bed,bdk=M('#b98352'),M('#8d5d34')          # 앞개울. 산성 앞은 바닥까지 말라 갈라졌다
    ed=lambda Y:46.6+1.1*np.sin(Y*.13)+.6*np.sin(Y*.37);dry=lambda X:e2(X)+5
    s.f(lambda X,Y,Z:X>ed(Y),0,(44,1,6),(D-1,N-1,7));s.f(lambda X,Y,Z:X>ed(Y),lambda X,Y,Z:np.where(Y<dry(X),wa,np.where((np.abs((X*.13+Y*.06)%1-.5)<.05)|(np.abs((X*.05-Y*.11)%1-.5)<.045),bdk,bed)),(44,1,5),(D-1,N-1,6))
    s.f(lambda X,Y,Z:(X>ed(Y)-.1)&(X<=ed(Y)+1.1)&(Y<dry(X)),M('#8a7f6e'),(44,1,5),(50,N-1,6.6))
    for x in range(49,D-2,3):
        for y in np.arange(2,A2+2,1/FN):
            if math.sin(x*.9+y*.34-2*math.pi*tb*3)>.82 and y<A2+3: box(a,x,y,5,x+1,y+1/FN,6,wb)
    # ---- 장터골 ----
    ginkgo(g,13,13,1,17,8.4,tb);choga(g,6,27,18,45,10.5,7.4);stall(g,17,49,'#2f62c8','#f4efe2');jar(g,23.5,24.5,1,1.05,True);jar(g,22.,30.,1,.8);jar(g,25.,46.4,1,.9)
    for y in (22.5,66.): g.b(26,y,1,27,y+1,27,M('#5a3826'));g.sph(26.5,y+.5,27.4,1.1,M('#ffc04d',.1,2))
    rope(g,(26.5,23,26),(26.5,66.5,26),4,ts)
    for x,y in ((43,8),(42.5,33)): reeds(g,x,y,1,4,0,int(y),1.4,2.6)
    # ---- 갈대나루 ----
    wt=lambda X,Y,Z=0.:((X-15)/11.5)**2+((Y-101)/27.5)**2<=1+.06*np.sin(X*.9+Y*.35);g.f(lambda X,Y,Z:((X-15)/12.8)**2+((Y-101)/29)**2<=1+.06*np.sin(X*.9+Y*.35),M('#8f8676'),(1,68,1),(32,134,1.5));s.f(wt,0,(1,68,6),(32,134,8));s.f(wt,wa,(1,68,5),(32,134,6))
    for x in range(6,27,3):
        for y in np.arange(74,129,1/FN):
            if math.sin(x*1.3+y*.36+2*math.pi*tb*2)>.8 and wt(x+.5,y): box(a,x,y,5,x+1,y+1/FN,6,wb)
    by=101+3.2*S(ts);bz=6.2+.35*S(ts,2);bo,bi=M('#8a5a34'),M('#b98350');q=V(a,0,0,0,(D,N))                       # 나룻배
    hull=lambda X,Y,Z,g_=0.:((X-17)/(4.6-g_+(Z-bz)*.25))**2+((Y-by)/(13.4-g_*1.6+(Z-bz)*.55))**2;q.f(lambda X,Y,Z:hull(X,Y,Z)<=1,bo,(10,by-17,bz-1),(24,by+17,bz+4));q.f(lambda X,Y,Z:hull(X,Y,Z,1.1)<=1,0,(10,by-17,bz+1.4),(24,by+17,bz+5));q.f(lambda X,Y,Z:hull(X,Y,Z,1.1)<=1,bi,(10,by-17,bz+.4),(24,by+17,bz+1.4));[q.b(13.4,by+v,bz+2.4,20.8,by+v+1.6,bz+3.4,bi) for v in (-6,4)]
    q.b(16.6,by-9.6,bz+1,17.6,by-8.6,bz+19,M('#5a3826'));q.seg((17,by-9.1,bz+18.6),(17,by-5.,bz+18.9),.45,M('#5a3826'));lantern(q,17,by-5.,bz+18.6,1.05,.5*S(ts,2,.2));taper(q,(15,by+9,bz+2),(12,by+16.5,bz+19),.55,.45,M('#c69a5e'))
    for i,(x,y,n,r_,h) in enumerate(((5,74,12,3.6,17),(7,83,8,3.,14),(4,119,12,3.8,17),(8,128,10,3.2,14),(4,101,9,4.,12),(24,72.5,7,2.4,9),(26,128,7,2.4,9),(43,78,6,2.,6.5),(43,125,6,2.,6.5))): reeds(g,x,y,1,n,0,i+20,r_,h)
    # ---- 가문 산성 ----
    st1,rf,rf2,wr=M('#b9a58c'),M('#2f3a48'),M('#47556a'),M('#c4392b');wall(g,3,9,138,199,15)
    for y in (140.,189.):                                          # 봉화 화로
        g.cyl(24,y+2,1,6,1.1,M('#4b4038'));g.cyl(24,y+2,6,8.6,2.,M('#5b4d43'),3.1);[flame(g,(24+b*.5,y+2+c*.6,8.),(24+b,y+2+c,8+h),1.5,tb,.2*c,('#ff5a1f','#ff9a2e','#ffe08a'),(.5,.8,1.2),(5,9,13)) for b,c,h in ((0,0,8.),(.6,-1.6,5.4),(.6,1.6,5.8))]
    for x,y,h in ((17,146,13),(14,196,15)):                        # 마른 나무
        w_=M('#5e4433');taper(g,(x,y,1),(x,y+1,h),1.2,.6,w_);[taper(g,(x,y+.5+.06*h*v,h*v),(x+b,y+c,h*v+e),.6,.25,w_) for v,b,c,e in ((.55,1.,-5.,5.),(.7,-1.,5.,5.),(.85,2.,-3.4,5.4),(.95,0,3.4,4.6))]
    dn=ease(t,when(HOPS[3][1])+.005,when(HOPS[3][1])+.075,1.7)-ease(t,.93,.985,1.5);th=when(HOPS[3][1]);hit=0<=t-th<.028;yb=172+1.4*S(ts,2);zb=23.5+1.4*S(ts,3,.2)-46*dn;mad=.5+.5*S(ts,4)
    for i in range(26):                                            # 굽이치는 몸
        u=i/25;y=yb+5+u*24;z=zb-6+12.5*math.sin(u*4.4+.35)+1.2*S(ts,2,u);x=9-5*math.sin(u*3);r_=5.2*(1-u*.62)
        if z>-6: g.sph(x,min(y,N-6),z,r_,M('#ffffff',.8,7) if hit else M(('#2c4a78','#26416b')[i%2]));(i%3==1 and z+r_>0) and flame(g,(x,min(y,N-6),z+r_*.8),(x,min(y,N-6)+1.4,z+r_+4.4*(1-u*.5)),1.4,ts,u,('#ff5a1f','#ff9a2e','#ffe08a'),(.3,.6,1.),(4,8,12))
    if zb>-14: gangcheori(g,17,yb,zb,ts,hit,mad)
    if 0<=t-th<.17:                                                # 맞은 자리에 불똥이 튄다
        q=(t-th)/.17
        if q<.2: g.sph(28,172,24,5+22*q,M('#ffe9a8',2.4,16))
        for i in range(22): v=i*2.4;d=22*(1-(1-q)**2)*((i*37%10)/14+.45);g.sph(28+d*.35*math.sin(v*1.7),172+d*math.cos(v),max(1.4,24+d*.8*math.sin(v)-26*q*q),1.7*(1-q)+.3,M(('#ffd84a','#ff8a2e','#ffffff')[i%3],.9,9))
    q=(t-th-.03)/.2
    if 0<q<1:                                                      # 강철이가 쓰러지면 비가 온다
        for i in range(70):
            v=(i*.6180)%1;u=(q*3.2+i*.271)%1;z=47-51*u;x,y=3+((i*13.7)%50),139+((i*7.31)%58)
            if min(q,1-q)*5>v and z>2: g.b(x,y,z,x+.67,y+.67,z+4,M('#8fd8ff',.4,4))
    duck(V(a,0,60+int(9*S(ts)),5,(D,60)),51,20,t)
    # ---- 귀신 떼와 도깨비 ----
    y=run(t);up,ln,z,sq=.25,.45,0.,1.
    for i,(y0,y1,h) in enumerate(HOPS):
        p=(y-y0)/(y1-y0);b=ROAD-(8*math.sin(math.pi*min(1,max(0,p)))**2 if i==3 else 0)
        if 0<=p<1: z=h*(4*p*(1-p) if i<3 else math.sin(math.pi*p**.82));up=ease(p,.02,.4)*(1-ease(p,.7,1.,1.5));ln=-.25+.9*ease(p,.55,1.)
        elif 0<=y-y1<9: up=.0;ln=.62-.02*(y-y1)
        elif 9<=y-y1<16: up=.25*(y-y1-9)/7
        q=(y-y1)/26
        if 0<=q<1 and i<3: R_=3+15*(1-(1-q)**1.8);wd=1.4*(1-q)+.4;c=(ROAD+2,y1+6.5);g.f(lambda X,Y,Z:(np.abs(np.hypot(X-c[0],Y-c[1])-R_)<=wd)&(X<45),M('#ffe08a',1.4,11),(c[0]-19,c[1]-19,1),(c[0]+19,c[1]+19,1.6+1.3*(1-q)))
    st=(('#6a4bd0',('#2f9bff','#63d2ff','#d2f8ff'),'#fff9ee'),('#1f7f78',('#2fc79b','#6ff0c8','#dcfff2'),'#e2fff4'),('#b04a2a',('#ff5a1f','#ff9a2e','#ffe9a0'),'#fff0dc'))
    for i,(mx,my,h) in enumerate(MOBS):
        th=when(HOPS[h][1])+.012+(my-HOPS[h][1]-7)/560;c=st[h];w=.6*S(ts,2,i*.23)
        if t<th: egg(g,mx,my+w,1,tb,i*.21,.92,-.35,c[0],ts,*c[1:])
        else:
            puff(g,mx,my,1,(t-th)/.13,R_=5.4);p=ease(t,.915+.012*(i%6),.96+.006*(i%6),1.6)
            if p>0: egg(g,mx,my+w,1-13*(1-p),tb,i*.21,.92,-.35,c[0],ts,*c[1:])
    if -12<y<N+6: dokkaebi(g,ROAD+(0 if not(HOPS[3][0]<y<HOPS[3][1]) else -4*math.sin(math.pi*(y-HOPS[3][0])/30)),y,1+z+(.5*abs(S(t,17)) if z==0 else 0),tb,up,ln,S(t,17) if z==0 else .6,1.02,.72)
    models.H=48;return a
if __name__=='__main__':
    nts=[int(v) for v in sys.argv[1].split(',')];w,k0,k1,F,P=[int(v) for v in sys.argv[2:7]];out=sys.argv[7];step=int(sys.argv[8]) if len(sys.argv)>8 else 1;E=24
    with R() as r:
        t0=time.time()
        for k in range(k0,k1,step):
            a=scene(k/F);X,Y,Z=[v/FN for v in a.shape];half=Y/2+3;e=math.radians(E);h=round(w*(Z*math.cos(e)+X*math.sin(e))/2/half)//2*2
            for nt in nts:
                im=r.shot(a,[],w,h,nt,(X/2,Y/2,Z/2),half,elev=E,yaw=0,passes=round(P*1.6) if nt else P,seed=k,unit=FN);os.makedirs(f'{out}/pano{nt}',exist_ok=True);Image.fromarray(im).save(f'{out}/pano{nt}/{k:03d}.png',compress_level=1)
        print('pano',w,h,round(time.time()-t0,1),flush=True)
        os._exit(0)              # 브라우저를 닫다가 멈추는 일이 있어 바로 끝낸다
