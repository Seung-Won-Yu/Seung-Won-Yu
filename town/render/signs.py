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
            if not last and q[j-1][-1] in '.,': c*=.3                  # 문장이 끝나는 자리에서 끊기면 더 좋다
            if not last and j-i>1 and q[j-2][-1]=='.': c+=.5           # 다음 문장의 첫 낱말만 남기지 않는다
            if not last and j-i>2 and q[j-3][-1]=='.' and q[j-2][-1]!='.': c+=.3
            if not last and q[j][-1]=='.': c+=.12                      # 문장의 끝 낱말만 넘기지 않는다
            for k in range(n):
                if (i,k) in best and ((j,k+1) not in best or best[(i,k)][0]+c<best[(j,k+1)][0]): best[(j,k+1)]=(best[(i,k)][0]+c,best[(i,k)][1]+[' '.join(q[i:j])])
    return min((v for (e,k),v in best.items() if e==n),key=lambda v:(len(v[1]),v[0]))[1]
def para(x,y,t,z,w,fill,mx,lh=1.6,anchor='start'):
    L=wrap(t,z,w,mx);return ''.join(text(x,y+i*z*lh,l,z,w,fill,anchor) for i,l in enumerate(L)),y+(len(L)-1)*z*lh
def r(x,y,w,h,f,rx=0,a=''): return f'<rect x="{num(x)}" y="{num(y)}" width="{num(w)}" height="{num(h)}" fill="{f}"'+(f' rx="{rx}"' if rx else '')+a+'/>'
CSS=('<style>@keyframes h{0%,11%,100%{transform:none;animation-timing-function:ease-out}1.2%{transform:scale(1.05,.92);animation-timing-function:cubic-bezier(.2,.7,.4,1)}4.4%{transform:translateY(-6px) scale(.98,1.03);animation-timing-function:cubic-bezier(.6,0,.9,.5)}7.2%{transform:scale(1.05,.93);animation-timing-function:ease-out}8.9%{transform:translateY(-1.6px)}}'
 '.h{animation:h 6s infinite;transform-box:fill-box;transform-origin:50% 100%}'
 '@keyframes p{0%,5.4%,100%{transform:none}1.5%,2.2%{transform:translateY(4px)}}.p{animation:p 6s cubic-bezier(.3,.7,.3,1) infinite}'
 '@keyframes f{to{transform:translateY(9px)}}.f{animation:f 3.4s ease-in-out infinite alternate}'
 '@keyframes v{0%,8%{transform:none}44%{transform:translate(26px,0)}50%,56%{transform:translate(26px,0) scaleX(-1)}92%{transform:scaleX(-1)}98%,100%{transform:none}}.v{animation:v 8s ease-in-out infinite;transform-box:fill-box;transform-origin:50% 100%}'
 '@keyframes a{0%{transform:scaleX(0);animation-timing-function:linear}12%,100%{transform:none}}@keyframes b{0%{transform:scaleX(0);animation-timing-function:linear}4.34%,100%{transform:none}}.a{animation:a 5s infinite;transform-box:fill-box;transform-origin:0 0}.b{animation:b 5s infinite;transform-box:fill-box;transform-origin:0 0}'
 '@keyframes c{0%,4.2%{opacity:0}5%,100%{opacity:1}}.c{animation:c 5s infinite}@keyframes d{0%,11.9%{opacity:0}12.6%,100%{opacity:1}}.d{animation:d 5s infinite}'
 '@media(prefers-reduced-motion:reduce){.h,.f,.v,.p,.a,.b,.c,.d{animation:none}}</style>')
def hop(i,n,body,span=2.4,every=6): return f'<g class="h" style="animation-delay:{num(i/max(n,1)*span)}s{"" if every==6 else f";animation-duration:{every}s"}">{body}</g>'
def svg(name,w,h,body,title):
    os.makedirs(OUT,exist_ok=True);h=math.ceil(h);s=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {num(w)} {h}" width="{num(w)}" height="{h}" role="img"><title>{title}</title>{CSS if "class=" in body else ""}{body}</svg>'
    open(f'{OUT}/{name}.svg','w').write(s);return h
def both(name,fn,title):
    """낮과 밤, PC와 휴대폰 네 장을 만든다. fn(테마 0/1, 휴대폰인지) -> (폭, 높이, 내용)"""
    return {(m,t):svg(f'{name}{"-m" if m else ""}-{("day","night")[t]}',*fn(t,m),title) for m in (0,1) for t in (0,1)}
