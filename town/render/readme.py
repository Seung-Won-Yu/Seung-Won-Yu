"""README.md를 만든다. 저장소 맨 위 폴더에서 python3 town/render/readme.py. 그림 태그가 길어 손으로 쓰지 않는다."""
import re
from urllib.parse import quote
RAW='https://raw.githubusercontent.com/Seung-Won-Yu/Seung-Won-Yu/'
A=RAW+'main/assets/town/';U=RAW+'main/assets/ui/';S=RAW+'profile-stats/assets/activity/'
G='https://github.com/Seung-Won-Yu/';L='https://seung-won-yu.github.io/';ME='https://github.com/Seung-Won-Yu'
WIDE='(min-width: 1200px)';TAB='(max-width: 1199px)';PH='(max-width: 767px)'
def plain(t): return re.sub(r'\s+',' ',re.sub(r'</?sub>|[*][*]','',t)).strip()
def pc(w): return f'{w/8.46:.3f}%'                                   # 846px 격자에서의 폭
def view(px): return re.search(r'viewBox="0 0 ([\d.]+) (\d+)"',open('assets/ui/'+px+'.svg').read()).groups()
def art(name,alt,width,phone=None,tab=False,extra='',small='-s',only=None):
    """움직이는 그림. GitHub은 테마를 직접 고른 사람에게 'prefers-color-scheme: dark' 조건을 통째로 켜고 끈다.
    다른 조건과 묶은 줄에는 빈칸 없이 적어 그 처리에서 빠지게 한다. only는 그 화면에서만 보이게 한다."""
    d,n=A+name+'-day',A+name+'-night';q=[]
    hide=lambda m:f'<source media="{m}" srcset="{U}blank.svg" width="0" height="0">'
    if only=='wide': q.append(hide(TAB))
    if only=='phone': q.append(hide(WIDE))
    if small!='-s': q+=[f'<source media="{PH} and (prefers-reduced-motion: reduce) and (prefers-color-scheme:dark)" srcset="{A}{small}-night.webp" width="100%">',f'<source media="{PH} and (prefers-reduced-motion: reduce)" srcset="{A}{small}-day.webp" width="100%">']
    q+=[f'<source media="(prefers-reduced-motion: reduce) and (prefers-color-scheme:dark)" srcset="{n}.webp">',f'<source media="(prefers-reduced-motion: reduce)" srcset="{d}.webp">'] if only!='phone' else [
        f'<source media="{PH} and (prefers-reduced-motion: reduce) and (prefers-color-scheme:dark)" srcset="{n}.webp" width="{phone}">',f'<source media="{PH} and (prefers-reduced-motion: reduce)" srcset="{d}.webp" width="{phone}">',
        f'<source media="(prefers-reduced-motion: reduce) and (prefers-color-scheme:dark)" srcset="{n}.webp">',f'<source media="(prefers-reduced-motion: reduce)" srcset="{d}.webp">']
    if tab: q+=[f'<source type="image/avif" media="(min-width: 768px) and {TAB} and (prefers-color-scheme:dark)" srcset="{n}-s.avif">',f'<source type="image/avif" media="(min-width: 768px) and {TAB}" srcset="{d}-s.avif">']      # 태블릿에는 이름표가 들어간 그림을 쓴다
    if phone and small is not None:
        q+=[f'<source type="image/avif" media="{PH} and (prefers-color-scheme:dark)" srcset="{A}{name if small=="-s" else small}-night{"-s" if small=="-s" else ""}.avif" width="{phone}">']
    q+=[f'<source type="image/avif" media="(prefers-color-scheme: dark)" srcset="{n}.avif">',f'<source media="(prefers-color-scheme: dark)" srcset="{n}.webp">']
    if phone and small is not None:
        q+=[f'<source type="image/avif" media="{PH}" srcset="{A}{name if small=="-s" else small}-day{"-s" if small=="-s" else ""}.avif" width="{phone}">']
    q+=[f'<source type="image/avif" srcset="{d}.avif">',f'<img {extra}src="{d}.webp" width="{width}" alt="{alt}">']
    return '<picture>'+''.join(q)+'</picture>'
