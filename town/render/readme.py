"""README.md를 만든다. 저장소 맨 위 폴더에서 python3 town/render/readme.py. 그림 태그가 길어 손으로 쓰지 않는다."""
import re,json,os
from urllib.parse import quote
RAW='https://raw.githubusercontent.com/Seung-Won-Yu/Seung-Won-Yu/'
A=RAW+'main/assets/town/';U=RAW+'main/assets/ui/';S=RAW+'profile-stats/assets/activity/'
G='https://github.com/Seung-Won-Yu/';L='https://seung-won-yu.github.io/';ME='https://github.com/Seung-Won-Yu'
TAB='(max-width: 1199px)';MID='(max-width: 1011px)';BIG='(min-width: 1012px)';PH='(max-width: 767px)';NAR='(max-width: 899px)'      # 본문 폭: 1280px 이상 846, 1024에서 590, 768에서 398, 390에서 308
def plain(t): return re.sub(r'\s+',' ',re.sub(r'</?sub>|[*][*]','',t)).strip()
def once_x(n):
    """배율 1인 모니터에는 표시 폭과 픽셀이 1:1인 그림을 보낸다. 반드시 어두운 테마 줄 뒤에 둔다. GitHub은 두 조건을 한 줄에 섞으면 배율 조건까지 지우고, srcset에 여럿을 적으면 첫째만 남긴다."""
    return f'<source type="image/avif" media="(max-resolution: 1dppx)" srcset="{A}{n}-1x.avif">' if os.path.exists(f'assets/town/{n}-1x.avif') else ''
def pc(w): return f'{w/8.46:.3f}%'                                   # 846px 격자에서의 폭
def view(px): return re.search(r'viewBox="0 0 ([\d.]+) (\d+)"',open('assets/ui/'+px+'.svg').read()).groups()
def art(name,alt,width,phone=None,tab=False,extra='',small='-s',only=None):
    """움직이는 그림. GitHub은 테마를 직접 고른 사람에게 'prefers-color-scheme: dark' 조건을 통째로 켜고 끈다.
    다른 조건과 묶은 줄에는 빈칸 없이 적어 그 처리에서 빠지게 한다. only는 그 화면에서만 보이게 한다."""
    d,n=A+name+'-day',A+name+'-night';q=[];P=NAR if tab else PH      # 넷이 한 줄에 서면 이름표가 작아지는 폭까지는 둘씩 세운다
    hide=lambda m:f'<source media="{m}" srcset="{U}blank.svg" width="0" height="0">'
    if only=='wide': q.append(hide(MID))
    if only=='phone': q.append(hide(BIG))
    if small!='-s': q+=[f'<source media="{P} and (prefers-reduced-motion: reduce) and (prefers-color-scheme:dark)" srcset="{A}{small}-night.webp" width="100%">',f'<source media="{P} and (prefers-reduced-motion: reduce)" srcset="{A}{small}-day.webp" width="100%">']
    w=f' width="{phone}"' if phone else ''
    if tab: q+=[f'<source media="{P} and (prefers-reduced-motion: reduce) and (prefers-color-scheme:dark)" srcset="{n}-s.webp"{w}>',f'<source media="{P} and (prefers-reduced-motion: reduce)" srcset="{d}-s.webp"{w}>',f'<source media="{TAB} and (prefers-reduced-motion: reduce) and (prefers-color-scheme:dark)" srcset="{n}-s.webp">',f'<source media="{TAB} and (prefers-reduced-motion: reduce)" srcset="{d}-s.webp">']
    q+=[f'<source media="(prefers-reduced-motion: reduce) and (prefers-color-scheme:dark)" srcset="{n}.webp">',f'<source media="(prefers-reduced-motion: reduce)" srcset="{d}.webp">'] if only!='phone' else [
        f'<source media="{P} and (prefers-reduced-motion: reduce) and (prefers-color-scheme:dark)" srcset="{n}.webp" width="{phone}">',f'<source media="{P} and (prefers-reduced-motion: reduce)" srcset="{d}.webp" width="{phone}">',
        f'<source media="(prefers-reduced-motion: reduce) and (prefers-color-scheme:dark)" srcset="{n}.webp">',f'<source media="(prefers-reduced-motion: reduce)" srcset="{d}.webp">']
    if tab: q+=[f'<source type="image/avif" media="(min-width: 900px) and {TAB} and (prefers-color-scheme:dark)" srcset="{n}-s.avif">',f'<source type="image/avif" media="(min-width: 900px) and {TAB}" srcset="{d}-s.avif">']      # 태블릿에는 이름표가 들어간 그림을 쓴다
    if phone and small is not None:
        q+=[f'<source type="image/avif" media="{P} and (prefers-color-scheme:dark)" srcset="{A}{name if small=="-s" else small}-night{"-s" if small=="-s" else ""}.avif" width="{phone}">']
    if tab: q+=[f'<source media="{P} and (prefers-color-scheme:dark)" srcset="{n}-s.webp"{w}>']
    q+=[f'<source type="image/avif" media="(prefers-color-scheme: dark)" srcset="{n}.avif">',f'<source media="(prefers-color-scheme: dark)" srcset="{n}.webp">']
    if phone and small is not None:
        q+=[f'<source type="image/avif" media="{P}" srcset="{A}{name if small=="-s" else small}-day{"-s" if small=="-s" else ""}.avif" width="{phone}">']
    if tab: q+=[f'<source media="{P}" srcset="{d}-s.webp"{w}>']
    q+=[once_x(name+'-day'),f'<source type="image/avif" srcset="{d}.avif">',f'<img {extra}src="{d}.webp" width="{width}" alt="{alt}">']
    return '<picture>'+''.join(q)+'</picture>'