def sprite(n,t): return 'data:image/webp;base64,'+base64.b64encode(open(f'{SPR}{n}-{t}.webp','rb').read()).decode()
def dark_on(c): return c in('yellow','gray','orange','pink','green','sky')
def brick(x,y,w,h,c,label='',z=17,studs=True,wt='x',press=None):
    """윗면에 돌기가 있는 장난감 벽돌. 어느 테마에서도 읽히도록 바탕색을 스스로 가진다. press는 저절로 눌렸다 올라오는 차례(초)"""
    a,b=C[c];top='';n=max(2,round((w-16)/26));st=(w-20)/n;q=6 if studs else 0;y0=y+q
    if studs: top+=''.join(r(x+10+st*i+(st-14)/2,y,14,8,b,2)+r(x+10+st*i+(st-14)/2,y,14,5,a,2) for i in range(n))
    top+=r(x,y0,w,h-q-5,a,5)+r(x+4,y0+2,w-8,2,'#ffffff',1,' opacity=".35"')
    if label: t0,t1=ink('가',z,wt);cy=y0+(h-q-5)/2+.5;top+=text(x+w/2,cy-(t0+t1)/2,label,z,wt,'#14181f' if dark_on(c) else '#ffffff','middle')
    return r(x,y0+4,w,h-q-4,b,5)+(top if press is None else f'<g class="p" style="animation-delay:{num(press)}s">{top}</g>')
TILT=(-4,3,-2,4,-3,2,3,-4)
# ---- 이름과 소개 ----
def who(t,m):
    a,b='유승원','AI 도구랑 웹 제품, 브라우저 게임을 만들어요.'
    if m: return MW,72,text(MW/2,26,a,28,'x',INK[t],'middle')+text(MW/2,57,b,16,'m',SOFT[t],'middle')
    w0,w1=width(a,28,'x'),width(b,17,'m');x=(W-w0-16-w1)/2;return W,54,text(x,34,a,28,'x',INK[t])+text(x+w0+16,33,b,17,'m',SOFT[t])
both('who',who,'유승원. AI 도구랑 웹 제품, 브라우저 게임을 만들어요.')
# ---- 바로가기: 포트폴리오를 절반 폭으로 크게, 나머지 셋은 남은 절반에 ----
half=col(2,0)[1];third=(W-half-3*G)/3
NAV=[('portfolio','포트폴리오','orange',0,half),('house','집 짓고 가기','blue',half+G,third),('farm','커밋 농장','green',half+2*G+third,third),('mail','메일','pink',W-third,third)]
edge=[0,half+G/2,half+G+third+G/2,W-third-G/2,W]
for i,(k,l,c,x,w) in enumerate(NAV):
    svg('nav-'+k,edge[i+1]-edge[i],60,brick(x-edge[i],2,w,54,c,l,20 if i==0 else 17,press=.8+i*.12),l)
    if i==0: svg('nav-'+k+'-m',MW,60,brick(0,2,MW,52,c,l,19,press=.8),l);continue
    j=i-1;w=(MW-20)/3;svg('nav-'+k+'-m',MW/3,56,brick(j*(w+10)-j*MW/3,2,w,48,c,l,15.5,press=.8+i*.12),l)
# ---- 구역 제목 ----
HEAD=[('six','자랑 좀 할게요','이 일곱 개는 꼭 눌러 보세요.','cup',62,64,40),
 ('nine','이것도 만들었어요','작은 게임이랑 일할 때 쓰는 도구예요.','bucket',66,25,0),
 ('capsule','캡슐 뽑기','고르기 귀찮으면 뽑으세요. 셋~다 설치 없이 바로 놀 수 있어요.','capsule',46,0,42),
 ('farm','커밋 농장','커밋을 많이 한 날일수록 크게 자라요. 하루에 한~번 새로 그려요.','tractor',50,47,6),
 ('street','집 짓고 가세요','마음에 드는 집을 누르면 신청 글이 열려요. 그대로 제출하면 잠시~뒤 거리에 집이 생겨요.','house-pink',68,38,36),
 ('how','어떻게 만들었냐면','여기 있는 블록 그림은 전부 제가 짠 렌더러로 그렸어요. 프로필에는 자바스크립트도 CSS도 못 쓰거든요.','bricks',62,44,50)]      # 마지막 두 숫자는 앞 구역과의 사이를 맞추려고 PC와 휴대폰에서 위에 더 두는 여백
from PIL import Image
def prop(a,sp,sh,t,m,up=0):
    """구역 제목과 그 옆의 소품. 열기구는 떠다니고 트랙터는 오가고 나머지는 뛴다."""
    z=31 if m else 44;im=Image.open(f'{SPR}{sp}-{t}.webp');h=sh*(.74 if m else 1);w=h*im.width/im.height;y=(60 if m else 78)+up;mv=dict(balloon='f',tractor='v').get(sp,'h')
    return jump(0,y,a,z,'x',INK[t],TILT)+f'<g class="{mv}"><image href="{sprite(sp,t)}" x="{num(width(a,z,"x")+(8 if m else 12))}" y="{num(y+5-h)}" width="{num(w)}" height="{num(h)}"/></g>'
