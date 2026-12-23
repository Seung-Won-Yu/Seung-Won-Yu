"""프로필의 글, 버튼, 성과 그림을 Paperlogy 벡터로 만든다. signs.py <글꼴 폴더> <출력 폴더>

GitHub은 README에 글꼴도 배치도 지정하지 못하게 한다. 그래서 글자를 윤곽선으로 바꿔 어느 기기에서나 똑같이 보이게 하고,
모든 요소를 같은 격자 위에 놓는다. 본문 846px를 12칸으로 나누고 칸 사이는 20px이다. 세로선은 0, 144, 216, 288, 433, 577, 649에만 선다.
휴대폰은 320px 폭으로 따로 그린다. 낮 그림은 -day, 밤 그림은 -night, 휴대폰 그림은 -m이 붙는다."""
import sys,os,base64,json,math
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.boundsPen import BoundsPen
HERE=os.path.dirname(os.path.abspath(__file__))
FD=sys.argv[1] if len(sys.argv)>1 else '../fonts';OUT=sys.argv[2] if len(sys.argv)>2 else 'ui';SPR=HERE+'/../sprites/'
W,G,MW=846,20,320
def col(n,i): c=(W-G*(n-1))/n;return i*(c+G),c                     # n단 가운데 i번째의 왼쪽 선과 폭
INK=('#1f2328','#f0f6fc');SOFT=('#59636e','#9aa4af');LINE=('#d8dee4','#30363d')
C=dict(orange=('#ff6a1f','#c2470a'),yellow=('#ffc21f','#c98f00'),blue=('#2f7bff','#1a55c2'),green=('#22a565','#157044'),pink=('#ff6fae','#cf3f80'),red=('#ef3b34','#b0211b'),purple=('#8450e6','#5c2fb5'),sky=('#19a7e0','#0d759f'),gray=('#e3e8ee','#a9b3bf'),dark=('#2b313b','#12161c'))
NUM=dict(orange=('#d14e07','#ff8a4c'),yellow=('#9a6b00','#ffc21f'),blue=('#1f63dd','#5b98ff'),green=('#157f4a','#3fcf86'),purple=('#6d3bd1','#a987ff'),red=('#cf2a23','#ff6b64'))   # 큰 숫자는 바탕과 대비되게 테마마다 다르게
class Face:
    def __init__(s,f): s.f=TTFont(f);s.c=s.f.getBestCmap();s.g=s.f.getGlyphSet();s.u=s.f['head'].unitsPerEm;s.h=s.f['hmtx']
    def adv(s,ch): return s.h[s.c[ord(ch)]][0]/s.u
F={k:Face(f'{FD}/Paperlogy-{v}.woff2') for k,v in dict(m='5Medium',s='6SemiBold',x='8ExtraBold').items()}
TR=dict(m=-.012,s=-.012,x=-.022)                                   # 자간
def width(t,z,w='m'): return sum(F[w].adv(c)+TR[w] for c in t)*z-TR[w]*z if t else 0
def num(v): return f'{v:.1f}'.rstrip('0').rstrip('.') or '0'
def text(x,y,t,z,w,fill,anchor='start',tilt=None,cls=''):
    """글자 윤곽선. y는 글자 밑선이고, tilt를 주면 글자마다 조금씩 기운다."""
    f=F[w];x-=width(t,z,w)*dict(start=0,middle=.5,end=1)[anchor];pen=SVGPathPen(f.g,ntos=num);k=z/f.u;o=[]
    for i,ch in enumerate(t):
        n=f.c[ord(ch)];a=f.adv(ch)*z;r=math.radians(tilt[i%len(tilt)]) if tilt and ch!=' ' else 0
        cx,cy=x+a/2,y-z*.36;c,s_=math.cos(r)*k,math.sin(r)*k            # 글자 가운데를 축으로 기울인다
        ox,oy=-a/2,z*.36;R=(math.cos(r),math.sin(r))
        f.g[n].draw(TransformPen(pen,(c,s_,s_,-c,cx+ox*R[0]-oy*R[1],cy+ox*R[1]+oy*R[0])));x+=a+TR[w]*z
    return f'<path{cls} fill="{fill}" d="{pen.getCommands()}"/>'