def words(name,alt,to,width='100%',tab=380,mid=None,phone='100%',base=U,mobile=True,title='',big=''):
    """글자 그림. 바탕과 색이 어긋나면 읽을 수 없으므로 기기 설정이 아니라 GitHub 테마를 따라야 한다.
    GitHub은 주소가 #gh-dark-mode-only 로 끝나는 링크를 어두운 테마에서만 보여 준다. 그래서 낮 그림과 밤 그림을 각각 링크로 감싼다."""
    o=''
    for t,g in (('day','light'),('night','dark')):
        if mobile=='hide': q=f'<source media="{TAB}" srcset="{U}blank.svg" width="0" height="0">'
        else: q=f'<source media="{PH}" srcset="{base}{name}-m-{t}.svg" width="{phone}"><source media="{MID}" srcset="{base}{name}-m-{t}.svg" width="{tab}"><source media="{TAB}" srcset="{base}{name}-m-{t}.svg" width="{mid or tab}">'
        if big: q=q.replace(f'<source media="{TAB}" srcset="{base}{name}-m-{t}.svg"',f'<source media="{TAB}" srcset="{base}{name}-{t}.svg"')      # 여섯 채가 한 줄에 서는 폭에서는 PC용 그림을 쓴다
        o+=f'<a href="{to}#gh-{g}-mode-only"{f" title={chr(34)}{title}{chr(34)}" if title else ""}><picture>{q}<img src="{base}{name}-{t}.svg" width="{width}" alt="{alt}"></picture></a>'
    return o
def brick(name,alt,to):
    """벽돌 버튼은 바탕색을 스스로 가져 테마와 상관없이 한 장이면 된다."""
    w,m=float(view(name)[0]),float(view(name+'-m')[0])
    return f'<a href="{to}"><picture><source media="{PH}" srcset="{U}{name}-m.svg" width="{m/3.2:.3f}%"><source media="{TAB}" srcset="{U}{name}-m.svg" width="{round(m)}"><img src="{U}{name}.svg" width="{pc(w)}" alt="{alt}"></picture></a>'
def head(key,alt,to,anchor): return f'<h3 id="{anchor}">{words("head-"+key,alt,to)}</h3>'
def fold(key,label,hint,body,name=''):
    """name이 같은 것끼리는 하나를 펼치면 나머지가 접힌다."""
    n=lambda k,a,x='':f'<picture>{x}<img src="{U}{k}.svg" alt="{a}" align="absmiddle"></picture>'
    return f'<details{f" name={chr(34)}{name}{chr(34)}" if name else ""}>\n<summary>{n("fold-"+key,label)}{n("hint-"+key+"-day",hint,f"""<source media="(prefers-color-scheme: dark)" srcset="{U}hint-{key}-night.svg">""")}</summary>\n<br>\n{body}\n</details>\n'
