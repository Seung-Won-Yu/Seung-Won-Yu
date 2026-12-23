"""RIFT의 세 전장(해안, 철도, 항구)을 한 줄로 이은 장면. 대원이 왼쪽에서 오른쪽으로 달리며 길을 뚫는다.
pano.py <낮밤 0,1> <폭> <시작> <끝> <전체> <패스> <출력> [걸러 그리기]"""
import sys,os,math,time
from render import *
import models
from models import M,V,S,H,INK,ease,pulse,duck,rounded,box
FN=models.FN=2                     # 둥근 것이 매끈하도록 칸을 둘로 쪼갠다
N,D=200,58                                                        # 가로 칸, 앞뒤 칸
ROAD=33                                                           # 대원이 달리는 줄
FOE=((52,'#2e9c86'),(112,'#8a5bf0'),(166,'#e0522b'))
IN,OUT=-14,N+16;run=lambda t:IN+(OUT-IN)*(t/.9)
def wheel(s,x,y,r=2.6): s.f(lambda X,Y,Z:((Y-y)**2+(Z-r-1)**2<=r*r)&(X>=x)&(X<x+2),M('#23272f'),(x,y-r-1,0),(x+2,y+r+1,2*r+3));s.b(x+1.6,y-.8,r+.2,x+2.4,y+.8,r+1.8,M('#c9ced6'))
def palm(s,x,y,h,t,p):
    tr=M('#9b6b3f');k=.9*S(t,2,p)
    for z in range(h): s.b(x-1+z*z*.004,y-1+z*.12,z+1,x+1+z*z*.004,y+1+z*.12,z+2,tr if z%4 else M('#83552f'))
    c=np.array([x+h*h*.004,y+h*.12,h+1.])
    for i in range(7):
        a=i*2*math.pi/7+.3;q=c+np.array([math.cos(a)*6,math.sin(a)*6+k*.6,2.2]);e=c+np.array([math.cos(a)*10.5,math.sin(a)*10.5+k,-3.4+k*.4]);g=M(('#3f9a4a','#55b45a')[i%2]);s.seg(c,q,1.5,g);s.seg(q,e,1.15,g)
    for a in (.5,2.6,4.6): s.sph(c[0]+1.7*math.cos(a),c[1]+1.7*math.sin(a),h-.4,1.2,M('#6b4327'))
def foe(s,y,z,c,t,hit,x=ROAD):
    """걸어 다니는 상자 로봇. 맞으면 하얗게 번쩍인다."""
    b=M('#ffffff',.6,6) if hit else M(c);k=1 if S(t,8)>0 else 0
    for i,(dx,dy) in enumerate(((0,0),(0,7),(6,0),(6,7))): s.b(x+dx,y+dy,z,x+dx+2,y+dy+2,z+2+(k if i%2 else 1-k),M('#2b303a'))
    s.b(x-1,y-1,z+3,x+9,y+10,z+12,b);s.b(x,y,z+12,x+8,y+9,z+13,M('#dfe4ea') if not hit else b);s.b(x+9,y,z+6,x+10,y+9,z+10,M('#1c2029'));ey=M('#ff4133',1.4,11)
    for dy in (1,6): s.b(x+9.4,y+dy,z+7,x+11,y+dy+2,z+9,ey)
    s.b(x+3,y+4,z+13,x+4,y+5,z+16,M('#2b303a'));s.sph(x+3.5,y+4.5,z+16.6,1.2,ey)
def marco(s,y,z,t,x=ROAD):
    st=S(t,13)>0;fire=pulse(t*7,.1,.72);kick=1 if fire and pulse(t*48,0,.45) else 0;y=round(y);br,sk=M('#8b6b3e'),M('#e9b184')
    s.b(x,y+(-1 if st else 2),z,x+2,y+(2 if st else 5),z+2,br);s.b(x+3,y+(4 if st else 0),z,x+5,y+(7 if st else 3),z+2,br);s.b(x,y+1,z+2,x+5,y+5,z+4,br)
    s.b(x,y,z+4,x+5,y+6,z+10,M('#a5281e'));s.b(x+4,y+1,z+5,x+6,y+5,z+9,sk);s.b(x-1,y-1,z+10,x+6,y+7,z+16,sk);s.b(x-2,y-2,z+14,x+7,y+8,z+16,M('#c8202a'));s.b(x-2,y-2,z+16,x+6,y+7,z+20,M('#f3c33c'))
    for k in range(4): s.b(x+1,y-3-k*1.5,z+14-k*.4+.8*S(t,13,k*.12),x+3,y-1.5-k*1.5,z+15.6-k*.4+.8*S(t,13,k*.12),M('#c8202a'))
    for dy in (2,5): s.b(x+6,y+dy,z+11.6,x+6.9,y+dy+1,z+14,M(INK))
    s.b(x+5,y+3-kick,z+6,x+8,y+15-kick,z+9,M('#3a3f48',f=.2,r=.3));s.b(x+5,y+6-kick,z+4,x+7,y+8-kick,z+6,M('#23272f'))
    if kick: s.b(x+4,y+14,z+5,x+9,y+17,z+10,M('#ffd35a',1.8,12))