def jump(x,y,t,z,w,fill,tilt):
    """제목 글자를 하나씩 따로 그려 파도처럼 한 번씩 뛰게 한다."""
    o='';n=len(t)
    for i,ch in enumerate(t):
        if ch!=' ': o+=hop(i,n,text(x,y,ch,z,w,fill,tilt=(tilt[i%len(tilt)],)),1.1)
        x+=F[w].adv(ch)*z+TR[w]*z
    return o
def ink(t,z,w):
    """글자가 실제로 차지하는 위아래 범위. 버튼 안에서 눈으로 볼 때 가운데에 오도록 쓴다."""
    f=F[w];b=BoundsPen(f.g);[f.g[f.c[ord(c)]].draw(b) for c in t if c!=' '];return -b.bounds[3]*z/f.u,-b.bounds[1]*z/f.u
def wrap(t,z,w,mx):
    """낱말 단위로 줄을 바꾼다. 줄 수는 가장 적게 두고, 오른쪽 끝이 가장 고르며 마지막 줄이 너무 짧지 않은 자리를 고른다. ~는 줄이 바뀌지 않는 빈칸이다."""
    q=[v.replace('~',' ') for v in t.split(' ')];n=len(q);wd=lambda i,j:width(' '.join(q[i:j]),z,w);best={(0,0):(0,[])}
    for j in range(1,n+1):
        for i in range(j):
            v=wd(i,j)
            if v>mx and j-i>1: continue
            last=j==n;c=((mx-v)/mx)**2 if not last else (1 if v<mx*.42 else 0)
            if not last and q[j-1][-1] in '.,': c*=.55                 # 문장이 끝나는 자리에서 끊기면 더 좋다
            for k in range(n):
                if (i,k) in best and ((j,k+1) not in best or best[(i,k)][0]+c<best[(j,k+1)][0]): best[(j,k+1)]=(best[(i,k)][0]+c,best[(i,k)][1]+[' '.join(q[i:j])])
    return min((v for (e,k),v in best.items() if e==n),key=lambda v:(len(v[1]),v[0]))[1]
def para(x,y,t,z,w,fill,mx,lh=1.6,anchor='start'):
    L=wrap(t,z,w,mx);return ''.join(text(x,y+i*z*lh,l,z,w,fill,anchor) for i,l in enumerate(L)),y+(len(L)-1)*z*lh
def r(x,y,w,h,f,rx=0,a=''): return f'<rect x="{num(x)}" y="{num(y)}" width="{num(w)}" height="{num(h)}" fill="{f}"'+(f' rx="{rx}"' if rx else '')+a+'/>'
CSS='<style>@keyframes h{0%,9%,100%{transform:none}4.5%{transform:translateY(-5px)}}.h{animation:h 6s cubic-bezier(.3,0,.3,1) infinite}@keyframes f{to{transform:translateY(9px)}}.f{animation:f 3.4s ease-in-out infinite alternate}@keyframes v{0%,12%{transform:none}44%,60%{transform:translate(26px,0)}94%,100%{transform:none}}.v{animation:v 7s ease-in-out infinite}@media(prefers-reduced-motion:reduce){.h,.f,.v{animation:none}}</style>'
def hop(i,n,body,span=2.4): return f'<g class="h" style="animation-delay:{num(i/max(n,1)*span)}s">{body}</g>'
def svg(name,w,h,body,title):
    os.makedirs(OUT,exist_ok=True);h=math.ceil(h);s=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {num(w)} {h}" width="{num(w)}" height="{h}" role="img"><title>{title}</title>{CSS if "class=" in body else ""}{body}</svg>'
    open(f'{OUT}/{name}.svg','w').write(s);return h