def pair(light,dark,alt,m='',avif=False):
    """테마마다 다른 그림 한 장. m은 휴대폰용 이름 꼬리표, avif는 한 번만 재생되는 그림이 있을 때."""
    D='(prefers-color-scheme: dark)';q=''
    if m: a,b=(x.replace('-day',m+'-day').replace('-night',m+'-night') for x in (light,dark));q+=f'<source media="{PH} and (prefers-color-scheme:dark)" srcset="{A}{b}.webp">'
    if avif: q+=f'<source media="(prefers-reduced-motion: reduce) and (prefers-color-scheme:dark)" srcset="{A}{dark}.webp"><source media="(prefers-reduced-motion: reduce)" srcset="{A}{light}.webp"><source type="image/avif" media="{D}" srcset="{A}{dark}.avif">'
    q+=f'<source media="{D}" srcset="{A}{dark}.webp">'
    if m: q+=f'<source media="{PH}" srcset="{A}{a}.webp">'
    if avif: q+=once_x(light)+f'<source type="image/avif" srcset="{A}{light}.avif">'
    return f'<picture>{q}<img src="{A}{light}.webp" width="100%" alt="{alt}"></picture>'
def svg(name,alt,to,title):
    one=lambda t:f'<a href="{to}#gh-{t}-mode-only" title="{title}"><picture><source media="{PH}" srcset="{S}{name}-mobile-{t}.svg" width="100%"><source media="{TAB}" srcset="{S}{name}-mobile-{t}.svg" width="420"><img width="100%" src="{S}{name}-{t}.svg" alt="{alt}"></picture></a>'
    return one('light')+one('dark')