def words(name,alt,to,width='100%',tab=380,phone='100%',base=U,mobile=True,title=''):
    """글자 그림. 바탕과 색이 어긋나면 읽을 수 없으므로 기기 설정이 아니라 GitHub 테마를 따라야 한다.
    GitHub은 주소가 #gh-dark-mode-only 로 끝나는 링크를 어두운 테마에서만 보여 준다. 그래서 낮 그림과 밤 그림을 각각 링크로 감싼다."""
    o=''
    for t,g in (('day','light'),('night','dark')):
        if mobile=='hide': q=f'<source media="{TAB}" srcset="{U}blank.svg" width="0" height="0">'
        else: q=f'<source media="{PH}" srcset="{base}{name}-m-{t}.svg" width="{phone}"><source media="{TAB}" srcset="{base}{name}-m-{t}.svg" width="{tab}">'
        o+=f'<a href="{to}#gh-{g}-mode-only"{f" title={chr(34)}{title}{chr(34)}" if title else ""}><picture>{q}<img src="{base}{name}-{t}.svg" width="{width}" alt="{alt}"></picture></a>'
    return o
def brick(name,alt,to):
    """벽돌 버튼은 바탕색을 스스로 가져 테마와 상관없이 한 장이면 된다."""
    w,m=float(view(name)[0]),float(view(name+'-m')[0])
    return f'<a href="{to}"><picture><source media="{PH}" srcset="{U}{name}-m.svg" width="{m/3.2:.3f}%"><source media="{TAB}" srcset="{U}{name}-m.svg" width="{round(m)}"><img src="{U}{name}.svg" width="{pc(w)}" alt="{alt}"></picture></a>'
def head(key,alt,to,anchor): return f'<h3 id="{anchor}">{words("head-"+key,alt,to)}</h3>'
def fold(key,label,hint,body):
    n=lambda k,a,x='':f'<picture>{x}<img src="{U}{k}.svg" alt="{a}" align="absmiddle"></picture>'
    return f'<details>\n<summary>{n("fold-"+key,label)}{n("hint-"+key+"-day",hint,f"""<source media="(prefers-color-scheme: dark)" srcset="{U}hint-{key}-night.svg">""")}</summary>\n<br>\n{body}\n</details>\n'
def swap(light,dark,alt): return f'<picture><source media="(prefers-color-scheme: dark)" srcset="{A}{dark}.webp"><img src="{A}{light}.webp" width="100%" alt="{alt}"></picture>'
def svg(name,alt,to):
    one=lambda t:f'<a href="{to}#gh-{t}-mode-only"><picture><source media="{PH}" srcset="{S}{name}-mobile-{t}.svg" width="100%"><source media="{TAB}" srcset="{S}{name}-mobile-{t}.svg" width="420"><img width="100%" src="{S}{name}-{t}.svg" alt="{alt}"></picture></a>'
    return one('light')+one('dark')