def both(name,fn,title):
    """낮과 밤, PC와 휴대폰 네 장을 만든다. fn(테마 0/1, 휴대폰인지) -> (폭, 높이, 내용)"""
    return {(m,t):svg(f'{name}{"-m" if m else ""}-{("day","night")[t]}',*fn(t,m),title) for m in (0,1) for t in (0,1)}
def sprite(n,t): return 'data:image/webp;base64,'+base64.b64encode(open(f'{SPR}{n}-{t}.webp','rb').read()).decode()
def dark_on(c): return c in('yellow','gray','orange','pink','green','sky')
def brick(x,y,w,h,c,label='',z=17,studs=True,wt='x'):
    """윗면에 돌기가 있는 장난감 벽돌. 어느 테마에서도 읽히도록 바탕색을 스스로 가진다."""
    a,b=C[c];o='';n=max(2,round((w-16)/26));st=(w-20)/n
    if studs: o+=''.join(r(x+10+st*i+(st-14)/2,y,14,8,b,2)+r(x+10+st*i+(st-14)/2,y,14,5,a,2) for i in range(n))
    y0=y+(6 if studs else 0);o+=r(x,y0,w,h-(6 if studs else 0),b,5)+r(x,y0,w,h-(6 if studs else 0)-5,a,5)+r(x+4,y0+2,w-8,2,'#ffffff',1,' opacity=".35"')
    if label: t0,t1=ink('가',z,wt);cy=y0+(h-(6 if studs else 0)-5)/2+.5;o+=text(x+w/2,cy-(t0+t1)/2,label,z,wt,'#14181f' if dark_on(c) else '#ffffff','middle')
    return o
TILT=(-4,3,-2,4,-3,2,3,-4)
# ---- 소개 ----
def intro(t,m):
    a,b='안녕하세요, 유승원입니다.','AI 도구와 웹 제품, 브라우저 게임을 만듭니다. 이곳은 공개~저장소 열다섯~개를 건물로 지은 제~놀이터입니다. 낮에는 연을 날리고, 밤에는 불꽃놀이를 합니다.'
    if m: p,y=para(0,64,b,16,'m',INK[t],MW,1.65);return MW,y+14,text(0,28,a,27,'x',INK[t])+p
    x,c=col(2,1);p,y=para(x,30,b,17,'m',INK[t],c,1.65);return W,y+16,text(0,30,a,33,'x',INK[t])+p
both('intro',intro,'안녕하세요, 유승원입니다.')
# ---- 바로가기 네 개 ----
NAV=[('portfolio','포트폴리오','orange'),('house','내 집 짓기','blue'),('farm','커밋 농장','green'),('mail','이메일','yellow')]
for i,(k,l,c) in enumerate(NAV):
    x,w=col(4,i);s=W/4;svg('nav-'+k,s,60,brick(x-i*s,2,w,54,c,l,19),l)
    j=i%2;w=(MW-12)/2;svg('nav-'+k+'-m',MW/2,58,brick(j*(w+12)-j*MW/2,2,w,50,c,l,17),l)
# ---- 구역 제목 ----
HEAD=[('six','먼저 들를 여섯 채','건물이나 버튼을 누르면 바로 열립니다.','balloon',74),
 ('nine','골목 안쪽 아홉 채','작은 게임과 매일 쓰는 업무 도구입니다.','house-orange',64),
 ('farm','커밋 농장','많이 커밋한 날일수록 작물이 크게 자랍니다. 매일 아침 실제 기록으로 다시 그립니다.','tractor',50),
 ('street','입주민 거리','이 동네에는 누구나 집을 지을 수 있습니다. 집을 고르고 제출하면 잠시 뒤 아이디와 함께 세워집니다.','house-pink',68),
 ('how','동네를 지은 방법','프로필에는 자바스크립트도 CSS도 쓸 수 없어서, 그림과 GitHub 기능만으로 지었습니다.','house-empty',58)]
