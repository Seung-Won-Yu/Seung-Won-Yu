"""동네 한 장에서 만드는 세 가지: 누르는 지도, 숨은 그림 찾기, 낮밤 전환. extras.py <map|seek|dusk> <출력 폴더>"""
import sys,os,json,math,subprocess,numpy as np
from PIL import Image,ImageDraw,ImageFont
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE);os.chdir(HERE)
import render,models as m; from models import T,G,B,H,TILES
from pack import box,tips,once
m.FN=2                              # anim.py가 동네를 그릴 때와 같은 배율
FR,ST='frames','out';KD='font.ttf' if os.path.exists('font.ttf') else 'kd.ttf';N=4*T+5*G;W0,H0,half,TT=1782,1254,122.,.4;E=math.radians(37)
INK='#14181f';NAME=dict(pocket=('PocketDesk OS','#2f7bff','#ffffff'),rune=('Rune Drift','#22a565',INK),rift=('RIFT','#ef3b34','#ffffff'),workroom=('Workroom Portal','#8450e6','#ffffff'),autolabel=('AutoLabel','#ff6a1f',INK),blog=('하루의 생활연구소','#ffc21f',INK),apple=('사과 팡팡','#ef3b34','#ffffff'),codex=('Codex Agent Kit','#ff6a1f',INK),claude=('Claude Agent Kit','#8450e6','#ffffff'),pang=('Ani Pang Party','#19a7e0',INK),car=('3D 쇼룸','#ff6a1f',INK),portfolio=('포트폴리오','#2f7bff','#ffffff'),coloring=('오늘의 색칠','#ffc21f',INK),pyxis=('Pyxis','#2b313b','#ffffff'),plaza=('유승원','#2b313b','#ffffff'),yard=('놀이터','#2b313b','#ffffff'))
def pj(x,y,z):
    """칸 좌표를 렌더 그림의 픽셀로 옮긴다."""
    sx=(np.asarray(y)-x)/math.sqrt(2);c=(N/2,N/2,12);sy=-((x-c[0])+(y-c[1]))/math.sqrt(2)*math.sin(E)+(z-c[2])*math.cos(E);return (sx/half+1)*W0/2,(1-sy/(half*H0/W0))*H0/2
