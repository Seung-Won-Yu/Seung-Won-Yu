"""캡슐 뽑기. 도는 기계 한 장과, 누르면 처음부터 한 번만 재생되는 캡슐 세 장.
gacha.py <machine|red|yellow|blue,…> <낮밤 0,1> <폭> <시작> <끝> <전체> <패스> <출력>"""
import sys,os,math,time
from render import *
import models
from models import M,V,S,T,B,H,W as WH,INK,rounded,ease,pulse,glyph,rune,car,fill,box
FN=models.FN=3                     # 둥근 것이 매끈하도록 칸을 셋으로 쪼갠다
C=dict(red=('#ff4b3e','#ffd2c9','#ef9d8f'),yellow=('#ffc531','#ffedb5','#eccb74'),blue=('#2f7bff','#cfe2ff','#9dbfee'),green=('#2eb872',),pink=('#ff7fb6',),purple=('#8a5bf0',))
def plate(gr,ed):
    n=T+4;a=np.zeros((n*FN,n*FN,(H+B+8)*FN),np.uint16)
    rounded(a,0,1,M('#c9cfd8'),1,1);rounded(a,1,B-2,M('#f4f2ec'),1);rounded(a,B-2,B-1,M('#2f7bff',0,2.2),1);rounded(a,B-1,B,M('#98a1b0'),1)
    s=V(a,2,2,B-1);s.ground(M(gr),M(ed));return a,s
def ball(s,x,y,z,r,c,tip=0.,part='all',day=.03,night=1.0):
    """위는 색, 아래는 흰 캡슐. tip은 기울기(라디안), part로 위나 아래 반쪽만 그린다."""
    top,bot,rim=M(C[c][0],day,night,f=.08,r=.12),M('#fbfaf5',day,night*.8,f=.08,r=.12),M('#d9dde4',day,night*.6);k=math.ceil(r)+1
    u=(-.707*math.sin(tip),.707*math.sin(tip),math.cos(tip))        # 화면에서 좌우로 기운다
    ox,oy,oz=s.o;e=.6 if r>5 else .5;c0=0 if r>5 else -r*.62
    def at(X,Y,Z): X,Y,Z=X-ox-x,Y-oy-y,Z-oz-z;return X*u[0]+Y*u[1]+Z*u[2],X*X+Y*Y+Z*Z
    def on(*p):
        d,l=at(*p);q=l<=r*r
        if part=='top': q=q&(d>=-.2)
        if part=='bot': q=q&(d<=.4)
        return q if part=='all' else q&(l>=(r-1.7)**2)
    def mat(*p): d,l=at(*p);return np.where(d>c0+e,top,np.where(d<c0-e,bot,rim if r>5 else bot))
    x0,y0,z0=max(0,x-k)+ox,max(0,y-k)+oy,max(0,z-k)+oz
    fill(s.a,on,mat,(x0,y0,z0),(min(s.n[0],x+k)+ox,min(s.n[1],y+k)+oy,z+k+oz))
PILE=[]
import random;_r=random.Random(7);cs=['red','yellow','blue','green','pink','purple']
for lv in range(3):
    for i in range(3):
        for j in range(3):
            if i<2 and j<2 and lv<2: continue                     # 속은 보이지 않는다
            PILE.append((12+i*6.3+_r.uniform(-.3,.3),12+j*6.3+_r.uniform(-.3,.3),20.2+lv*5.6+_r.uniform(-.4,.4)-(lv==2)*.8,cs[(i*2+j*3+lv*5)%6],_r.uniform(-.7,.7),_r.random()))