from PIL import Image
def head(k,t_,note,sp,sh):
    mv=dict(balloon='f',tractor='v').get(sp,'h')                    # 열기구는 떠다니고 트랙터는 오가고 집은 뛴다
    def fn(t,m):
        z=30 if m else 42;im=Image.open(f'{SPR}{sp}-{t}.webp');h=sh*(.74 if m else 1);w=h*im.width/im.height;y=60 if m else 78
        o=jump(0,y,t_,z,'x',INK[t],TILT)+f'<g class="{mv}"><image href="{sprite(sp,t)}" x="{num(width(t_,z,"x")+(8 if m else 12))}" y="{num(y+5-h)}" width="{num(w)}" height="{num(h)}"/></g>'
        if m: p,y=para(0,y+34,note,15,'m',SOFT[t],MW,1.6);return MW,y+12,o+p
        x,c=col(2,1);L=wrap(note,16,'m',c);o+=''.join(text(x,y-2-(len(L)-1-i)*25,l,16,'m',SOFT[t]) for i,l in enumerate(L));return W,y+20,o
    both('head-'+k,fn,t_)
for q in HEAD: head(*q)
# ---- 대표 저장소 여섯 개 ----
PW=W*.47;OFF=col(2,1)[0]-PW-G                                     # 그림이 왼쪽일 때 글이 두 번째 선에 서도록 미는 폭
def rows(x,y,w,t):                                                 # 학습한 장수와 점수
    o='';n=20;lab,val=54,54;bw=(w-lab-val)/n
    for i,(a,v) in enumerate((('0장',0),('42장',.571),('300장',.963))):
        yy=y+i*27;o+=text(x,yy+15,a,15,'s',SOFT[t])
        o+=''.join(hop(k+i*3,26,r(x+lab+k*bw,yy+1,bw-2.4,17,C['orange'][0],2)) if k<round(v*n) else r(x+lab+k*bw,yy+1,bw-2.4,17,LINE[t],2) for k in range(n))
        o+=text(x+w,yy+15,f'{v:.3f}' if v else '0',15,'x',INK[t],'end')
    return o,76
PIX=dict(wave=('........','.##...##','#..#.#..','....#...','.##...##','#..#.#..','....#...','........'),rail=('.#....#.','########','.#....#.','.#....#.','########','.#....#.','.#....#.','########'),anchor=('...##...','...##...','.######.','...##...','#..##..#','#..##..#','.######.','...##...'))
def stage(x,y,w,t):
    o='';g=10;b=(w-2*g)/3
    for i,(l,c,p) in enumerate((('해안','yellow','wave'),('철도','orange','rail'),('항구','sky','anchor'))):
        q=brick(x+i*(b+g),y,b,60,c);s=3;tw=width(l,18,'x');x0=x+i*(b+g)+(b-(8*s+9+tw))/2
        q+=''.join(r(x0+u*s,y+17.5+v*s,s+.2,s+.2,'#14181f') for v,row in enumerate(PIX[p]) for u,ch in enumerate(row) if ch=='#')+text(x0+8*s+9,y+36,l,18,'x','#14181f');o+=hop(i*3,9,q)
    return o,60
def apps(x,y,w,t):
    c=['blue','orange','green','yellow','purple','red','sky','pink'];g=5;s=(w-8*g)/9;h=24;o=''
    for i in range(17): u,v=i%9,i//9;o+=hop(i,17,r(x+u*(s+g),y+v*(h+g),s,h,C[c[i*3%8]][1],5)+r(x+u*(s+g),y+v*(h+g),s,h-3,C[c[i*3%8]][0],5))
    return o,h*2+g