MAIN=[
 ('autolabel','AutoLabel',L+'autolabel/','회로 기판 위를 스캐너가 오가며 부품에 색 상자를 씌우는 건물',
  '''모델이 초안을 그리면 사람은 헷갈리는 것만 봅니다. 승인한 데이터는 그 일만 하는 전용 모델을 학습하는 데 씁니다. 전부 내 컴퓨터 안에서 돌아갑니다.

**회로 기판 결함 탐지 점수가 0에서 0.963까지 올랐습니다.** 42장을 승인했을 때 0.571, 300장에서 0.963입니다.

<sub>mAP50 기준. 따로 떼어 둔 평가 데이터로 M4 Pro 한 대에서 직접 쟀습니다.</sub>''',
  [('제품 소개',L+'autolabel/'),('측정 방법',G+'autolabel#얼마나-잘-되나'),('소스',G+'autolabel')]),
 ('rift','RIFT',L+'woodland-survivors/','빨간 모자를 쓴 대원이 항구에서 총을 쏘고, 크레인이 컨테이너를 옮기고, 물 위에 고무 오리가 떠 있는 건물',
  '''해안에서 주운 장비로 버티고, 철도와 항구의 보스를 뚫는 웹 서바이버입니다. 설치 없이 누르면 바로 시작합니다.

**대원은 마르코와 피오 둘, 전장은 해안, 철도, 항구 셋.** 무기를 진화시키고 합치면서 나만의 조합을 만듭니다.''',
  [('지금 플레이',L+'woodland-survivors/'),('소스',G+'woodland-survivors')]),
 ('pocket','PocketDesk OS',L+'pocket-desk-os/','커다란 모니터와 키보드, 그 앞에 선 사람이 있는 건물',
  '''브라우저 탭 하나에서 데스크톱이 켜집니다. 창을 옮기고, 파일을 정리하고, 앱을 실행합니다. 새로고침해도 창 위치와 파일이 그대로 남습니다.

**앱 17개. 검사는 아홉 단계이고, 하나라도 실패하면 멈춥니다.**''',
  [('데스크톱 켜기',L+'pocket-desk-os/'),('검사 목록',G+'pocket-desk-os#품질-확인'),('소스',G+'pocket-desk-os')]),
 ('claude','Claude Agent Kit',L+'claude-agent-kit/','분홍 바닥에 글자 일 모양 조형물이 서 있고 파랗고 빨간 구슬이 도는 건물',
  '''제가 매일 쓰는 Claude Code 설정입니다. 요청을 읽고 담당 스킬과 에이전트를 고르며, 위험한 명령은 실행 전에 막습니다.

**요청 28개 중 28개.** 담당 스킬, 에이전트, 허용 범위, 확인 여부까지 모두 기대와 같았습니다.''',
  [('구경하기',L+'claude-agent-kit/'),('소스',G+'claude-agent-kit')]),
 ('codex','Codex Agent Kit',L+'codex-agent-kit/','주황 바닥 위 기계가 작업 티켓을 뽑아 내는 건물',
  '''같은 고민을 Codex에서 푼 설정입니다. 스킬 122개 가운데 지금 할 일에 맞는 하나를 고릅니다.

**요청 105개에서 담당 스킬을 모두 맞혔습니다.** 권한이나 안전을 잘못 판단한 경우는 없었습니다.''',
  [('작업 티켓 뽑기',L+'codex-agent-kit/'),('소스',G+'codex-agent-kit')]),
 ('portfolio','포트폴리오',L+'portfolio/','펼친 책 위에서 큰 연필이 그림을 그리는 건물',
  '''무엇이 문제였고 왜 그렇게 고쳤는지, 사례마다 따로 적었습니다.

**관리자 홈 응답 시간을 600ms에서 217ms로 줄인 이야기**부터 보세요.

<sub>로컬 환경에서 잰 값입니다.</sub>''',
  [('포트폴리오',L+'portfolio/'),('217ms 이야기',L+'portfolio/cases/education/')]),
]
MORE=[
 ('rune','Rune Drift',L+'rune-drift-survivors/','한 판 5분, 숲의 보스에 도전하는 2D 서바이버','rune-drift-survivors'),
 ('workroom','Workroom Portal',G+'workroom-portal-public','AI 에이전트의 결과를 개인 작업공간에서 팀 공유로 넘기는 포털','workroom-portal-public'),
 ('blog','하루의 생활연구소',L+'blog-writing/','글감 수집부터 휴대폰 화면 검수까지 이어지는 블로그 작업 도구','blog-writing'),
 ('coloring','오늘의 색칠',L+'today-coloring/','도안 40개를 담은 색칠 놀이','today-coloring'),
 ('cart','CartOCR',L+'cart-ocr/','장바구니 화면을 구매신청서로 바꾸는 도구','cart-ocr'),
 ('car','3D 쇼룸',L+'car-3d-showroom/','자동차를 돌려 보는 전시장','car-3d-showroom'),
 ('apple','사과 팡팡',L+'apple-burst/','합이 10이 되도록 사과를 묶는 퍼즐','apple-burst'),
 ('pang','Ani Pang Party',G+'pangpang-anipang','동물 블록을 맞추는 게임','pangpang-anipang'),
 ('pyxis','Pyxis',G+'crawl','기업 정보를 모으고 찾아보는 도구','crawl'),
]
HOUSES=[('blue','파란 집'),('orange','주황 이층집'),('green','초록 온실'),('yellow','노란 텐트'),('pink','분홍 탑'),('white','하얀 이글루')]
issue=lambda t:G+'Seung-Won-Yu/issues/new?title='+quote('입주 신청: '+t)+'&body='+quote('이대로 제출하면 됩니다. 제목은 바꾸지 말아 주세요.')
MAIL='mailto:a98857283@gmail.com'
INTRO='AI 도구와 웹 제품, 브라우저 게임을 만듭니다. 이곳은 공개 저장소 열다섯 개를 건물로 지은 제 놀이터입니다. 낮에는 연을 날리고, 밤에는 불꽃놀이를 합니다.'
o=[]
o.append(f"""<h3>{art('title-wide','저장소로 지은 동네','100%','100%',small='title-tall')}</h3>

<a href="{L}portfolio/" title="유승원 포트폴리오로 가기">{art('town','공개 저장소 열다섯 개를 건물로 지은 복셀 동네. 장난감 기차가 바깥 철길을 돌고, 회로 기판 공장과 항구, 커다란 모니터, 사과나무, 자동차 전시장이 움직인다. 하늘에는 열기구가 떠 있다.','100%','100%')}</a>

{words('intro','안녕하세요, 유승원입니다. '+INTRO,L+'portfolio/')}

"""+''.join(f'<a href="{u}"><picture><source media="{PH}" srcset="{U}nav-{k}-m.svg" width="50%"><img src="{U}nav-{k}.svg" width="25%" alt="{a}"></picture></a>' for k,a,u in (('portfolio','포트폴리오',L+'portfolio/'),('house','내 집 짓기','#user-content-street'),('farm','커밋 농장','#user-content-farm'),('mail','이메일',MAIL)))+'\n')
o.append(fold('find','숨은 그림 찾기','강아지, 풍선, 오리, 여우, 고양이가 숨어 있습니다.',swap('find-day','find-night','강아지, 빨간 풍선, 고무 오리, 여우, 잠든 고양이의 자리를 표시한 정답 그림')))
o.append(fold('switch','낮과 밤 바꾸기','같은 동네의 반대 시간을 봅니다.',swap('switch-night','switch-day','지금 테마와 반대되는 시간의 동네 모습')))
o.append(head('six','먼저 들를 여섯 채',ME+'?tab=repositories','six')+'\n')
for k,(key,name,url,alt,text,links) in enumerate(MAIN):
    side='right' if k%2==0 else 'left'
    o.append(f"""<a href="{url}" title="{name} 열기">{art(key,alt,'47%',extra=f'align="{side}" ',only='wide')}</a><a href="{url}">{art(key,'','380','100%',only='phone')}</a>{words('main-'+key,name+'. '+plain(text),url,'47%')}<br>{''.join(brick(f'btn-{key}-{j}',a,b) for j,(a,b) in enumerate(links))}

<br clear="both"><br>
""")
o.append(head('nine','골목 안쪽 아홉 채',ME+'?tab=repositories','nine')+'\n\n<p align="center">'+''.join(
    ''.join(f'<a href="{u}" title="{n}">{art(k,n+". "+d,"33.333%","50%",tab=True)}</a>' for k,n,u,d,r in MORE[i:i+3])+''.join(words('more-'+k,'',u,'33.333%',mobile='hide') for k,n,u,d,r in MORE[i:i+3]) for i in (0,3,6))+'</p>\n')
