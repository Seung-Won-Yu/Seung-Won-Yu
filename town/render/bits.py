"""커밋 농장의 밭·작물과 방문자 집 스프라이트. bits.py <출력 폴더>"""
import sys,os,subprocess
from render import *
import models
from models import M,V,rounded,balloon,box,H,W,INK
L=20;FN=models.FN=3                      # 둥근 것이 매끈하도록 칸을 셋으로 쪼갠다
def room(*n): return np.zeros([v*FN for v in n],np.uint16)
def gable(s,x0,y0,x1,y1,z,m,m2=None):
    k=0
    while x0-1+k<x1+1-k: s.b(x0-1+k,y0-1,z+k,x1+1-k,y1+1,z+k+1,m if k%2==0 or not m2 else m2);k+=1
    return z+k
wn=lambda:M('#ffd98a',.12,6); dr=lambda:M('#7a4a2c')
def mail(s,c): s.b(17,3,1,18,4,4,M('#5b6472'));s.b(16,2,4,19,5,6,M(c))
def bush(s,x,y,r=1.8): s.sph(x,y,2,r,M('#58a64a'))
def blue(s):
    s.b(4,5,1,14,16,9,M(W));gable(s,4,5,14,16,9,M('#1f6bf2'),M('#1a5cd6'));s.b(6,13,12,8,15,18,M('#c9ced6'));s.b(13,9,1,14.6,12,6,dr());s.b(13,6,4,14.4,8,7,wn());s.b(13,13,4,14.4,15,7,wn());s.b(7,15,4,11,16.4,7,wn());mail(s,'#1f6bf2');s.man(16,12,1,'#1f6bf2');bush(s,16,17.5)
def orange(s):
    s.b(4,4,1,13,15,8,M(W));s.b(4,4,8,13,15,9,M('#ff6a1f'));s.b(4,6,9,11,15,15,M('#ffe9d6'));s.b(3,5,15,12,16,17,M('#ff6a1f'));s.b(12,6,1,13.6,9,6,dr());s.b(12,11,3,13.4,14,6,wn());s.b(10,8,11,11.4,10,14,wn());s.b(10,12,11,11.4,14,14,wn());s.b(6,14,3,10,15.4,6,wn());s.b(6,14,11,9,15.4,14,wn());mail(s,'#ff6a1f');s.man(16,10,1,'#ff6a1f',hair='#6b3a1c');bush(s,5,17.5);bush(s,16,17)
def green(s):
    g=M('#bfe8d6',.06,.75,f=.08,r=.1);fr=M('#1f8a5b');s.b(4,4,1,14,16,8,g)
    for q in (4,8,12,15): s.b(13,q,1,14.5,q+1,9,fr);s.b(4,q,8,14.5,q+1,9,fr)
    for q in (4,8,13): s.b(q,15,1,q+1,16.5,9,fr)
    k=gable(s,5,5,13,15,9,g,fr);s.b(13,8,1,14.6,8.6+3,7,M('#2ea56e'));s.b(4,4,1,15,17,2,M('#c8b28c'));[s.sph(x,17.6,2,1.4,M(c)) for x,c in ((6,'#ff5d73'),(10,'#ffd93b'),(14,'#ff5d73'))];mail(s,'#2ea56e');s.man(16,10,1,'#2ea56e',hair='#20262f')
def yellow(s):
    a,b=M('#ffc53a'),M('#f29b1c')                             # 앞이 열린 삼각 텐트
    for z in range(11):
        y0,y1=3+z*.62,16.5-z*.62;s.b(3,y0,1+z,14,y1,2+z,a);[s.b(x,y0,1+z,x+2,y1,2+z,b) for x in (5,9,13)]
        if z<8: s.b(12,y0+1.6+z*.34,1+z,15,y1-1.6-z*.34,2+z,M('#4a3115') if z else M('#c8b28c'))
    s.b(4,9,12,14,11,13,b);s.b(3,9.4,1,4,10.4,17,M('#8b6b3e'));s.b(3,10.4,13.4,4,15,17,M('#e2502e'))
    for y in (2,17): s.b(13,y,1,14,y+1,2,M('#7a5a3a'))
    s.cyl(17,15.5,1,2,1.9,M('#737985'));s.cyl(17,15.5,2,5.4,1.2,M('#ff8a2a',1,9),.3);s.man(16.4,4,1,'#e2502e',hair='#c98a2a')