def marbles(x,y,w,t):
    s=w/14;o='';d=s-6
    for i in range(28):
        u,v=i%14,i//14;cx,cy=x+u*(w-d)/13+d/2,y+v*(d+7)+d/2;c='#5a48f5'
        o+=hop(u+v,15,f'<circle cx="{num(cx)}" cy="{num(cy)}" r="{num(d/2)}" fill="{c}"'+f'/><circle cx="{num(cx-d*.16)}" cy="{num(cy-d*.18)}" r="{num(d*.12)}" fill="#fff" opacity=".85"/>')
    return o,2*d+7
def tickets(x,y,w,t):
    n=35;s=(w+3)/n;o=''
    for i in range(n): o+=hop(i,n,''.join(r(x+i*s,y+v*19,s-3,15,C['orange'][0],1.5) for v in range(3)))
    return o,53
def bars(x,y,w,t):
    o=r(x,y,w,26,LINE[t],4)+text(x+10,y+18.5,'고치기 전 600ms',15,'s',INK[t]);b=w*217/600
    return o+hop(0,1,r(x,y+34,b,26,C['blue'][1],4)+r(x,y+34,b,23,C['blue'][0],4)+text(x+10,y+51,'고친 뒤 217ms',15,'x','#ffffff')),60
MAIN=[('autolabel','AutoLabel','모델이 초안을 그리면 사람은 헷갈리는 것만 봅니다. 승인한 데이터로 그 일만 하는 전용 모델을 학습합니다. 전부~내~컴퓨터 안에서 돌아갑니다.','0에서 0.963까지','orange','회로 기판 결함 탐지 점수(mAP50). 따로 떼어 둔 평가 데이터로 M4~Pro~한~대에서 직접 쟀습니다.',rows,(820,754),['제품 소개','측정 방법','소스']),
 ('rift','RIFT','해안에서 주운 장비로 버티고, 철도와 항구의 보스를 뚫는 웹~서바이버입니다. 설치 없이 누르면 바로 시작합니다.','대원 둘, 전장 셋','red','무기를 진화시키고 합치면서 나만의 조합을 만듭니다.',stage,(820,822),['지금 플레이','소스']),
 ('pocket','PocketDesk OS','브라우저 탭 하나에서 데스크톱이 켜집니다. 새로고침해도 창 위치와 파일이 그대로 남습니다.','앱 17개','blue','검사는 아홉 단계이고, 하나라도 실패하면 멈춥니다.',apps,(820,826),['데스크톱 켜기','검사 목록','소스']),
 ('claude','Claude Agent Kit','제가 매일 쓰는 Claude Code 설정입니다. 요청을 읽고 담당 스킬과 에이전트를 고르며, 위험한 명령은 실행 전에 막습니다.','요청 28개 중 28개','purple','담당 스킬, 에이전트, 허용 범위, 확인 여부까지 모두 기대와 같았습니다.',marbles,(820,654),['구경하기','소스']),
 ('codex','Codex Agent Kit','같은 고민을 Codex에서 푼 설정입니다. 스킬~122개 가운데 지금 할 일에 맞는 하나를 고릅니다.','요청 105개 모두','orange','담당 스킬을 모두 맞혔고, 권한이나 안전을 잘못 판단한 경우는 없었습니다.',tickets,(820,642),['작업 티켓 뽑기','소스']),
 ('portfolio','포트폴리오','무엇이 문제였고 왜 그렇게 고쳤는지, 사례마다 따로 적었습니다.','600에서 217ms로','blue','관리자 홈 응답 시간입니다. 로컬 환경에서 잰 값입니다.',bars,(820,704),['포트폴리오','217ms 이야기'])]