PANO='왼쪽부터 은행나무와 초가집이 있는 장터골, 나룻배가 뜬 갈대나루, 땅이 말라 갈라진 가문 산성. 파란 도깨비가 방망이를 들고 달리며 귀신 떼를 차례로 터뜨리고, 산성 위로 머리를 내민 강철이까지 쓰러뜨리면 비가 내린다.'
MAIN=[
 ('autolabel','AutoLabel',L+'autolabel/','회로 기판 위를 스캐너가 오가며 부품에 색 상자를 씌우는 건물',
  '''라벨링은 모델한테 먼저 시키고, 저는 고쳐서 승인만 해요. 모델이 못 찾는 건 승인한 사진으로 따로 가르쳐요. 기본 기능은 전부 제 컴퓨터에서 돌아가요.

**문서 사진에서 서명 15개 중 14개를 찾았어요.** 이름만 알려 주고 찾게 했고, 엉뚱한 데 친 박스는 없었어요.

<sub>회로 기판 결함처럼 이름만으로는 못 찾는 것도 있어요. 자세한 숫자는 측정 방법에 있어요.</sub>''',
  [('구경하기',L+'autolabel/'),('측정 방법',G+'autolabel/blob/main/RESEARCH.md#1-이름만으로-찾기'),('코드',G+'autolabel')]),
 ('hanbatang','한바탕',L+'hanbatang/','파란 도깨비가 방망이로 땅을 치면 달걀귀신들이 줄줄이 터지는 건물. 뒤에 은행나무와 초가집이 있고, 연못에 고무 오리가 떠 있다',
  '''도깨비로 귀신 떼를 때려잡으면서 고을 셋을 넘는 서바이버 게임이에요. 설치 없이 바로 시작돼요.

**하나 잡으면 줄줄이 쓰러져요.** 처음엔 도망 다니기 바빠요. 보물을 모으면 귀신 하나가 쓰러질 때 옆 귀신도 따라 쓰러져요. 주인공은 여섯이고, 구미호랑 저승사자는 직접 찾아야 나와요.''',
  [('지금 플레이',L+'hanbatang/'),('코드',G+'hanbatang')]),
 ('pocket','PocketDesk OS',L+'pocket-desk-os/','커다란 모니터와 키보드, 그 앞에 선 사람이 있는 건물',
  '''브라우저 탭 안에 컴퓨터 한 대를 넣었어요. 새로고침해도 창이랑 파일이 그대로 있어요.

**앱은 17개예요.** 커밋하기 전에 검사 아홉 개를 돌려요. 하나라도 걸리면 거기서 멈춰요.''',
  [('켜 보기',L+'pocket-desk-os/'),('검사 목록',G+'pocket-desk-os#품질-확인'),('코드',G+'pocket-desk-os')]),
 ('claude','Claude Agent Kit',L+'claude-agent-kit/','분홍 바닥에 글자 일 모양 조형물이 서 있고 파랗고 빨간 구슬이 도는 건물',
  '''제가 매일 쓰는 Claude Code 설정이에요. 요청에 맞는 스킬과 에이전트를 고르고, 위험한 명령은 실행하기 전에 막아요.

**시험 28개를 다 통과했어요.** 제가 만든 한국어 문제예요. 스킬이랑 권한을 맞게 골랐는지 38개 항목으로 채점했어요.''',
  [('구경하기',L+'claude-agent-kit/'),('코드',G+'claude-agent-kit')]),
 ('codex','Codex Agent Kit',L+'codex-agent-kit/','주황 바닥 위 기계가 작업 티켓을 뽑아 내는 건물',
  '''Codex에서 쓰는 설정이에요. 스킬 122개를 담아 두고, 지금 할 일에 맞는 걸 골라요.

**105문제 전부 정답이었어요.** 한국어로 시킨 일 105개예요. 이 시험에서 권한이나 안전 판단을 틀린 적은 없었어요.''',
  [('티켓 뽑기',L+'codex-agent-kit/'),('코드',G+'codex-agent-kit')]),
 ('sorcerer','암흑의 마법사',L+'dark-sorcerer-3d/','초록 망토를 두른 마법사가 지팡이로 바닥을 치면 마법진이 퍼지고 화로가 초록으로 타오르는 건물. 뒤에 가시 돋친 왕좌가 있고, 양옆 석상이 눈을 뜬다',
  '''브라우저에서 직접 움직이는 3D 마법사예요. 걷고, 날고, 번개를 부르고, 왕좌 옆 석상을 깨워서 싸울 수도 있어요.

**동작이 25가지예요.** 동작마다 느리게 돌려 보거나 한 장씩 넘겨 볼 수 있어요. 몸도 부품 16개로 벌려 볼 수 있어요.''',
  [('움직여 보기',L+'dark-sorcerer-3d/#play'),('동작 보기',L+'dark-sorcerer-3d/#motion'),('코드',G+'dark-sorcerer-3d')]),
]
MORE=[
 ('rune','잿빛의 숲',L+'ash-and-amber/','한 판 5분짜리 숲 서바이버','ash-and-amber'),
 ('workroom','Workroom Portal',G+'workroom-portal','AI가 해 온 일을 팀이랑 나눠 보는 곳','workroom-portal'),
 ('blog','하루의 생활연구소','https://won0322.tistory.com/','새벽에 글을 준비해 두는 블로그 자동화','blog-writing'),
 ('coloring','오늘의 색칠',L+'today-coloring/','문질러 칠하는 색칠 놀이','today-coloring'),
 ('car','3D 쇼룸',L+'car-3d-showroom/','돌려 보고, 직접 몰아 보는 차 다섯 대','car-3d-showroom'),
 ('apple','사과 팡팡',L+'apple-burst/','합이 10이면 터지는 사과 퍼즐','apple-burst'),
 ('pang','말랑',L+'pangpang-anipang/','60초 동안 인형을 맞춰 뽑는 퍼즐','pangpang-anipang'),
 ('pyxis','Pyxis',G+'crawl','기업 정보를 모아서 찾아보는 도구','crawl'),
]
HOUSES=[('blue','파란 집'),('orange','주황 이층집'),('green','초록 온실'),('yellow','노란 텐트'),('pink','분홍 탑'),('white','하얀 이글루')]
issue=lambda t:G+'Seung-Won-Yu/issues/new?title='+quote('입주 신청: '+t)+'&body='+quote('이대로 제출하면 돼요. 제목은 바꾸지 말아 주세요.')
MAIL='mailto:a98857283@gmail.com'
INTRO='AI 도구랑 웹 제품, 브라우저 게임을 만들어요. 공개해 둔 저장소 열다섯 개를 여기 모아 놨어요.'
URL={k:u for k,_,u,*_ in MAIN+MORE};URL.update(plaza=ME,portfolio=L+'portfolio/');NAME={k:n for k,n,*_ in MAIN+MORE};NAME.update(plaza='광장, 유승원의 GitHub',portfolio='포트폴리오')      # 포트폴리오는 맨 위 버튼과 지도에만 둔다
CAP=[('red','빨간 캡슐','apple','사과 팡팡 하러 가기','빨간 캡슐이 굴러와 흔들리다가 열리고, 웃는 사과가 튀어나온다.'),('yellow','노란 캡슐','rune','잿빛의 숲 하러 가기','노란 캡슐이 굴러와 흔들리다가 열리고, 검사가 나와 칼을 휘두른다.'),('blue','파란 캡슐','car','3D 쇼룸 보러 가기','파란 캡슐이 굴러와 흔들리다가 열리고, 자동차가 한 바퀴 돌며 전조등을 켠다.')]
def town_map():
    """그림 한 장을 조각으로 나눠 조각마다 다른 저장소로 보낸다. README에서는 이미지맵을 쓸 수 없어서다.
    휴대폰에서는 글자가 너무 작아지므로 번호를 붙인 그림과 번호 목록을 보여 준다."""
    m=json.load(open('assets/town/map/cuts.json'));w=m['w'];o='<p id="map">'
    for r,C in enumerate(m['cuts']):
        acc=0
        for c,(k,a,b) in enumerate(C):
            e=int(b/w*1e5)/1e3 if b<w else 100.;p=e-acc;acc=e;k='hanbatang' if k=='balloon' else k
            o+=f'<a href="{URL[k]}" title="{NAME[k]}"><picture><source media="{PH}" srcset="{U}blank.svg" width="0" height="0"><source media="(prefers-color-scheme: dark)" srcset="{A}map/night-{r}-{c}.webp"><img src="{A}map/day-{r}-{c}.webp" width="{p:.3f}%" align="top" alt="{NAME[k]}"></picture></a>'
    o+=f'<picture><source media="(min-width: 768px)" srcset="{U}blank.svg" width="0" height="0"><source media="(prefers-color-scheme: dark)" srcset="{A}map-night.webp"><img src="{A}map-day.webp" width="100%" alt="건물마다 번호를 붙인 동네 지도"></picture></p>\n\n'
    keep=lambda n:re.sub(r'(?<=[가-힣])(?=[가-힣])','\u2060',n).replace(' ','&nbsp;')            # 이름이 줄 끝에서 쪼개지지 않게 한다
    return o+'&emsp; '.join(f'**{i+1}**&nbsp;[{keep(NAME[k])}]({URL[k]})' for i,k in enumerate('autolabel hanbatang pocket claude codex portfolio sorcerer rune workroom blog coloring car apple pang pyxis'.split()))+'\n<br><br>\n'