def frame(): return box([FR+'/town0',FR+'/town1'])[:2]+tips(FR+'/town0')
def still(nt): return Image.open(f'{ST}/town{nt}-still.png').convert('RGBA')
def owner(b,w,h):
    """픽셀마다 어느 건물이 보이는지. -1은 길과 하늘, -2는 열기구다."""
    m.NIGHT=True;a,_=m.town(TT);X,Y,Z=[v/m.FN for v in np.nonzero(a)];q=np.full(X.shape,-1);i,j=((X-G)//(T+G)).astype(int),((Y-G)//(T+G)).astype(int);K=list(TILES.values());ok=((X-G)%(T+G)<T)&((Y-G)%(T+G)<T)&(X>=G)&(Y>=G)&(i<4)&(j<4)&(Z<H+B+14)
    q[ok]=[K.index(TILES[(p,r)]) for p,r in zip(i[ok],j[ok])];q[(Z>50)&(X<34)&(Y>100)&(Z<TOPZ)]=-2
    k=w/(b[3]-b[2]);g=.5/m.FN;px,py=pj(X+g,Y+g,Z+g);px,py=((px-b[2])*k).astype(int),((py-b[0])*k).astype(int);d=(X+Y)/math.sqrt(2)*math.cos(E)+Z*math.sin(E);o=np.argsort(d);im=np.full((h,w),-1);s=max(2,round(W0/2/half*k*1.3/m.FN))
    for dx in range(-s//2,s//2+1):
        for dy in range(-s//2,s//2+1):
            u,v=np.clip(px[o]+dx,0,w-1),np.clip(py[o]+dy,0,h-1);im[v,u]=q[o]
    return im,[f.__name__ for f in K]
TOPZ=100
def pill(d,x,y,t,z,bg,ink,S=2):
    f=ImageFont.truetype(KD,round(z*S));w=d.textlength(t,font=f)/2+z*.62*S;h=z*.86*S;x*=S;y*=S;dk=tuple(round(int(bg[k:k+2],16)*.7) for k in (1,3,5));d.rounded_rectangle([x-w,y-h+z*.16*S,x+w,y+h+z*.16*S],z*.34*S,fill=dk);d.rounded_rectangle([x-w,y-h,x+w,y+h-z*.06*S],z*.34*S,fill=bg);d.text((x,y-z*.05*S),t,font=f,fill=ink,anchor='mm');return w/S,h/S
def webp(im,p,q=84): im.save(p+'.png');subprocess.run(['cwebp','-quiet','-q',str(q),'-alpha_q','90','-m','6',p+'.png','-o',p+'.webp'],check=True);os.remove(p+'.png')
def tag(k): i=ORDER.index(k);return f'{i+1}  {NAME[k][0]}' if i<NB else NAME[k][0]      # 지도 아래 목록과 같은 번호를 이름 앞에 붙인다
def tilepos(k): return next((G+i*(T+G)+T/2,G+j*(T+G)+T/2) for (i,j),f in TILES.items() if f.__name__==k)
def make_map(out):
    b=frame();w,h=still(0).size;own,K=owner(b,w,h);k=w/(b[3]-b[2]);P={};good=alls=0
    for key in ORDER: q=pj(*(v+T*.36 for v in tilepos(key)),B+1);P[key]=((q[0]-b[2])*k,(q[1]-b[0])*k)
    d0=ImageDraw.Draw(Image.new('RGBA',(4,4)));wt=np.ones((h,w),np.int64)
    for key,(px,py) in P.items(): hw,hh=pill(d0,px,py,tag(key),24,*NAME[key][1:]);s=np.s_[max(0,int(py-hh)):int(py+hh),max(0,int(px-hw)):int(px+hw)];own[s]=K.index(key) if key in K else -1;wt[s]=6      # 간판이 있는 자리는 그 건물의 것
    ys=sorted({round(q[1]) for q in P.values()});ys=[y for i,y in enumerate(ys) if not i or y-ys[i-1]>20];cut=[0,(ys[0]+44)*.42]+[y+30 for y in ys[:-1]]+[h]      # 가로 띠를 간판 줄에 맞춘다
    edge=[round(v/2)*2 for v in cut];n=len(edge)-1;cuts=[];os.makedirs(out+'/map',exist_ok=True)
    for r in range(n):                                     # 띠마다 어느 건물이 많이 보이는지로 세로 칸을 나눈다
        q=own[edge[r]:edge[r+1]];C=[]
        for c in range(w//2):
            v=q[:,c*2:c*2+2].ravel();g=wt[edge[r]:edge[r+1],c*2:c*2+2].ravel()*(v!=-1);C.append(int(np.bincount(v+2,g).argmax()-2) if g.sum()>12 else -1)
        C=np.array(C);idx=np.nonzero(C!=-1)[0]
        if len(idx): C=C[idx[np.abs(np.arange(len(C))[:,None]-idx[None]).argmin(1)]]
        run=[]
        for c,v in enumerate(C):
            if run and run[-1][0]==v: run[-1][2]=c+1
            else: run.append([v,c,c+1])
        while len(run)>1 and min(e-s for _,s,e in run)<40:                    # 너무 좁은 칸은 넓은 이웃에 붙인다
            i=min(range(len(run)),key=lambda i:run[i][2]-run[i][1]);j=i-1 if i and (i==len(run)-1 or run[i-1][2]-run[i-1][1]>=run[i+1][2]-run[i+1][1]) else i+1
            x,y=run[min(i,j)],run[max(i,j)];run[min(i,j)]=[run[j][0],x[1],y[2]];del run[max(i,j)]
            z=[run[0]]
            for v in run[1:]:
                if v[0]==z[-1][0]: z[-1][2]=v[2]
                else: z.append(v)
            run=z
        for v,s,e in run: z=q[:,s*2:e*2];good+=int((z==v).sum());alls+=int((z!=-1).sum())
        cuts.append([[('balloon' if v==-2 else 'plaza' if v==-1 else K[v]),s,e] for v,s,e in run])
    for nt in (0,1):
        im=still(nt);R=Image.new('RGBA',(w*2,h*2),(0,0,0,0));d=ImageDraw.Draw(R);k=w/(b[3]-b[2]);M=im.copy();R2=Image.new('RGBA',(w*2,h*2),(0,0,0,0));d2=ImageDraw.Draw(R2)
        for i,key in enumerate(ORDER):
            px,py=P[key];pill(d,px,py,tag(key),24,*NAME[key][1:])
            if i<NB: pill(d2,px,py-14,str(i+1),50,*NAME[key][1:])
        im.alpha_composite(R.resize((w,h),Image.LANCZOS));M.alpha_composite(R2.resize((w,h),Image.LANCZOS));t=('day','night')[nt];webp(M.resize((1040,round(h*1040/w)),Image.LANCZOS),f'{out}/map-{t}',80)
        for r,C in enumerate(cuts):
            for c,(_,s,e) in enumerate(C): webp(im.crop((s*2,edge[r],e*2,edge[r+1])),f'{out}/map/{t}-{r}-{c}',82)
    json.dump(dict(w=w//2,h=h//2,cuts=cuts,edge=[e//2 for e in edge]),open(out+'/map/cuts.json','w'));print('지도',(w,h),[len(c) for c in cuts],'건물 픽셀 가운데 제 건물로 가는 비율',round(good/alls,3),flush=True)
ORDER='autolabel rift pocket claude codex portfolio rune workroom blog coloring car apple pang pyxis plaza yard'.split();NB=ORDER.index('plaza')      # 광장과 놀이터는 저장소가 아니라 번호가 없다
tri=lambda u:1-abs((u%1)*2-1)
def items():
    ap=tuple(v-T/2 for v in tilepos('apple'));ap=(ap[0]+15,ap[1]+15);t=TT;walk=lambda seg,ph:seg*(T+G)+G+3+(T-12)*tri(t+ph);c=2*(T+G);f=(t+.3)%1<=.5;tl=lambda i,j,x,y,z:(G+i*(T+G)+x,G+j*(T+G)+y,B-1+z)
    return [('강아지',(walk(2,.3)+6*(-1 if f else 1)+2,c+2,B+3),(0,58)),('빨간 풍선',(walk(3,.45)+1.5,c+4,B+16),(-20,-58)),('고무 오리',tl(0,1,19,31,3),(-14,-56)),('여우',tl(1,0,9,32,4),(-20,-56)),('숫자 10',(ap[0]+13.5,ap[1]+15,B+2),(0,-56))]
def make_seek(out):
    from render import R
    IT=items();b=frame()
    with R() as r:
        for nt in (0,1):
            t='day night'.split()[nt];m.NIGHT=bool(nt);a,q=m.town(TT);C=[]
            for n_,p,_ in IT:                             # 가까이에서 본 얼굴
                z={'빨간 풍선':12,'강아지':8,'고무 오리':9,'여우':8,'숫자 10':10}[n_];im=r.shot(a,q,480,480,nt,(p[0],p[1],p[2]-(3 if n_=='빨간 풍선' else 0)),z,passes=140 if nt else 90,seed=3,unit=m.FN);c=Image.new('RGBA',(480,480),'#dfe6ee' if not nt else '#1b2230');c.alpha_composite(Image.fromarray(im));k=Image.new('L',(960,960),0);ImageDraw.Draw(k).ellipse([8,8,952,952],fill=255);c.putalpha(k.resize((480,480),Image.LANCZOS));C.append(c)
            for mob in (0,1):                              # PC는 다섯을 한 줄로, 휴대폰은 셋과 둘로
                w,s,g0,u=(1692,260,74,1) if not mob else (960,282,110,1.5);rows=[C] if not mob else [C[:3],C[3:]];h=(s+g0)*len(rows);S=Image.new('RGBA',(w*2,h*2),(0,0,0,0));d=ImageDraw.Draw(S);k=0
                for y,row in enumerate(rows):
                    for i,c in enumerate(row):
                        g=(w-s*len(row))/(len(row)+(0 if len(row)==5 else 1)-(1 if len(row)==5 else 0));x=i*(s+g) if len(row)==5 else g+i*(s+g);S.alpha_composite(c.resize((s*2,s*2),Image.LANCZOS),(round(x*2),round(y*(s+g0)*2)));pill(d,x+s/2,y*(s+g0)+s+20*u,IT[k][0],27 if not mob else 37.5,'#1f6bf2','#ffffff');k+=1
                webp(S.resize((w,h),Image.LANCZOS),f'{out}/seek{"-m" if mob else ""}-{t}',86)
            im=still(nt);w,h=im.size;k=w/(b[3]-b[2]);A0=np.asarray(im).astype(float)
            for mob in (0,1):                              # 정답: 동네를 어둡게 덮고 찾을 것만 밝게 남긴다
                K=k*W0/1400*(1.75 if mob else 1);L=Image.new('L',(w*2,h*2),0);d=ImageDraw.Draw(L);P=[]
                for n_,p,o in IT: x,y=pj(*p);P.append((n_,(x-b[2])*k,(y-b[0])*k,32*K,o[0]*K,o[1]*K))
                for _,x,y,rr,_,_ in P: d.ellipse([(x-rr)*2,(y-rr)*2,(x+rr)*2,(y+rr)*2],fill=255)
                v=np.asarray(L.resize((w,h),Image.LANCZOS))[...,None]/255.;a_=A0.copy();g=a_[...,:3].mean(-1,keepdims=True);dim=(a_[...,:3]*.35+g*.65)*(.34 if nt else .5)+(0 if nt else 118);a_[...,:3]=a_[...,:3]*v+dim*(1-v);o_=Image.fromarray(a_.clip(0,255).astype(np.uint8))
                S=Image.new('RGBA',(w*2,h*2),(0,0,0,0));d=ImageDraw.Draw(S)
                for n_,x,y,rr,ox,oy in P: d.ellipse([(x-rr)*2,(y-rr)*2,(x+rr)*2,(y+rr)*2],outline='#1f6bf2',width=round(8*K));pill(d,x+ox,y+oy,n_,25*K,'#1f6bf2','#ffffff')
                o_.alpha_composite(S.resize((w,h),Image.LANCZOS));o_=o_ if not mob else o_.resize((1040,round(h*1040/w)),Image.LANCZOS);webp(o_,f'{out}/find{"-m" if mob else ""}-{t}',80)
    print('숨은 그림',[(n,round(float(pj(*p)[0])),round(float(pj(*p)[1]))) for n,p,_ in IT],flush=True)
def make_dusk(out):
    """왼쪽부터 건물마다 차례로 해가 지거나 뜬다. 한 번만 재생하고 반대 시간에서 멈춘다."""
    b=frame();W=1692;ims=[]
    for nt in (0,1):
        im=still(nt);h=round(im.height*W/im.width)//2*2;im=im.resize((W,h),Image.LANCZOS);p=Image.new('RGBA',(W,h),('#ffffff','#0d1117')[nt]);p.alpha_composite(im);air=1-np.asarray(im)[...,3:]/255. if nt==0 else np.minimum(air,1-np.asarray(im)[...,3:]/255.);ims.append(np.asarray(p)[...,:3].astype(np.float32))
    own,K=owner(b,W,h);D=np.tile(np.linspace(0,.5,W)[None],(h,1));C={i:tilepos(k) for i,k in enumerate(K)}
    for i,(x,y) in C.items(): D[own==i]=float((pj(x,y,B)[0]-b[2])/(b[3]-b[2]))*.72+.05
    mk=Image.new('L',(W*2,h*2),0);ImageDraw.Draw(mk).rounded_rectangle((0,0,W*2-1,h*2-1),58,fill=255);al=np.asarray(mk.resize((W,h),Image.LANCZOS));bg=np.linspace(0,1,W)[None].repeat(h,0)*0
    yy=np.linspace(0,1,h)[:,None,None];glow=np.array([104,72,150.])*(1-yy)+np.array([255,158,96.])*yy              # 노을은 위가 보라, 아래가 주황
    for d,(p,q) in enumerate(((0,1),(1,0))):
        F=[]
        for f in range(34):
            t=f/33*1.12;v=np.clip((t-D)/.16,0,1);v[own<0]=np.clip((t-.12)/.75,0,1);v=(v*v*(3-2*v))[...,None];c=ims[p]*(1-v)+ims[q]*v;flash=(np.clip(1-np.abs((t-D)/.16-.55)/.3,0,1)*(own>=0))[...,None]
            c=c+(glow-c)*air*(4*v*(1-v))**1.2*.85;c=c+flash*(26 if q else 16)*np.array([1,.86,.55]);F.append(Image.fromarray(np.dstack([c.clip(0,255),al]).astype(np.uint8)))
        n=f'{out}/switch-{("day","night")[q]}';F[0].save(n+'.avif',save_all=True,append_images=F[1:],duration=[500]+[83]*33,quality=36,speed=4,subsampling='4:2:0',codec='aom',max_threads=3,advanced={'tune-content':'screen'})
        once(n+'.avif');webp(F[-1],n,80);print(n,os.path.getsize(n+'.avif')//1024,'KB',flush=True)
if __name__=='__main__': dict(map=make_map,seek=make_seek,dusk=make_dusk)[sys.argv[1]](os.path.abspath(sys.argv[2]) if os.path.isabs(sys.argv[2]) else os.path.join(HERE,sys.argv[2]));os._exit(0)