def machine(t):
    """손잡이가 돌고, 캡슐이 들썩이고, 하나가 굴러 나온다."""
    a,s=plate('#ffd9ea','#f3b3d0');rd=M('#ef3b34',f=.07,r=.15);rd2=M('#c9261f');wh=M('#fff8ec');yl=M('#ffc531',f=.08,r=.2);dk=M('#2b2f3a')
    turn=ease(t,.12,.3);shake=pulse(t,.12,.4)
    s.b(7,7,1,29,29,3,dk);s.b(6,6,3,30,30,15,rd);s.b(6,6,14,30,30,16,wh);s.b(5,5,16,31,31,17,rd2)
    for x,y in ((6,6),(28,6),(6,28),(28,28)): s.b(x,y,17,x+2,y+2,35,wh)
    s.b(7,7,17,8,29,34,M('#e9f3ff',.0,.6));s.b(7,7,17,29,8,34,M('#e9f3ff',.0,.6))
    for x,y,z,c,tp,ph in PILE:
        h=1.6*abs(math.sin(math.pi*(t-.12)/.07+ph*3.14))*(1-ease(t,.3,.42)) if shake else 0;ball(s,x,y,z+h,3.15,c,tp+(1.2*turn if shake else 0))
    s.b(5,5,34,31,31,36,rd2);s.b(6,6,36,30,30,38,rd);s.b(9,9,38,27,27,40,rd);s.sph(18,18,41.5,2.6,yl)
    # 왼쪽 면: 손잡이와 나오는 구멍
    s.f(lambda x,y,z:(y-13)**2+(z-9)**2<=4.3**2,wh,(29,8,4),(31,18,14));g=math.pi/4+2*math.pi*turn;v=np.array([0,math.cos(g),math.sin(g)]);p=np.array([31.6,13,9]);s.seg(p-v*3.2,p+v*3.2,1.15,yl);s.sph(32,13,9,1.5,dk)
    s.b(29,20,3,31,28,11,wh);s.b(28,21,3,31,27,10,dk);s.b(30,21,2,34,27,3,wh)
    # 오른쪽 면: 물음표
    q=glyph('?',10*FN,m.FONT);h_,w_=q.shape;e=1/FN;y0=round((18+w_*e/2)*FN)*e
    for i in range(h_):
        for j in range(w_):
            if q[i,j]: s.b(y0-(j+1)*e,30,4+(h_-1-i)*e,y0-j*e,31,4+(h_-i)*e,M('#fff8ec',.15,3))
    for i in range(6): s.b(8.5+i*3.6,29.4,35,10+i*3.6,31.4,36.4,M('#ffe08a',.6,11) if (int(t*12)+i)%3==0 else M('#b98a2a',0,1.5))   # 차양 전구
    for i in range(6): s.b(29.4,8.5+i*3.6,35,31.4,10+i*3.6,36.4,M('#ffe08a',.6,11) if (int(t*12)-i)%3==0 else M('#b98a2a',0,1.5))
    if .4<=t<.97:                                          # 파란 캡슐이 굴러 나와 앞에서 멈춘다
        f=ease(t,.4,.56,1.4);r_=2.7*(1-ease(t,.9,.97));bz=abs(math.sin(math.pi*min(1,(t-.4)/.16)*2))*2.2*(1-f)
        if r_>.6: ball(s,30+4.0*f-.9,24+2.5*f,3.4+bz,r_,'blue',-5*(1-f))
    return a
def scale(p,k):
    """칸 배열을 k배로. 축소와 확대 모두 가까운 칸을 고른다."""
    n=[max(1,round(v*k)) for v in p.shape];I=[np.minimum((np.arange(q)/k).astype(int),v-1) for q,v in zip(n,p.shape)];return p[np.ix_(*I)]
def stamp(a,p,cx,cy,z):
    x,y,z=round(cx*FN-p.shape[0]/2),round(cy*FN-p.shape[1]/2),round(z*FN);x0,y0,z0=max(0,x),max(0,y),max(0,z);x1,y1,z1=[min(n,v+w) for n,v,w in zip(a.shape,(x,y,z),p.shape)]
    if min(x1-x0,y1-y0,z1-z0)<=0: return
    q=p[x0-x:x1-x,y0-y:y1-y,z0-z:z1-z];v=a[x0:x1,y0:y1,z0:z1];v[q>0]=q[q>0]
def cut(fn,t,x0,x1,y0,y1,z0,z1):
    b=np.zeros((T*FN,T*FN,(H+B)*FN),np.uint16);fn(V(b,0,0,0),t);return b[x0*FN:x1*FN,y0*FN:y1*FN,z0*FN:z1*FN].copy()
def prize(k,q):
    """선물. q는 열린 뒤 흐른 시간 0~1"""
    if k=='blue': return cut(car,.18+.72*q,1,35,1,35,4,17)
    if k=='yellow': return cut(rune,.1+.385*min(1,q*1.05),21,36,12,36,1,27)
    b=np.zeros((T*FN,T*FN,H*FN),np.uint16);s=V(b,0,0,0);rd=M('#e8262b',.04,1.1,f=.08,r=.18);s.sph(13,15,9.5,9.2,rd,(1,1,.98));s.sph(13,20.5,10.5,8.4,rd);s.b(12.5,17,18,14.5,19,23,M('#5a3a22'));s.seg((13.5,19,21),(13.5,24.5,23.5),1.9,M('#4fa44a'));s.seg((14.5,20,21.4),(14.5,24,23.2),.8,M('#8fd07a'))
    for y in (13.5,20.5): s.b(20.5,y,9,23.4,y+2,12,M('#1b2130'));s.b(21,y+.2,11,23.6,y+1,12,M('#ffffff',.4,3))
    s.b(21,16.6,7,23.6,19.4,8,M('#1b2130'));[s.b(19.5,y,6.6,23,y+2,8.2,M('#ff8f86',.05,1.2)) for y in (10.4,23.6)]
    return b[3*FN:26*FN,4*FN:31*FN,:25*FN]