def capsules():
    o=f"""{art('machine','','47%',extra='align="right" ',only='wide').replace('alt=""','alt="빨강, 노랑, 파랑 캡슐이 가득한 뽑기 기계. 손잡이가 돌면 캡슐이 하나 굴러 나온다."')}{art('machine','빨강, 노랑, 파랑 캡슐이 가득한 뽑기 기계','380','100%',only='phone')}

"""
    for k,n,r,play,alt in CAP:
        w,m,p=(float(view(x)[0]) for x in ('cap-'+k,f'cap-{k}-m','play-'+k))
        o+=f"""<details name="capsule">
<summary><picture><source media="{MID}" srcset="{U}cap-{k}-m.svg" width="{round(m)}"><img src="{U}cap-{k}.svg" width="{pc(w)}" alt="{n} 열기" align="absmiddle"></picture></summary>
<br>
<a href="{URL[r]}" title="{NAME[r]} 열기">{art('cap-'+k,alt,'47%','100%')}</a><br><a href="{URL[r]}"><img src="{U}play-{k}.svg" width="{round(p)}" alt="{play}"></a>
</details>

"""
    return o+'<br clear="both">\n'
o=[]
def nav():
    o=''
    for k,a,u in (('portfolio','포트폴리오',L+'portfolio/'),('house','집 짓고 가기','#user-content-street'),('farm','커밋 농장','#user-content-farm'),('mail','메일',MAIL)):
        one=k=='portfolio';o+=f'<a href="{u}"><picture><source media="{PH}" srcset="{U}nav-{k}-m.svg" width="{"100%" if one else "33.333%"}"><source media="{MID}" srcset="{U}nav-{k}-m.svg" width="{380 if one else 126}"><img src="{U}nav-{k}.svg" width="{pc(float(view("nav-"+k)[0]))}" alt="{a}"></picture></a>'
    return o