def scene(t):
    a=np.zeros((D*FN,N*FN,62*FN),np.uint16);s=V(a,0,0,0,(D,N))
    rounded(a[:,:,:],0,1,M('#c9cfd8'),1,1);rounded(a,1,4,M('#f4f2ec'),1);rounded(a,4,5,M('#2f7bff',0,2.2),1);rounded(a,5,6,M('#98a1b0'),1)
    g=V(a,0,0,6,(D,N));sd,gr,cc=M('#ecd29a'),M('#a98f6a'),M('#aab3c0')
    g.b(1,1,0,D-1,68,1,sd);g.b(1,68,0,D-1,134,1,gr);g.b(1,134,0,D-1,N-1,1,cc)
    for y in range(70,133,5): g.b(2+(y*7%26),y,0,4+(y*7%26),y+1,1,M('#93795a'))
    wa,wb=M('#2f9fc9',f=.06,r=.08),M('#7fd3ea',.05,.9)          # 앞바다
    box(a,47,1,5,D-1,N-1,6,wa);box(a,47,1,6,D-1,N-1,7,0);edge=lambda y:47+1.2*math.sin(y*.13)+.9*S(t,3,y*.01);u=1/FN
    for y in np.arange(1,N-1,u):
        e=edge(y);z=1 if y<68 else 2;m=sd if y<68 else M('#6b5136') if y<134 else M('#8791a1');box(a,44,y,6,min(e,D-1) if y<68 else 47,y+u,6+z,m)
        if y<68: box(a,e+1,y,5,47,y+u,6,wa);box(a,e+1,y,6,47,y+u,7,0);box(a,e,y,6,e+1,y+u,7,M('#ffffff',.1,1.2))
        for x in range(49,D-2,3):
            if math.sin(x*.9+y*.34-2*math.pi*t*3)>.8: box(a,x,y,5,x+1,y+u,6,wb)
    # ---- 해안 ----
    palm(g,12,17,25,t,0);palm(g,20,40,19,t,.4);[g.f(lambda X,Y,Z:((X-24)**2+(Y-25)**2)<=(8.2-(Z-14)*2.2)**2,M('#ffffff'),(15,16,14),(33,34,18))]
    g.f(lambda X,Y,Z:(((X-24)**2+(Y-25)**2)<=(8.2-(Z-14)*2.2)**2)&(np.floor((np.arctan2(Y-25,X-24)+math.pi)/(math.pi/4)).astype(int)%2==0),M('#ff5a4d'),(15,16,14),(33,34,18));g.b(24,25,1,25,26,14,M('#c9ced6'))
    g.b(21,29,1,30,37,2,M('#2f7bff'));g.b(21,30,1,30,31,2,M('#ffffff'));g.b(21,34,1,30,35,2,M('#ffffff'));g.sph(29,14,3.4,2.5,M('#ffcf3a'));g.b(28.4,11.4,1,29.6,16.6,6,M('#ff5a4d'))
    # ---- 철도 ----
    for y in range(66,136,3): g.b(8,y,0,22,y+1.4,1,M('#7a5a3a'))
    for x in (11,18): g.b(x,64,1,x+1,137,2,M('#c3cad4',f=.3,r=.25))
    rd,bk=M('#d9362c',f=.06),M('#2b3038')
    for y in (76,83,90,97,104,111,119,126): wheel(g,18,y)
    g.b(9,106,4,21,131,6,bk);g.b(10,117,6,20,131,17,rd);g.b(9,116,17,21,132,19,M('#ffc53a'));g.b(12,106,6,19,117,13,rd);g.b(20,120,10,20.8,128,15,M('#bfe6ff',.15,5))
    g.b(14,107,13,17,110,19,bk);g.b(13,106,18,18,111,20,bk);g.b(12,130,8,18,132,11,M('#fff1c0',.8,10))
    g.b(10,72,4,20,102,6,bk);g.b(10,73,6,20,101,8,M('#3d7a5a'));[g.sph(15+((i*5)%5-2),77+i*4.4,9,3.1,M(('#4a4f59','#5a606c')[i%2])) for i in range(6)]
    for k in range(3):
        q=(t*5+k/3)%1;r_=1.4+q*2.2;g.sph(15.5-q*2,108.5-q*9,21+q*11,r_ if q<.75 else r_*(1-q)/.25,M('#ffffff',.1,.3))
    on=pulse(t*8,0,.5);g.b(27,70,1,28,71,17,M('#5b6472'));g.b(26,66,14,29,75,18,bk)
    for i,y in enumerate((67.4,72)): g.b(28.6,y,14.8,29.8,y+2.2,17.2,M('#ff3b30',2,14) if on==(i==0) else M('#5a1f1c'))
    # ---- 항구 ----
    for i,(x,y,z,c) in enumerate(((8,140,1,'#2f6fd0'),(8,140,9,'#ffc53a'),(8,157,1,'#2ea56e'))): g.b(x,y,z,x+10,y+15,z+8,M(c));[g.b(x+9.4,y+1+k*2,z+1,x+10.4,y+2+k*2,z+7,M(('#2458a8','#d9a11f','#1f8553')[i])) for k in range(7)]
    o1,o2=M('#e4682a'),M('#b94e1c')
    for x in (6,16):
        for y in (176,186): g.b(x,y,1,x+2,y+2,32,o1)
    g.b(5,175,31,19,189,33,o2);g.b(8,177,33,16,187,40,o1);g.b(16,179,35,17,185,39,M('#bfe6ff',.2,6));g.b(10,146,40,14,192,41,o1);g.b(10,148,44,14,188,45,o2);[g.b(10,y,41,14,y+1,44,o1) for y in range(148,190,5)];g.b(9,189,37,15,194,42,M('#4b5160'))
    hy=152+2.4*S(t,2);hx=12;lag=152+2.4*S(t-.03,2);hz=24+2*S(t,2,.3);g.seg((hx,152,40),(hx,(152+hy)/2+.4,(40+hz)/2+3),.9,M('#2b2b30'));g.seg((hx,(152+hy)/2+.4,(40+hz)/2+3),(hx,lag,hz+6),.9,M('#2b2b30'))
    g.b(hx-4,lag-7,hz,hx+4,lag+7,hz+7,M('#e0522b'));g.b(hx+3.4,lag-5,hz+1,hx+4.6,lag-4,hz+6,M('#b43c1c'));g.b(hx+3.4,lag+3,hz+1,hx+4.6,lag+4,hz+6,M('#b43c1c'))
    [g.cyl(41,y,1,5,1.5,M('#ffc53a')) for y in (142,160,178)]
    duck(V(a,0,86+int(10*S(t)),5,(D,60)),52,22,t)
    # ---- 대원과 로봇 ----
    y=run(t)
    for i,(fy,c) in enumerate(FOE):
        th=.9*(fy-27-IN)/(OUT-IN)                               # 대원이 가까이 왔을 때 터진다
        if t<th: near=th-t;foe(g,fy,1,c,t,near<.06 and pulse(near*60,0,.5))
        else:
            q=(t-th)/.1
            if q<.16: g.sph(ROAD+4,fy+4.5,8,5+22*q,M('#ffe9a8',2.4,16))
            if q<1:
                for k in range(16): an=k*2.399;sp=6+9*((k*37%10)/10);g.b(*[v for p in [(ROAD+4+math.cos(an)*sp*q,fy+4+math.sin(an)*sp*q+5*q,max(1,8+20*q-30*q*q+k%3))] for v in (p[0],p[1],p[2],p[0]+2.4*(1-q)+.6,p[1]+2.4*(1-q)+.6,p[2]+2.4*(1-q)+.6)],M((c,'#ffc53a','#dfe4ea','#ff8a3c')[k%4],.3,4))
            gap=(fy+4-y-6)
            if gap>0 and q>.3: gz=4+1.4*abs(S(t,6));g.sph(ROAD+4,fy+4.5,gz+2,2.6,M('#ffd23f',.6,7,f=.1,r=.2))                 # 떨어진 부품을 줍는다
            if t>.9: p=ease(t,.905+i*.02,.95+i*.02,1.3);z=1+44*(1-p*p) if p<1 else 1;foe(g,fy,round(z),c,t,False) if z<44 else None
    if -10<y<N+4:
        hopz=0
        marco(g,y,1,t)
        nxt=min([fy for fy,_ in FOE if t<.9*(fy-27-IN)/(OUT-IN)] or [N+40])
        for k in range(2):
            p=(t*24+k/2)%1;by=y+18+p*26
            if by<nxt and by<N-3 and pulse(t*7,.12,.86): g.b(ROAD+5,by,7,ROAD+8,by+5,9,M('#ffd35a',1.6,11))
    return a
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