def pink(s):
    p,q=M('#ff9ec7'),M('#f27fb0');s.cyl(9,9,1,15,5,p);[s.cyl(9,9,z,z+1,5.3,q) for z in (1,8,14)];s.cyl(9,9,15,24,6,M('#8a4fe0'),.4);s.b(8.5,8.5,23,9.5,9.5,26,M('#ffd93b',.4,5));s.b(12,8,1,14.6,11,6,dr());s.b(13,8,10,14.4,10,13,wn());s.b(8,13,4,10,14.4,7,wn());s.b(8,13,10,10,14.4,13,wn());mail(s,'#8a4fe0');s.man(16,10,1,'#8a4fe0',hair='#e8c15a');bush(s,16,17);bush(s,4,17)
def white(s):
    i,j=M('#cfe5fb'),M('#8dbdea');s.sph(8.5,9.5,1,7.6,i);
    for z in (3,6): s.f(lambda x,y,c:((x-8.5)**2+(y-9.5)**2+(c-1)**2<=7.7**2)&((x-8.5)**2+(y-9.5)**2+(c-1)**2>=6.6**2)&(np.abs(c-z-.5)<.5),j,(0,0,0),(L,L,12))
    s.b(12,7,1,18,13,7,i);s.b(12,7,6,18,13,7,j);s.b(17,8.6,1,18.4,11.6,5,M('#ffcf7a',.3,7));s.sph(5,17,2.6,2,M('#f4f9ff'));s.sph(5,17,5.6,1.4,M('#f4f9ff'));s.b(6,16.6,5,8,17.4,6,M('#ff8a2a'));s.man(16,15,1,'#38b6ff',hair='#38b6ff')
def empty(s):
    d=M('#aeb8c6')
    for k in range(2,18,4): s.b(k,2,1,k+2,3,2,d);s.b(k,17,1,k+2,18,2,d);s.b(2,k,1,3,k+2,2,d);s.b(17,k,1,18,k+2,2,d)
    s.b(9,9.5,1,10,10.5,7,M('#8b6b3e'));s.b(10,5,6,11,15,14,M('#1f6bf2',.05,.9));b=M('#ffffff',.2,2.2);s.b(10.6,7,9.4,12,13,11,b);s.b(10.6,9,7,12,11,13,b)