BTN=dict(autolabel='orange',rift='red',pocket='blue',claude='purple',codex='orange',portfolio='blue')
def main(i,k,name,desc,big,acc,cap,viz,sz,btn):
    def fn(t,m):
        w=MW if m else W/2-G/2-OFF-.0;w=MW if m else PW-OFF;x=0 if (m or i%2==0) else OFF
        def lay(y0):
            z,zb,zd=(30,30,16) if m else (36,33,16.5);y=y0+z*.8;o=text(x,y,name,z,'x',INK[t]);p,y=para(x,y+(32 if m else 35),desc,zd,'m',INK[t],w,1.62);o+=p
            y+=52;o+=text(x,y,big,zb,'x',NUM[acc][t]);v,h=viz(x,y+17,w,t);o+=v;p,y=para(x,y+17+h+25,cap,14,'m',SOFT[t],w,1.55);return o+p,y+14
        o,y=lay(6)
        if m: return MW,y,o
        q=f'{HERE}/../../assets/town/{k}-day.webp';sz=Image.open(q).size if os.path.exists(q) else sz;pad=max(6,(PW*sz[1]/sz[0]-(y+58))/2);o,y=lay(pad);return PW,y,o
    both('main-'+k,fn,name)
    for j,b in enumerate(btn):
        w=width(b,16,'x')+30;svg(f'btn-{k}-{j}',w+8+(OFF if i%2 and j==0 else 0),50,brick(OFF if i%2 and j==0 else 0,2,w,44,BTN[k] if j==0 else 'gray',b,16),b)
        svg(f'btn-{k}-{j}-m',w+8,50,brick(0,2,w,44,BTN[k] if j==0 else 'gray',b,16),b)
for i,q in enumerate(MAIN): main(i,*q)
# ---- 작은 저장소 아홉 개의 이름 ----
MORE=[('rune','Rune Drift','한 판 5분, 숲의 보스에 도전하는 2D 서바이버'),('workroom','Workroom Portal','AI 에이전트의 결과를 팀에 공유하는 포털'),('blog','하루의 생활연구소','글감 수집부터 화면~검수까지 블로그 작업 도구'),('coloring','오늘의 색칠','도안 40개를 담은 색칠 놀이'),('cart','CartOCR','장바구니 화면을 구매신청서로 바꾸는 도구'),('car','3D 쇼룸','자동차를 돌려 보는 전시장'),('apple','사과 팡팡','합이 10이 되도록 사과를 묶는 퍼즐'),('pang','Ani Pang Party','동물 블록을 맞추는 게임'),('pyxis','Pyxis','기업 정보를 모으고 찾아보는 도구')]
for i,(k,n,d) in enumerate(MORE):
    s=W/3;x,c=col(3,i%3);cx=x+c/2-(i%3)*s
    for t in (0,1): p,y=para(cx,50,d,14.5,'m',SOFT[t],c-34,1.5,'middle');svg(f'more-{k}-{("day","night")[t]}',s,102,text(cx,26,n,21,'x',INK[t],'middle')+p,n)
# ---- 입주 신청용 집 ----
META=json.load(open(SPR+'meta.json'))
def house(k,l,c,t,s,x,w,z):
    """집터 양끝과 벽돌 양끝을 같은 정렬선에 세운다. x는 이 칸 안에서 왼쪽 선의 자리다."""
    q=META['house-'+k];a=w/(22*math.sqrt(2));cy=6+q['oy']*a-4;y=cy+w*.36;e=x+w;rest=s-e                          # 옆 칸으로 넘어가는 그림자는 칸 끝에서 서서히 사라지게 한다
    fade=f'<defs><linearGradient id="g" gradientUnits="userSpaceOnUse" x1="{num(e)}" x2="{num(s)}"><stop stop-color="#fff"/><stop offset="1"/></linearGradient><mask id="k" maskUnits="userSpaceOnUse" x="0" y="-20" width="{num(s)}" height="{num(y+40)}"><rect y="-20" width="{num(s)}" height="{num(y+40)}" fill="url(#g)"/></mask></defs>' if rest>2 else ''
    msk=' mask="url(#k)"' if fade else ''
    return s,y+44,fade+hop('blue orange green yellow pink white'.split().index(k),6,f'<image href="{sprite("house-"+k,t)}" x="{num(x+w/2-q["ox"]*a)}" y="{num(cy-q["oy"]*a)}" width="{num(q["w"]*a)}" height="{num(q["h"]*a)}"{msk}/>')+brick(x,y,w,42,c,l,z)