o.append(head('farm','커밋 농장',ME+'?tab=overview','farm')+'\n\n'+svg('farm','최근 1년 공개 기여를 네 개의 밭에 심은 그림. 날마다 기여한 만큼 작물이 자라 있다.',ME+'?tab=overview')+'\n')
o.append(head('street','입주민 거리',G+'Seung-Won-Yu/issues?q=is%3Aissue','street')+'\n\n'+''.join(
    f'<a href="{issue(n)}" title="{n} 짓기"><picture><source media="{PH} and (prefers-color-scheme:dark)" srcset="{U}house-{k}-m-night.svg" width="33.333%"><source media="(prefers-color-scheme: dark)" srcset="{U}house-{k}-night.svg"><source media="{PH}" srcset="{U}house-{k}-m-day.svg" width="33.333%"><img src="{U}house-{k}-day.svg" width="16.666%" alt="{n} 짓기"></picture></a>' for k,n in HOUSES)+'\n\n'+svg('street','프로필에 놀러 온 사람들의 집이 늘어선 거리.',G+'Seung-Won-Yu/issues?q=is%3Aissue')+'\n')
o.append(head('how','동네를 지은 방법',G+'Seung-Won-Yu/tree/main/town/render','how')+'\n\n'+words('how','건물은 파이썬으로 쌓고, 빛은 직접 쓴 경로 추적 렌더러로 계산하고, 움직임은 투명한 그림 한 장으로 묶었다. 농장과 거리는 GitHub Actions가 다시 그린다.',G+'Seung-Won-Yu/tree/main/town/render')+'\n')
body=f"""
안녕하세요, 유승원입니다. {INTRO}

**먼저 들를 여섯 채**

"""+'\n'.join(f"- **[{n}]({u})** {plain(t)} ({', '.join(f'[{a}]({b})' for a,b in ls)})" for _,n,u,_,t,ls in MAIN)+"""

**골목 안쪽 아홉 채**

"""+'\n'.join(f'- **[{n}]({u})** {d}'+(f' ([소스]({G}{r}))' if u.startswith(L) else '') for k,n,u,d,r in MORE)+f"""

**입주민 거리**

집을 누르고 그대로 제출하면 잠시 뒤 거리에 아이디와 함께 세워집니다. GitHub 아이디와 고른 집만 저장합니다. 다시 고르면 집이 바뀌고, [이사 나가기]({issue('이사 나가기')})를 제출하면 지워집니다.

**동네를 지은 방법**

- **건물** 파이썬으로 작은 정육면체를 쌓았습니다. 한 채가 가로세로 40칸입니다.
- **빛** 라이브러리 없이 WebGL2로 경로 추적 렌더러를 직접 썼습니다. 낮은 해와 하늘, 밤은 달과 창문, 가로등, 불꽃에서 나오는 빛으로 계산합니다.
- **움직임** 한 바퀴를 72장에서 90장으로 그려 배경이 투명한 AVIF로 묶었습니다. 휴대폰에는 작은 그림을 따로 보내고, 움직임을 줄이도록 설정한 기기에는 멈춘 그림을 보여 줍니다.
- **글자** Paperlogy 글꼴을 윤곽선으로 바꿔 846px 격자 위에 놓았습니다.
- **농장과 거리** GitHub Actions가 기여 기록과 입주 신청을 읽어 SVG를 새로 그립니다.

[렌더러와 모델 코드]({G}Seung-Won-Yu/tree/main/town/render), [농장과 거리 코드]({G}Seung-Won-Yu/blob/main/scripts/update_town.py)
"""
o.append(fold('read','글로 읽기','이 페이지의 모든 내용을 글자로 펼칩니다.',body))
open('README.md','w').write('\n'.join(o))
print(len('\n'.join(o)))