def head(k,t_,note,sp,sh,*ups):
    def fn(t,m):
        up=ups[m];o=prop(t_,sp,sh,t,m,up);y=(60 if m else 78)+up
        if m: p,y=para(0,y+34,note,16,'m',SOFT[t],MW,1.6);return MW,y+12,o+p
        x,c=col(2,1);L=wrap(note,17,'m',c);o+=''.join(text(x,y-2-(len(L)-1-i)*26,l,17,'m',SOFT[t]) for i,l in enumerate(L));return W,y+20,o
    both('head-'+k,fn,t_)
def intro(t,m):
    a,b='나의 저장소','공개해 둔 열다섯 개를 여기 모아 놨어요. 지도를 펼쳐서 아무~데나 들어가 보세요. 다크~모드에서는 밤이 되고 불꽃이 터져요.'
    if m: p,y=para(0,94+34,b,16,'m',SOFT[t],MW,1.65);return MW,y+14,prop(a,'balloon',74,t,m,34)+p
    x,c=col(2,1);L=wrap(b,17,'m',c);return W,122,prop(a,'balloon',74,t,m,24)+''.join(text(x,100-(len(L)-1-i)*28,l,17,'m',SOFT[t]) for i,l in enumerate(L))
both('intro',intro,'나의 저장소')
for q in HEAD: head(*q)
# ---- 대표 저장소 일곱 개 ----
PW=W*.47;OFF=col(2,1)[0]-PW-G                                     # 그림이 왼쪽일 때 글이 두 번째 선에 서도록 미는 폭
SIGN=('M4 15C7 3 12 3 10 12S7 20 10 13 17 6 18 11 15 18 20 14 25 9 27 11 25 16 29 15 34 11 37 12','M4 8C9 4 13 6 9 12S4 19 10 16 17 7 20 7 17 16 21 15 25 8 28 9 26 16 30 14L37 9','M5 17C8 8 10 4 12 5S9 17 13 15 17 9 20 10 18 16 23 14 28 6 30 7 27 17 37 13','M4 12C8 6 12 6 12 10S7 17 5 14 13 9 17 10 19 15 23 12 26 7 29 9 29 15 37 11')
def found(x,y,w,t):
    """문서에 있는 서명 15개에 모델이 박스를 치는 그림. 하나는 끝까지 못 찾는다."""
    x+=2.3;w-=4.6;n=8;g=7;s=(w-(n-1)*g)/n;h=min(s*.72,34);a='#ff6a1f';o='<style>@keyframes zb{0%,3%{opacity:0;transform:scale(1.35)}6%{opacity:1;transform:scale(.95);animation-timing-function:ease-out}8%,88%{opacity:1;transform:none}92%,100%{opacity:0;transform:none}}.zb{transform-box:fill-box;transform-origin:50% 50%;animation:zb 7s infinite}@media(prefers-reduced-motion:reduce){.zb{animation:none}}</style>'
    for i in range(15):
        v,u=divmod(i,n);X=x+u*(s+g)+(v*(s+g)/2);Y_=y+v*(h+10);k=min(s/42,h/23)
        o+=r(X,Y_,s,h,('#f3f0e8','#ece7da')[t],3)+f'<path d="{SIGN[(i*3+v)%4]}" transform="translate({num(X+(s-41*k)/2)} {num(Y_+(h-23*k)/2)}) scale({num(k*100)[:5]}e-2)" fill="none" stroke="#27324a" stroke-width="1.9" stroke-linecap="round"/>'
        if i!=10: o+=f'<g class="zb" style="animation-delay:{num((i-(i>10))*.16)}s"><rect x="{num(X-1)}" y="{num(Y_-1)}" width="{num(s+2)}" height="{num(h+2)}" rx="3" fill="none" stroke="{a}" stroke-width="2.6"/>{r(X-2.3,Y_-5,s*.36,7,a,1.5)}</g>'
    return o,2*h+10