o.append(f"""<h3>{art('title-wide','나의 놀이터','100%','100%',small='title-tall')}</h3>

<p align="center">{words('who','유승원. AI 도구랑 웹 제품, 브라우저 게임을 만들어요.',L+'portfolio/')}</p>

<a href="#user-content-map" title="지도 펼치기">{art('town','공개 저장소 열다섯 개를 건물로 지은 복셀 동네. 장난감 기차가 바깥 철길을 돌고, 회로 기판 공장과 방망이를 든 도깨비, 커다란 모니터, 사과나무, 자동차 전시장이 움직이고, 초록 망토를 두른 마법사가 지팡이를 내리치면 마법진이 퍼진다. 하늘에는 열기구가 떠 있다. 누르면 건물마다 이름을 붙인 지도가 펼쳐진다.','100%','100%')}</a>

<p align="center">{nav()}</p>

{words('intro','나의 저장소. 공개해 둔 열다섯 개를 여기 모아 놨어요. 지도를 펼쳐서 아무 데나 들어가 보세요. 다크 모드에서는 밤이 되고 불꽃이 터져요.',ME)}
""")
o.append(fold('map','지도 펼치기','가고 싶은 곳을 누르면 바로 열려요.',town_map(),'play'))
o.append(fold('find','숨은 그림 찾기','강아지, 풍선, 오리, 여우, 숫자 10',pair('seek-day','seek-night','찾을 것 다섯 가지. 강아지, 빨간 풍선, 고무 오리, 여우, 숫자 10을 가까이에서 본 그림','-m')+'\n<br><br>\n'+fold('answer','정답 보기','정말 못 찾겠으면 누르세요.',pair('find-day','find-night','강아지, 빨간 풍선, 고무 오리, 여우, 숫자 10의 자리를 표시한 정답 그림','-m')),'play'))
o.append(fold('switch','낮밤 바꾸기','건물이 하나씩 차례로 바뀌어요.',pair('switch-night','switch-day','건물마다 차례로 시간이 바뀌어 지금 테마와 반대되는 시간이 되는 동네',avif=True),'play'))
o.append(head('six','자랑 좀 할게요',ME+'?tab=repositories','six')+'\n')
for k,(key,name,url,alt,text,links) in enumerate(MAIN):
    side='right' if k%2==0 else 'left';bricks=''.join(brick(f'btn-{key}-{j}',a,b) for j,(a,b) in enumerate(links));wide=key=='hanbatang'
    gap=''.join(f'<picture><source media="{BIG} and {TAB}" srcset="{U}blank.svg" width="{v}" height="1"><img src="{U}blank.svg" width="0" height="0" alt=""></picture>' for v in ('47%','20')) if side=='left' else ''      # 이 폭에서는 글이 그림보다 길어 버튼이 그림 밑으로 떨어지므로 그림 폭과 여백만큼 밀어 준다
    tail=f'<picture><source media="{MID}" srcset="{U}blank.svg" width="0" height="0"><img src="{U}blank.svg" width="1" height="40" alt=""></picture>'      # PC에서는 다음 그림이 위로 솟아 유난히 가까운 두 곳을 조금 더 띄운다
    big=art('pano',PANO,'100%',only='wide') if wide else art(key,alt,'47%',extra=f'align="{side}" ',only='wide')
    o.append(f"""<a href="{url}" title="{name} 열기">{big}</a><a href="{url}" title="{name} 열기">{art(key,alt,'380','100%',only='phone')}</a>{words('main-'+key,name+'. '+plain(text),url,'100%' if wide else '47%',mid='380' if wide else '47%')}<br>{gap}{bricks}

<br clear="both">{tail if key in ('pocket','codex') else ''}<br>
""")
o.append(head('nine','이것도 만들었어요',ME+'?tab=repositories','nine')+'\n\n<p align="center">'+''.join(
    ''.join(f'<a href="{u}" title="{n}">{art(k,n+". "+d,"25%","50%",tab=True)}</a>' for k,n,u,d,r in MORE[i:i+4])+''.join(words('more-'+k,n+'. '+d,u,'25%',mobile='hide') for k,n,u,d,r in MORE[i:i+4]) for i in (0,4))+'</p>\n')
o.append(head('capsule','캡슐 뽑기',ME,'capsule')+'\n\n'+capsules())
o.append(head('farm','커밋 농장',ME,'farm')+'\n\n'+svg('farm','최근 1년 공개 기여를 심은 농장. 위에는 최근 1년의 숫자가 있고, 아래 밭에는 최근 28주 동안 날마다 기여한 만큼 작물이 자라 있다.',ME+'?tab=overview','GitHub 활동 보기')+'\n')
o.append(head('street','집 짓고 가세요',ME,'street')+'\n\n'+''.join(
    words(f'house-{k}',n+' 짓기',issue(n),'16.666%',tab=126,mid='16.666%',phone='33.333%',title=n+' 짓기',big=True) for k,n in HOUSES)+'\n\n'+svg('street','프로필에 놀러 온 사람들의 집이 늘어선 거리.',G+'Seung-Won-Yu/issues?q=is%3Aissue','지금까지 온 입주 신청 보기')+'\n')