def opened(k,t):
    """떨어져 튀고, 세 번 흔들리다가, 열리며 선물이 솟는다. t는 0~1(3.6초)"""
    a,s=plate(C[k][1],C[k][2]);R0=8.6;OPEN=.4;zc=lambda z:z+R0+1
    if t<OPEN:
        if t<.09: q=t/.09;ball(s,18,18,zc(40*(1-q*q)),R0,k,.5*(1-q))
        elif t<.17: q=(t-.09)/.08;ball(s,18,18,zc(4*9*q*(1-q)),R0,k)
        elif t<.21: q=(t-.17)/.04;ball(s,18,18,zc(4*2.5*q*(1-q)),R0,k)
        else:
            q=(t-.21)/(OPEN-.21);w=.34*(.35+q)*math.sin(q*3*2*math.pi);ball(s,18+3.4*w,18-3.4*w,zc(0),R0,k,w)
            if q>.86: s.f(lambda x,y,z:((x-18)**2+(y-18)**2<=(R0+.6)**2)&(np.abs(z-R0-1)<.9),M('#fff6d0',2,18),(6,6,6),(30,30,14))
        return a
    q=(t-OPEN)/(1-OPEN);p=prize(k,q);e=min(1,q/.13);g=.35+.65*(1+1.7*(e-1)**3+.7*(e-1)**2)                 # 살짝 넘쳤다 돌아온다
    up=0 if q>.3 else 4*11*(q/.3)*(1-q/.3);up=up if q<.3 else 4*2.5*((q-.3)/.1)*(1-(q-.3)/.1) if q<.4 else 0
    if q<.42:                                               # 껍데기 두 쪽은 좌우로 날아가 떨어진다
        f=q/.42;z=zc(0)+34*f-52*f*f;r=R0*(1-ease(f,.72,1))
        if r>1: ball(s,18-13*f-3,18+5*f,max(3,z+4),r,k,-4.4*f,'top');ball(s,18+9*f+1,18-13*f,max(3,z-7),r,k,3.6*f,'bot')
    if q<.1: s.sph(18,18,9,R0*(.6+5*q),M('#fff6d0',2.4,20)) if q<.035 else None
    sc={'red':1.0,'yellow':1.12,'blue':1.0}[k];stamp(a,scale(p,g*sc),20,20,B+up)
    for i in range(34):                                     # 색종이
        h=1-2*(i+.5)/34;an=i*2.39996;w=math.sqrt(1-h*h*.6);sp=15+7*((i*37%10)/10);f=q/.62
        if f>1: continue
        z=10+(16+9*((i*53%10)/10))*f*2.1-34*f*f;x,y=20+math.cos(an)*w*sp*(1-(1-f)**2),20+math.sin(an)*w*sp*(1-(1-f)**2)
        if z<1 or f>.8+.2*((i*71%10)/10): continue
        z+=B;d=1+(int(q*30+i)%2);c=M(('#ff4b3e','#ffc531','#2f7bff','#2eb872','#ff7fb6','#ffffff')[i%6],.2,3.2)
        if x>=0 and y>=0 and z>=0: box(a,x,y,z,x+d,y+3-d,z+.7,c)
    return a
if __name__=='__main__':
    names=sys.argv[1].split(',');nts=[int(v) for v in sys.argv[2].split(',')];w,k0,k1,F,P=[int(v) for v in sys.argv[3:8]];out=sys.argv[8];step=int(sys.argv[9]) if len(sys.argv)>9 else 1
    with R() as r:
        for name in names:
            t0=time.time()
            for k in range(k0,k1,step):
                a=machine(k/F) if name=='machine' else opened(name,k/(F-1));n=a.shape[0]/FN
                for nt in nts:
                    im=r.shot(a,[],w,round(w*1.06),nt,(n/2,n/2,21 if name=='machine' else 17),31,passes=round(P*1.6) if nt else P,seed=k,unit=FN);d=f'{out}/{"cap-" if name!="machine" else ""}{name}{nt}';os.makedirs(d,exist_ok=True);Image.fromarray(im).save(f'{d}/{k:03d}.png',compress_level=1)
            print(name,round(time.time()-t0,1),flush=True)
        os._exit(0)              # 브라우저를 닫다가 멈추는 일이 있어 바로 끝낸다