for i,(k,l,c) in enumerate((('blue','파란 집','blue'),('orange','이층집','orange'),('green','온실','green'),('yellow','텐트','yellow'),('pink','탑','pink'),('white','이글루','gray'))):
    for t in (0,1):
        T=('day','night')[t];x,w=col(6,i);svg(f'house-{k}-{T}',*house(k,l,c,t,W/6,x-i*W/6,w,16),l+' 짓기')
        j=i%3;w=(MW-24)/3;svg(f'house-{k}-m-{T}',*house(k,l,c,t,MW/3,j*(w+12)-j*MW/3,w,15.5),l+' 짓기')
# ---- 접힌 내용을 여는 벽돌과 안내 ----
for k,l,c,h in (('find','숨은 그림 찾기','yellow','강아지, 풍선, 오리, 여우, 고양이가 숨어 있습니다.'),('switch','낮과 밤 바꾸기','purple','같은 동네의 반대 시간을 봅니다.'),('read','글로 읽기','gray','이 페이지의 모든 내용을 글자로 펼칩니다.')):
    w=col(4,0)[1]-14.8;svg('fold-'+k,w+G,48,brick(0,1,w,44,c,l,16),l)                # 앞에 붙는 펼침 표시 14.8px를 빼야 옆 글이 정렬선에 선다
    for t in (0,1): svg(f'hint-{k}-{("day","night")[t]}',width(h,15,'m')+4,48,text(0,29.5,h,15,'m',SOFT[t]),h)
open(f'{OUT}/blank.svg','w').write('<svg xmlns="http://www.w3.org/2000/svg" width="1" height="1"/>')
# ---- 지은 방법 ----
HOW=[('건물','orange','작은 정육면체를 파이썬으로 쌓았습니다. 한 채는 가로세로 40칸입니다.'),('빛','yellow','경로 추적 렌더러를 직접 썼습니다. 낮은 해와 하늘, 밤은 창문과 가로등이 비춥니다.'),('움직임','blue','한 바퀴를 72장에서 90장까지 그린 뒤 투명한 그림 한~장으로 묶었습니다.'),('농장과 거리','green','GitHub Actions가 기여 기록과 입주 신청을 읽어 새로 그립니다.')]
def cube(x,y,s,c):
    a,b=C[c];h=s*.5;p=lambda *q:' '.join(f'{num(u)},{num(v)}' for u,v in q);return f'<polygon points="{p((x+s,y),(x+2*s,y+h),(x+s,y+2*h),(x,y+h))}" fill="{a}"/><polygon points="{p((x+s,y),(x+2*s,y+h),(x+s,y+2*h),(x,y+h))}" fill="#fff" opacity=".35"/><polygon points="{p((x,y+h),(x+s,y+2*h),(x+s,y+2*h+s),(x,y+h+s))}" fill="{a}"/><polygon points="{p((x+2*s,y+h),(x+s,y+2*h),(x+s,y+2*h+s),(x+2*s,y+h+s))}" fill="{b}"/>'
def how(t,m):
    o='';Y=0
    for i,(a,c,d) in enumerate(HOW):
        if m: o+=hop(i,4,cube(0,Y+6,13,c))+text(38,Y+24,a,18,'x',INK[t]);p,y=para(38,Y+50,d,15,'m',SOFT[t],MW-38,1.58);o+=p;Y=y+24
        else: x,w=col(4,i);o+=hop(i,4,cube(x,8,17,c))+text(x,82,a,20,'x',INK[t]);p,y=para(x,110,d,15,'m',SOFT[t],w,1.6);o+=p;Y=max(Y,y+16)
    return (MW if m else W),Y,o
both('how',how,'동네를 지은 방법')
fs=os.listdir(OUT);print(len(fs),'개',round(sum(os.path.getsize(f'{OUT}/{f}') for f in fs)/1024),'KB')