o.append(head('how','어떻게 만들었냐면',G+'Seung-Won-Yu/tree/main/town/render','how')+'\n\n'+words('how','파이썬으로 블록을 쌓고, 직접 짠 경로 추적 렌더러로 빛을 계산하고, 투명한 그림 한 장으로 묶었어요. 농장과 거리는 GitHub Actions가 다시 그려요.',G+'Seung-Won-Yu/tree/main/town/render')+'\n')
body=f"""
안녕하세요, 유승원이에요. {INTRO} [포트폴리오]({URL['portfolio']})에는 뭐가 문제였고 왜 그렇게 고쳤는지 하나씩 적어 놨어요.

#### 자랑 좀 할게요

"""+'\n'.join(f"- **[{n}]({u})** {plain(t)} ({', '.join(f'[{a}]({b})' for a,b in ls)})" for _,n,u,_,t,ls in MAIN)+"""

#### 이것도 만들었어요

"""+'\n'.join(f'- **[{n}]({u})** {d}'+(f' ([코드]({G}{r}))' if not u.startswith(G) else '') for k,n,u,d,r in MORE)+f"""

#### 캡슐 뽑기

고르기 귀찮으면 뽑으세요. 셋 다 설치 없이 바로 놀 수 있어요. 빨간 캡슐은 [사과 팡팡]({URL['apple']}), 노란 캡슐은 [잿빛의 숲]({URL['rune']}), 파란 캡슐은 [3D 쇼룸]({URL['car']})이에요.

#### 커밋 농장

큰 숫자는 최근 1년 동안의 공개 기여예요. 밭에는 최근 28주를 하루에 한 칸씩 심었고, 많이 한 날일수록 크게 자라요. 하루에 한 번 새로 그려요. 정확한 숫자는 [GitHub 활동]({ME}?tab=overview)에 있어요.

#### 집 짓고 가세요

마음에 드는 집을 누르면 신청 글이 열려요. 그대로 제출하면 잠시 뒤 아이디를 달고 거리에 집이 생겨요.

{', '.join(f'[{n}]({issue(n)})' for _,n in HOUSES)}

- 다시 고르면 집이 바뀌고, [이사 나가기]({issue('이사 나가기')})를 제출하면 거리에서 지워져요.
- GitHub 아이디, 고른 집, 입주한 날짜만 저장해요. 거리에서 지운 뒤에도 신청 글과 저장소의 변경 기록에는 남아요.

#### 어떻게 만들었냐면

여기 있는 블록 그림은 전부 제가 짠 렌더러로 그렸어요. 프로필에는 자바스크립트도 CSS도 못 쓰거든요.

- **쌓기** 파이썬으로 작은 정육면체를 쌓았어요. 한 채가 가로세로 40칸이에요.
- **빛** 라이브러리 없이 WebGL2로 경로 추적 렌더러를 직접 짰어요. 밤에는 달, 창문, 가로등, 불꽃이 조명이에요.
- **움직임** 그림 72장에서 96장을 이어서 움직여요. 배경은 투명하게 빼서 AVIF 한 장으로 묶었어요. 휴대폰에는 작은 그림을 따로 보내고, 움직임을 줄이도록 설정한 기기에는 멈춘 그림을 보여 줘요.
- **누르는 지도** 그림 한 장을 조각내서 조각마다 다른 저장소로 연결했어요.
- **캡슐** 접었다 펼치는 GitHub 기능 안에 한 번만 재생되는 그림을 넣었어요.
- **글자** Paperlogy 글꼴을 윤곽선으로 바꿔 846px 격자 위에 놓았어요.
- **농장과 거리** GitHub Actions가 기여 기록과 입주 신청을 읽고 SVG를 새로 그려요.

[렌더러와 모델 코드]({G}Seung-Won-Yu/tree/main/town/render), [농장과 거리 코드]({G}Seung-Won-Yu/blob/main/scripts/update_town.py)
"""
o.append(fold('read','글로 읽기','그림 빼고 글자만 모았어요.',body))
open('README.md','w').write('\n'.join(o))
print(len('\n'.join(o)))