DOK=('..c..c..c..nn.','.cc.cc.cc..nnn','.ccccccccc.nnn','.bbbbbbbbb.nnn','bbyybbbyybbnn.','bbykbbbykbbnn.','.bbbbbbbbb.g..','.bwrrrrrwb.g..','..bbbbbbb.bb..','.wwwbbbwwwbb..','.wwwwwwwww....','.rrrrrrrrr....')
EGG=('...f....','..ff.f..','..fffff.','.ffffff.','..wwww..','.wwyyww.','.wwyrww.','.wwyrww.','..wyyw..','.vvvvvv.','vvvvvvvv','vvvvvvvv')
def chain(x,y,w,t):
    """도깨비가 방망이로 치면 귀신이 앞에서부터 줄줄이 터지는 줄. 한 칸이 게임의 귀신 하나다."""
    k=3.5;H_=12*k;a=14*k+8;pitch=8*k+(7 if w>380 else 6);n=int((w-a+6)//pitch);pitch=(w-a-8*k)/(n-1);o='<style>@keyframes zd{0%,1%{transform:none}2.6%{transform:rotate(-9deg)}5%{transform:rotate(13deg) translateX(5px);animation-timing-function:ease-out}11%,100%{transform:none}}@keyframes zg{0%,1.4%{transform:none;opacity:1}2.4%{transform:scale(1.14,.8);opacity:1}3.8%{transform:scale(.7,1.2);opacity:0}62%{transform:translateY(12px) scale(.9);opacity:0}67%{transform:translateY(-4px);opacity:1}70%,100%{transform:none;opacity:1}}@keyframes zp{0%,2.4%{transform:scale(.3);opacity:0}3.2%{opacity:1;animation-timing-function:ease-out}10%,100%{transform:scale(1.25);opacity:0}}.zd,.zg,.zp{transform-box:fill-box}.zd{transform-origin:30% 100%;animation:zd 6s infinite}.zg{transform-origin:50% 100%;animation:zg 6s infinite}.zp{transform-origin:50% 50%;opacity:0;animation:zp 6s infinite}@media(prefers-reduced-motion:reduce){.zd,.zg,.zp{animation:none}}</style>'
    lay=lambda X,rows,c:''.join(pix(X,y,[''.join('#' if v==q else '.' for v in l) for l in rows],k,f) for q,f in c.items())
    o+=f'<g class="zd" shape-rendering="crispEdges">{lay(x,DOK,dict(b="#2b67d6",c="#4fb4ff",y="#ffd23f",r="#e0402f",w=("#cfc4ae","#f6f0e2")[t],n="#9a5531",k="#16181d",g="#f0a92e"))}</g>'
    for i in range(n):
        X=x+a+i*pitch;g=i*3//n;v,f=(('#6a4bd0','#3f9dff'),('#1f8a80','#2fc79b'),('#c0502c','#ff7a2a'))[g];d=f' style="animation-delay:{num(.12+i*.13)}s"';cx,cy=X+4*k,y+H_*.56
        o+=f'<g class="zg" shape-rendering="crispEdges"{d}>{lay(X,EGG,dict(f=f,w=("#ecd9b4","#fff6e4")[t],y="#f5b52a",r="#c43a2b",v=v))}</g>'
        o+=f'<g class="zp"{d}>'+''.join(r(cx+math.cos(q*math.pi/4)*15-2.5,cy+math.sin(q*math.pi/4)*15-2.5,5,5,('#ffc21f',f)[q%2],1) for q in range(8))+'</g>'
    return o,H_
APPS=[('blue','..####.. .#.##.#. #..##..# ######## #..##..# #..##..# .#.##.#. ..####..'),('gray','.######. .#....#. .######. .#.#.##. .######. .#.#.##. .######. ........'),('dark','..####.. .#..#.#. #...#..# #...#..# #...##.# #......# .#....#. ..####..'),('purple','######## #......# #.#.##.# #......# #.#.##.# #......# #.#.##.# ########'),('yellow','........ .###.... ######## #......# #......# #......# ######## ........'),('red','...##... .#.##.#. ..####.. ######## ######## ..####.. .#.##.#. ...##...'),
 ('sky','.#.#.#.. #######. #.....#. #.###.#. #.....#. #.###.#. #.....#. #######.'),('pink','......## .....### ....###. ...###.. ..##.... .###.... ####.... ##......'),('green','######## #.#....# #......# #...#..# #.#.##.# ######## ........ ........'),('gray','..####.. ######## .#....#. .#.##.#. .#.##.#. .#.##.#. .#....#. .######.'),('orange','###..... ###.###. ....###. ###.###. ###..... ###.###. ....###. ....###.'),('dark','...##... .######. .##..##. ##....## ##....## .##..##. .######. ...##...'),
 ('red','#......# .#....#. ..#..#.. ...##... ..####.. .#.##.#. #.#..#.# .#....#.'),('yellow','#######. #.....#. #.###.#. #.....#. #.##..#. #...###. #...##.. #####...'),('green','........ ......#. ..#...#. ..#.#.#. #.#.#.#. #.#.#.#. #.#.#.#. ########'),('dark','######## #......# #.#....# #..#...# #.#....# #...##.# #......# ########'),('blue','######## #......# #......# #......# ######## ...##... ..####.. ........')]
def pix(x,y,rows,s,f):
    """픽셀 그림. 가로로 이어진 칸은 한 조각으로 그린다."""
    o=''
    for v,row in enumerate(rows):
        u=0
        while u<len(row):
            e=u
            while e<len(row) and row[e]=='#': e+=1
            if e>u: o+=r(x+u*s,y+v*s,(e-u)*s+.15,s+.15,f)
            u=max(e,u+1)
    return o
def apps(x,y,w,t):
    """실제로 들어 있는 앱 17개의 아이콘"""
    g=6;s=(w-8*g)/9;h=s+4;k=s*.074;o=''
    for i,(c,p) in enumerate(APPS):
        u,v=i%9,i//9;X,Y_=x+u*(s+g),y+v*(h+g);f='#14181f' if dark_on(c) else '#ffffff';o+=hop(i,17,r(X,Y_+3,s,h-3,C[c][1],6)+r(X,Y_,s,s,C[c][0],6)+pix(X+(s-8*k)/2,Y_+(s-8*k)/2,p.split(),k,f),3)
    return o,h*2+g
def marbles(x,y,w,t):
    s=w/14;o='';d=s-6
    for i in range(28):
        u,v=i%14,i//14;cx,cy=x+u*(w-d)/13+d/2,y+v*(d+7)+d/2
        o+=hop(i,28,f'<circle cx="{num(cx)}" cy="{num(cy)}" r="{num(d/2)}" fill="#5a48f5"/><circle cx="{num(cx-d*.16)}" cy="{num(cy-d*.18)}" r="{num(d*.12)}" fill="#fff" opacity=".85"/>',3.2,7)
    return o,2*d+7
def tickets(x,y,w,t):
    n=35;s=(w+3)/n;o=''
    for i in range(n): o+=hop(i,n,''.join(r(x+i*s,y+v*19,s-3,15,C['orange'][0],1.5) for v in range(3)),2.8,8)
    return o,53
def bars(x,y,w,t):
    """두 막대가 같은 속도로 찬다. 5초마다 실제 600ms와 217ms 길이로 다시 재생한다."""
    b=w*217/600;o=''
    for yy,q,c,cl,la,lz,f in ((y,w,'gray','a','d','고치기 전 600ms','#14181f'),(y+36,b,'blue','b','c','고친 뒤 217ms','#ffffff')):
        o+=r(x,yy,w,28,LINE[t],4,' opacity=".55"')+f'<g class="{cl}">{r(x,yy,q,28,C[c][1],4)}{r(x,yy,q,25,C[c][0],4)}</g>'
        o+=text(x+10,yy+18.5,lz,14.5,'x',f if width(lz,14.5,'x')<q-14 else INK[t],cls=f' class="{la}"')
    return o,64
MAGE=('....gg......f.','..gggggg...fff','.gggggggg..fyf','.ggkkkkgg...n.','.gkwwwwkg...n.','.gkewwekg...n.','.gkwwwwkg...n.','.sgkwwkgs...n.','ssbbbbbbssssn.','ssbbyybbs...n.','.gggggggg...n.','ggg.ss.ggg..n.')
FIRE=('...f...','..ff...','..fff..','.ffyff.','.fyyff.','.fyyyf.','bbbbbbb','.bbbbb.')
def fires(x,y,w,t):
    """마법사가 지팡이를 내리치면 화로 25개가 앞에서부터 초록으로 바뀌는 그림. 화로 하나가 동작 하나다."""
    k=3.5;q=2.45;a=14*k+10;n=13;p=(w-a-7*q)/(n-1);h=12*k;gap=h-16*q;lay=lambda X,Y_,rows,c,k:''.join(pix(X,Y_,[''.join('#' if v==u else '.' for v in l) for l in rows],k,f) for u,f in c.items());cut=lambda f:[''.join(v if f(i) else '.' for i,v in enumerate(l)) for l in MAGE]
    o='<style>@keyframes zs{0%{transform:none}2%{transform:translateY(-6px);animation-timing-function:cubic-bezier(.7,0,1,.6)}3.6%{transform:translateY(2px)}6%,100%{transform:none}}@keyframes zv{0%,3.4%{opacity:0}4.4%,58%{opacity:1}62%,100%{opacity:0}}.zs{animation:zs 6s infinite}.zv{opacity:0;animation:zv 6s infinite}@media(prefers-reduced-motion:reduce){.zs,.zv{animation:none}}</style>'
    o+='<defs>'+''.join(f'<g id="{i}">{lay(0,0,FIRE,c,q)}</g>' for i,c in (('zo',dict(f='#ff6a1f',y='#ffc21f',b=('#7d5a3a','#96704c')[t])),('zg',dict(f='#22a565',y='#a9f5c4'))))+'</defs><g shape-rendering="crispEdges">'
    mg=dict(g=('#1f7d45','#2b9a57')[t],k='#16181d',w=("#e2d3ae","#f3e8cc")[t],e='#35d67c',s=('#a4adbb','#c3cad6')[t],b='#b98a3e',y='#ffd23f');o+=lay(x,y,cut(lambda i:i<11),mg,k)+f'<g class="zs">{lay(x,y,cut(lambda i:i>10),dict(f="#22a565",y="#a9f5c4",n=("#7a5333","#96704c")[t],s=mg["s"]),k)}</g>'
    for i in range(25):
        v=i>=n;u=i-n+.5 if v else i;g=f'x="{num(x+a+u*p)}" y="{num(y+(8*q+gap if v else 0))}"';o+=f'<use href="#zo" {g}/><use href="#zg" {g} class="zv" style="animation-delay:{num(u*.11)}s"/>'
    return o+'</g>',h
MAIN=[('autolabel','AutoLabel','라벨링은 모델한테 먼저 시키고, 저는 고쳐서 승인만~해요. 모델이 못 찾는 건 승인한 사진으로 따로 가르쳐요. 기본~기능은 전부 제~컴퓨터에서 돌아가요.','서명 15개 중 14개','orange','문서 사진에서 이름만 알려 주고 찾게 한 결과예요. 엉뚱한 데 친 박스는 없었어요.',found,(820,754),['구경하기','측정 방법','코드']),
 ('hanbatang','한바탕','도깨비로 귀신 떼를 때려잡으면서 고을~셋을 넘는 서바이버 게임이에요. 설치~없이 바로 시작돼요.','하나 잡으면 줄줄이','red','처음엔 도망 다니기 바빠요. 보물을 모으면 귀신~하나가 쓰러질 때 옆~귀신도 따라 쓰러져요.',chain,(820,822),['지금 플레이','코드']),
 ('pocket','PocketDesk OS','브라우저 탭 안에 컴퓨터 한~대를 넣었어요. 새로고침해도 창이랑 파일이 그대로 있어요.','앱 17개','blue','커밋하기 전에 검사 아홉 개를 돌려요. 하나라도 걸리면 거기서 멈춰요.',apps,(820,826),['켜 보기','검사 목록','코드']),
 ('claude','Claude Agent Kit','제가 매일 쓰는 Claude~Code 설정이에요. 요청에 맞는 스킬과 에이전트를 고르고, 위험한~명령은 실행하기 전에 막아요.','시험 28개 다 통과','purple','제가 만든 한국어 문제예요. 스킬이랑 권한을 맞게 골랐는지 38개 항목으로 채점했어요.',marbles,(820,654),['구경하기','코드']),
 ('codex','Codex Agent Kit','Codex에서 쓰는 설정이에요. 스킬~122개를 담아 두고, 지금~할~일에 맞는 걸 골라요.','105문제 전부 정답','orange','한국어로 시킨 일 105개예요. 이~시험에서 권한이나 안전 판단을 틀린 적은 없었어요.',tickets,(820,642),['티켓 뽑기','코드']),
 ('portfolio','포트폴리오','뭐가 문제였고 왜~그렇게~고쳤는지 하나씩 적어 놨어요.','600ms를 217ms로','blue','관리자 홈 응답 시간이에요. 로컬에서 쟀고, 막대도 딱 그 속도로 차요.',bars,(820,704),['포트폴리오','217ms 이야기']),
 ('sorcerer','암흑의 마법사','브라우저에서 직접 움직이는 3D~마법사예요. 걷고, 날고, 번개를~부르고, 왕좌~옆 석상을 깨워서 싸울 수도 있어요.','동작 25가지','green','동작마다 느리게 돌려 보거나 한~장씩 넘겨 볼 수 있어요. 몸도 부품~16개로 벌려 볼 수 있어요.',fires,(820,850),['움직여 보기','동작 보기','코드'])]
BTN=dict(autolabel='orange',hanbatang='red',pocket='blue',claude='purple',codex='orange',portfolio='blue',sorcerer='green')
def main(i,k,name,desc,big,acc,cap,viz,sz,btn):
    def fn(t,m):
        w=MW if m else W/2-G/2-OFF-.0;w=MW if m else PW-OFF;x=0 if (m or i%2==0) else OFF
        def lay(y0):
            z,zb,zd=(26,33,16) if m else (28,38,17);y=y0+z*.8;o=text(x,y,name,z,'x',INK[t]);p,y=para(x,y+(32 if m else 35),desc,zd,'m',INK[t],w,1.62);o+=p
            y+=56 if m else 60;o+=text(x,y,big,zb,'x',NUM[acc][t]);v,h=viz(x,y+17,w,t);o+=v;p,y=para(x,y+17+h+26,cap,15,'m',SOFT[t],w,1.55);return o+p,y+14
        o,y=lay(6)
        if m: return MW,y+(12 if k=='portfolio' else 0),o      # 태블릿에서 버튼이 언제나 그림 아래 줄에 오게 한다
        q=f'{HERE}/../../assets/town/{k}-day.webp';iw,ih=Image.open(q).size if os.path.exists(q) else sz;pad=max(6,(PW*ih/iw-(y+58))/2);o,y=lay(pad);return PW,y,o
    def wide(t):
        """그림이 화면 폭을 다 쓰는 저장소. 글은 그 아래 두 단으로 나눈다."""
        x,c=col(2,1);p,y=para(0,75,desc,17,'m',INK[t],c-20,1.62);v,h=viz(x,58,c,t);q,z=para(x,58+h+26,cap,15,'m',SOFT[t],c,1.55)
        return W,max(y,z)+14,text(0,38,name,28,'x',INK[t])+p+text(x,38,big,38,'x',NUM[acc][t])+v+q
    both('main-'+k,(lambda t,m:fn(t,m) if m else wide(t)) if k=='hanbatang' else fn,name)
    for j,b in enumerate(btn):
        w=width(b,16,'x')+30;side=i%2 and k!='hanbatang';svg(f'btn-{k}-{j}',w+8+(OFF if side and j==0 else 0),50,brick(OFF if side and j==0 else 0,2,w,44,BTN[k] if j==0 else 'gray',b,16,press=1.6 if j==0 else None),b)
        svg(f'btn-{k}-{j}-m',w+8,50,brick(0,2,w,44,BTN[k] if j==0 else 'gray',b,16,press=1.6 if j==0 else None),b)
for i,q in enumerate(MAIN): main(i,*q)
# ---- 작은 저장소 여덟 개의 이름 ----
MORE=[('rune','잿빛의 숲','한 판 5분짜리 숲 서바이버'),('workroom','Workroom Portal','AI가 해 온 일을 팀이랑 나눠 보는 곳'),('blog','하루의 생활연구소','새벽에 글을 준비해 두는 블로그 자동화'),('coloring','오늘의 색칠','도안 112장짜리 색칠 놀이'),('car','3D 쇼룸','돌려 보고, 직접~몰아~보는 차~다섯~대'),('apple','사과 팡팡','합이 10이면 터지는 사과 퍼즐'),('pang','말랑','60초 동안 인형을 맞춰 뽑는 퍼즐'),('pyxis','Pyxis','기업 정보를 모아서 찾아보는 도구')]
for i,(k,n,d) in enumerate(MORE):
    s=W/4;x,c=col(4,i%4);cx=x+c/2-(i%4)*s
    for t in (0,1): p,y=para(cx,51,d,15,'m',SOFT[t],c-16,1.5,'middle');svg(f'more-{k}-{("day","night")[t]}',s,102,text(cx,26,n,20,'x',INK[t],'middle')+p,n)
# ---- 입주 신청용 집 ----
META=json.load(open(SPR+'meta.json'))
def house(k,l,c,t,s,x,w,z):
    """집터 양끝과 벽돌 양끝을 같은 정렬선에 세운다. x는 이 칸 안에서 왼쪽 선의 자리다."""
    q=META['house-'+k];a=w/(22*math.sqrt(2));cy=2+q['oy']*a-10*a;y=cy+w*.36;e=x+w;rest=s-e                          # 옆 칸으로 넘어가는 그림자는 칸 끝에서 서서히 사라지게 한다
    fade=f'<defs><linearGradient id="g" gradientUnits="userSpaceOnUse" x1="{num(e)}" x2="{num(s)}"><stop stop-color="#fff"/><stop offset="1"/></linearGradient><mask id="k" maskUnits="userSpaceOnUse" x="0" y="-20" width="{num(s)}" height="{num(y+40)}"><rect y="-20" width="{num(s)}" height="{num(y+40)}" fill="url(#g)"/></mask></defs>' if rest>2 else ''
    msk=' mask="url(#k)"' if fade else ''
    return s,y+44,fade+hop('blue orange green yellow pink white'.split().index(k),6,f'<image href="{sprite("house-"+k,t)}" x="{num(x+w/2-q["ox"]*a)}" y="{num(cy-q["oy"]*a)}" width="{num(q["w"]*a)}" height="{num(q["h"]*a)}"{msk}/>')+brick(x,y,w,42,c,l,z)
for i,(k,l,c) in enumerate((('blue','파란 집','blue'),('orange','이층집','orange'),('green','온실','green'),('yellow','텐트','yellow'),('pink','탑','pink'),('white','이글루','gray'))):
    for t in (0,1):
        T=('day','night')[t];x,w=col(6,i);svg(f'house-{k}-{T}',*house(k,l,c,t,W/6,x-i*W/6,w,16),l+' 짓기')
        j=i%3;w=(MW-24)/3;svg(f'house-{k}-m-{T}',*house(k,l,c,t,MW/3,j*(w+12)-j*MW/3,w,15.5),l+' 짓기')
# ---- 접힌 내용을 여는 벽돌과 안내 ----
w=col(4,0)[1]-14.8                                                 # 앞에 붙는 펼침 표시 14.8px를 빼야 옆 글이 정렬선에 선다
for k,l,c,h in (('map','지도 펼치기','red','가고 싶은 곳을 누르면 바로 열려요.'),('find','숨은 그림 찾기','yellow','강아지, 풍선, 오리, 여우, 숫자 10'),('answer','정답 보기','gray','정말 못 찾겠으면 누르세요.'),('switch','낮밤 바꾸기','purple','건물이 하나씩 차례로 바뀌어요.'),('read','글로 읽기','gray','그림 빼고 글자만 모았어요.')):
    svg('fold-'+k,w+G,48,brick(0,1,w,44,c,l,16,press=1.2 if k=='map' else None),l)
    for t in (0,1): svg(f'hint-{k}-{("day","night")[t]}',298,48,text(0,29.5,h,15,'m',SOFT[t]),h)      # 폭이 모두 같아야 좁은 화면에서 셋이 함께 아랫줄로 내려간다
for i,(k,l,c) in enumerate((('red','빨간 캡슐','red'),('yellow','노란 캡슐','yellow'),('blue','파란 캡슐','blue'))): w1=col(2,1)[1]-30;svg('cap-'+k,w1,58,brick(0,2,w1-4,52,c,l,18,press=1+i*.12),l);svg('cap-'+k+'-m',280,56,brick(0,2,276,50,c,l,17,press=1+i*.12),l)
for k,l,c in (('red','사과 팡팡 하러 가기','red'),('yellow','잿빛의 숲 하러 가기','yellow'),('blue','3D 쇼룸 보러 가기','blue')): w2=width(l,16,'x')+34;svg('play-'+k,w2+8,50,brick(0,2,w2,44,c,l,16,press=2.6),l)
open(f'{OUT}/blank.svg','w').write('<svg xmlns="http://www.w3.org/2000/svg" width="1" height="1"/>')
# ---- 지은 방법 ----
HOW=[('쌓기','orange','파이썬으로 블록을 쌓았어요. 한~채가 가로세로 40칸이에요.'),('빛','yellow','경로 추적 렌더러를 직접~짰어요. 밤에는 창문이랑 가로등이 조명이에요.'),('움직임','blue','그림 72장에서 96장을 이어서 움직여요. 배경은 투명하게 뺐어요.'),('농장과 거리','green','GitHub Actions가 기록이랑 신청을 읽고 알아서 다시 그려요.')]
def how(t,m):
    """장면마다 짓는 단계를 하나씩 보여 준다."""
    o='';Y=8 if m else 0                                           # 뛰어오르는 블록이 위에서 잘리지 않게 비운다
    for i,(a,c,d) in enumerate(HOW):
        q=META[f'how{i+1}'];im=f'<image href="{sprite(f"how{i+1}",t)}" '
        if m:
            k=104/(22*math.sqrt(2));o+=hop(i,4,im+f'x="{num(52-q["ox"]*k)}" y="{num(Y+66-q["oy"]*k)}" width="{num(q["w"]*k)}" height="{num(q["h"]*k)}"/>',2,7)+text(124,Y+34,a,20,'x',INK[t]);p,y=para(124,Y+61,d,15,'m',SOFT[t],MW-124,1.55);o+=p;Y=max(y+30,Y+140)
        else:
            x,w=col(4,i);k=(w-12)/(22*math.sqrt(2));cy=158;o+=hop(i,4,im+f'x="{num(x+(w-12)/2-q["ox"]*k)}" y="{num(cy-q["oy"]*k)}" width="{num(q["w"]*k)}" height="{num(q["h"]*k)}"/>',2,7)+text(x,252,a,20,'x',INK[t]);p,y=para(x,280,d,15,'m',SOFT[t],w,1.6);o+=p;Y=max(Y,y+16)
    return (MW if m else W),Y,o
both('how',how,'어떻게 만들었냐면')
def small_fonts():
    """농장과 거리는 매일 다시 그리므로 글자를 윤곽선으로 바꾸지 않고, 쓰는 글자만 남긴 글꼴을 SVG에 넣는다."""
    from fontTools import subset
    ch={chr(c) for c in range(32,127)}|{c for c in open(HERE+'/../../scripts/update_town.py').read() if '가'<=c<='힣' or c in '·…–'}
    for out,src in (('display','8ExtraBold'),('text','5Medium')):
        o=subset.Options();o.flavor='woff2';o.layout_features=['kern'];o.legacy_kern=True;f=subset.load_font(f'{FD}/Paperlogy-{src}.woff2',o);q=subset.Subsetter(o);q.populate(text=''.join(sorted(ch)));q.subset(f);subset.save_font(f,SPR+out+'.woff2',o)
small_fonts()
fs=os.listdir(OUT);print(len(fs),'개',round(sum(os.path.getsize(f'{OUT}/{f}') for f in fs)/1024),'KB')