HOUSES=dict(blue=blue,orange=orange,green=green,yellow=yellow,pink=pink,white=white,empty=empty)
def how1(s):
    """건물: 아래부터 한 칸씩 쌓이는 집"""
    t=room(L+2,L+2,34);v=V(t,1,1,3,(L,L));blue(v);X,Y,Z=np.meshgrid(*[np.arange(p*FN)//FN for p in (L,L,27)],indexing='ij');Z=Z+1;p=np.s_[FN:(1+L)*FN,FN:(1+L)*FN,4*FN:31*FN];q=t[p].copy()
    q[(Z>8+(X-Y)*.32)|(X>15)|(Y>16)]=0;w=s.a[p];w[q>0]=q[q>0]
    for x,y,z,c in ((5,12,14,'#1f6bf2'),(10,13,17,'#1f6bf2'),(7,15,20,W),(13,13,12,W),(12,16,22,'#ff6a1f')): s.b(x,y,z,x+2,y+2,z+2,M(c))
    s.b(3,17,1,7,19,3,M(W));s.b(4,17,3,6,19,5,M('#1f6bf2'));s.man(16,8,1,'#ff6a1f')
def how2(s):
    """빛: 해에서 나온 빛줄기가 지붕과 바닥에서 튄다"""
    s.b(3,3,1,11,12,8,M(W));gable(s,3,3,11,12,8,M('#ff6a1f'),M('#ea5a12'));s.b(10,6,1,11.6,9,6,dr());yl=M('#ffd23f',1.5,4)
    P=[np.array(p,float) for p in ((3,17,25),(9,8,14),(16,14,1.5),(18,18,10))];s.sph(*P[0],3.3,M('#ffc21f',2.2,4.5))
    for p,q in zip(P,P[1:]):
        n=int(np.linalg.norm(q-p)/2.1)
        for k in range(1,n): c=p+(q-p)*k/n;s.b(c[0],c[1],c[2],c[0]+1,c[1]+1,c[2]+1,yl)
def how3(s):
    """움직임: 사과 한 알이 튀는 길을 여러 장으로"""
    for k in range(7):
        q=k/6;x,y,z=17-14*0-6*q-2,2.5+15*q,2.6+4*12.5*q*(1-q);c=('#ffd9d6','#ffc2be','#ffa6a0','#ff8780','#ff6a62','#f8443c','#e8262b')[k];s.sph(x,y,z+.4,1.5+.17*k,M(c))
    s.b(11,17.4,5.4,12,18.4,7,M('#5a3a22'));s.b(6,3,1,8,5,2,M('#7fbf5a'))
def how4(s):
    """농장과 거리: 밭과 새집이 저절로 바뀐다"""
    s.b(10,2,0,19,18,1,M('#7a5138'));[s.b(11+i*4,3+j*4,0,14+i*4,6+j*4,1,M('#93664a')) for i in range(2) for j in range(4)]
    g,g2=M('#57b84a'),M('#3f9a3c')
    for i,(h,c) in enumerate(((2,None),(4,'#ffcf3a'),(6,'#ffcf3a'),(8,'#2f7bff'))): s.b(15.6,3.6+i*4,1,17,5+i*4,1+h,g2);s.b(15,3+i*4,1,18,6+i*4,2+h*.4,g);c and s.b(15,3+i*4,h,18,6+i*4,h+2.4,M(c,.1,2))
    for i,h in enumerate((8,6,3,2)): s.b(11.6,3.6+i*4,1,13,5+i*4,1+h,g2);s.b(11,3+i*4,1,14,6+i*4,2+h*.4,g);h>4 and s.b(11,3+i*4,h,14,6+i*4,h+2.4,M('#ff7fb6',.1,2))
    s.b(2,4,1,8,11,7,M(W));gable(s,2,4,8,11,7,M('#8a5bf0'),M('#7746e0'));s.b(7,6.4,1,8.6,9,5,dr());s.sph(5,15,4,2.6,M('#57b84a'));s.b(4.6,14.6,1,5.6,15.6,3,M('#6b4a34'))
HOWS=dict(how1=how1,how2=how2,how3=how3,how4=how4)
def lot(fn):
    n=L+2;a=room(n,n,34);rounded(a,0,2,M('#f4f2ec'),1);rounded(a,2,3,M('#2f7bff',0,2.2),1);rounded(a,3,4,M('#98a1b0'),1)
    s=V(a,1,1,3,(L,L));s.ground(M('#9ad06a') if fn is not empty else M('#d5dce6'));import models;fn(s);return a
def field():
    c=6;X,Y=7*c+4,7*c+4;a=room(X,Y,8);rounded(a,0,3,M('#f4f2ec'),1);rounded(a,3,4,M('#2f7bff',0,2.2),1);rounded(a,4,5,M('#98a1b0'),1);box(a,2,2,4,X-2,Y-2,5,M('#7a5138'))
    for i in range(7):
        for j in range(7): box(a,3+i*c,3+j*c,4,7+i*c,7+j*c,5,M('#93664a'))
    return a
def crop(k):
    a=room(14,14,18);s=V(a,4,4,0,(10,10));x=y=3
    g,g2=M('#57b84a'),M('#3f9a3c')
    if k==1: s.b(2.3,2.3,0,3.7,3.7,1.4,g2);s.b(1,2,1.4,5,4,2.6,g)
    if k==2: s.b(1,1,0,5,5,2,g2);s.b(2,2,2,4,4,4,g)
    if k==3: s.b(1,1,0,5,5,3,g2);s.b(2,2,3,4,4,6,g);s.b(1,1,3,2,2,5,M('#ffcf3a',.1,1.2));s.b(4,3,3,5,4,5,M('#ffcf3a',.1,1.2));s.b(2,4,3,3,5,6,M('#ffcf3a',.1,1.2))
    if k==4: s.b(2.4,2.4,0,3.6,3.6,7,g2);s.b(1,2,2,5,4,3,g);b=M('#2f7bff',.1,3.4);s.b(1,2,7,5,4,9,b);s.b(2,1,7,4,5,9,b);s.b(2,2,8,4,4,10,M('#ffd93b',.2,5))
    return a
def tractor():
    a=room(26,30,20);s=V(a,6,4,0,(16,24));r=M('#e8402f');k=M('#1b1f27')
    s.b(3,4,3,9,18,7,r);s.b(3,4,7,9,10,13,M('#bfe0ff',.05,1.5,f=.08));s.b(2,3,13,10,11,14,r);s.b(5,15,7,6,16,11,k);s.b(4,18,4,8,19,6,M('#fff1c0',.8,9))
    for x in (1,9): s.f(lambda X,Y,Z,x=x:((Y-7)**2+(Z-4)**2<=16)&(X>=x)&(X<x+2),k);s.f(lambda X,Y,Z,x=x:((Y-16)**2+(Z-2.6)**2<=6.8)&(X>=x)&(X<x+2),k)
    s.f(lambda X,Y,Z:((Y-7)**2+(Z-4)**2<=3)&(X>=10.5)&(X<12),M('#ffc53a'));return a
def sky():
    a=room(22,22,46);balloon(a,.05,(11,11,31),.68);return a
def capsule():
    from gacha import ball
    a=room(22,22,22);ball(V(a,1,1,1,(20,20)),10,10,10,8,'blue',.35);w=np.unique(a[FN:21*FN,FN:21*FN,2*FN:7*FN]);a[np.isin(a,w[w>0])]=M('#ffc93a',.2,2.5);return a
def cup():
    """자랑 구역의 금빛 트로피"""
    a=room(26,26,30);s=V(a,2,2,0,(22,22));g,g2,k=M('#ffc21f',.12,2.2,f=.12,r=.2),M('#e09a00',.05,1.2,f=.1,r=.3),M('#2b313b',0,.25);c=11
    s.b(c-5,c-5,0,c+5,c+5,3,k);s.b(c-4,c-4,3,c+4,c+4,4,g2);s.cyl(c,c,4,6,2.6,g2);s.cyl(c,c,6,10,1.4,g);s.cyl(c,c,10,14,3,g,6.6);s.cyl(c,c,14,22,6.6,g,7.4);s.cyl(c,c,21,23,6,0,6)
    for d in (-1,1):                                           # 화면 양옆으로 난 손잡이
        for q in np.linspace(-1.35,1.35,15): r=7.6+4*math.cos(q);s.b(c+d*r*.707-.9,c-d*r*.707-.9,16+4.4*math.sin(q)-.9,c+d*r*.707+.9,c-d*r*.707+.9,16+4.4*math.sin(q)+.9,g2)
    return a
def bucket():
    """모래놀이 양동이와 삽"""
    a=room(26,30,32);s=V(a,1,1,0,(24,28));r,w,sd,y=M('#ef3b34',0,.7,f=.08),M('#fbf7ee',0,.6),M('#f0cf8a',0,.5),M('#2f7bff',0,.9,f=.08)
    s.cyl(11,11,0,13,5.4,r,8);s.cyl(11,11,5,7,6.6,w,6.9);s.cyl(11,11,12,14,8.6,r);s.sph(11,11,13,7.4,sd,(1,1,.62));s.cyl(11,11,17,19,1.6,sd,.6)
    for k in np.linspace(0,math.pi,25): s.b(11+8*math.cos(k)*.707-.7,11-8*math.cos(k)*.707-.7,13+11*math.sin(k)-.7,11+8*math.cos(k)*.707+.7,11-8*math.cos(k)*.707+.7,13+11*math.sin(k)+.7,w)
    s.seg((17,21,3),(17,21,17),1.1,y);s.b(14,20,0,20,22,8,y);s.b(14.6,20,8,19.4,22,9,y);s.b(13.6,20,17,20.4,22,19,y);return a
def bricks():
    """장난감 벽돌 세 장. 누르는 버튼과 같은 모양"""
    a=room(28,32,30);s=V(a,1,1,0,(26,30))
    for x0,y0,z,w,c in ((3,2,0,24,'#2f7bff'),(3,6,8,16,'#ffc21f'),(3,2,16,16,'#ef3b34')):
        m=M(c,0,.9,f=.08);s.b(x0,y0,z,x0+16,y0+w,z+8,m)
        for i in range(2):
            for j in range(w//8): s.cyl(x0+4+i*8,y0+4+j*8,z+8,z+10,2.6,m)
    return a
def cut(im):
    """그림자를 빼고 물건만 남긴다."""
    im=im.copy();im[...,3]=np.clip((im[...,3].astype(int)-176)*255//79,0,255);ys,xs=np.where(im[...,3]>8);return im[ys.min():ys.max()+1,xs.min():xs.max()+1]
PROPS=dict(cup=cup,bucket=bucket,bricks=bricks)
def save(im,p,q=84):
    t=p+'.png';Image.fromarray(im).save(t);subprocess.run(['cwebp','-quiet','-q',str(q),'-alpha_q','100','-m','6',t,'-o',p+'.webp'],check=True)
def fade(im,m=.055):
    """그림자와 불빛이 그림 끝에서 네모나게 잘리지 않도록 가장자리에서 옅어지게 한다. 건물은 그대로 둔다."""
    h,w=im.shape[:2];n=w*m;x,y=np.meshgrid(np.arange(w),np.arange(h));d=np.minimum(np.minimum(x,w-1-x),np.minimum(y,h-1-y))/n;k=np.clip(d,0,1);k=k*k*(3-2*k)
    al=im[...,3].astype(np.float32);im=im.copy();im[...,3]=np.where(al<250,al*k,al);return im
SCALE=dict(house=6.6,field=6.0,crop=6.0)      # 복셀 하나의 픽셀 수
def shoot(r,a,sc,nt,mx,my,zh,P=70):
    X,Y,Z=[v/FN for v in a.shape];e=math.radians(37);c=(X/2,Y/2,0);wv=(X+Y)/math.sqrt(2)+2*mx;w=int(round(wv*sc/2)*2)
    lowv=(X+Y)/2/math.sqrt(2)*math.sin(e)+my;top=lowv+zh*math.cos(e)
    hv=lowv+top;h=int(round(hv*sc/2)*2);cz=(top-lowv)/2/math.cos(e)
    return r.shot(a,[],w,h,nt,(X/2,Y/2,cz),w/sc/2,passes=P,unit=FN),dict(w=w/sc,h=h/sc,ox=w/sc/2,oy=h/sc/2+cz*math.cos(e))
if __name__=='__main__':
    out=sys.argv[1];os.makedirs(out,exist_ok=True);meta={}
    with R() as r:
        import json
        for nt in (0,1):
            for k,f in PROPS.items(): im,_=shoot(r,f(),9,nt,0,0,30,120);save(cut(im),f'{out}/{k}-{nt}')
            if sys.argv[2:]==['props']: continue
            for k,f in HOUSES.items(): im,mt=shoot(r,lot(f),6.6,nt,6,5,27);save(fade(im),f'{out}/house-{k}-{nt}');meta['house-'+k]=mt
            for k,f in HOWS.items(): im,mt=shoot(r,lot(f),9.2,nt,5,4,28);save(fade(im),f'{out}/{k}-{nt}');meta[k]=mt
            im,mt=shoot(r,field(),6,nt,6,6,5);save(fade(im),f'{out}/field-{nt}');meta['field']=dict(mt,side=46)
            for k in range(1,5): im,mt=shoot(r,crop(k),6,nt,0,0,8,120);save(im,f'{out}/crop{k}-{nt}');meta[f'crop{k}']=mt
            im,mt=shoot(r,tractor(),6,nt,0,0,13,120);save(im,f'{out}/tractor-{nt}');meta['tractor']=mt
            im,mt=shoot(r,capsule(),9,nt,0,0,20,120);im=im.copy();im[...,3]=np.clip((im[...,3].astype(int)-176)*255//79,0,255);ys,xs=np.where(im[...,3]>8);im=im[ys.min():ys.max()+1,xs.min():xs.max()+1];save(im,f'{out}/capsule-{nt}')
            im,mt=shoot(r,sky(),6.6,nt,0,0,46,120);im=im.copy();im[...,3]=np.clip((im[...,3].astype(int)-176)*255//79,0,255);save(im,f'{out}/balloon-{nt}');meta['balloon']=mt
        if meta: json.dump(meta,open(out+'/meta.json','w'),indent=1)
    print(meta);os._exit(0)
