"""커밋 농장과 입주민 거리를 다시 그린다. 표준 라이브러리와 gh만 쓴다.

매일 한 번, 그리고 누군가 입주 신청 이슈를 열 때 GitHub Actions가 실행한다.
그림은 main이 아니라 profile-stats 브랜치에 저장한다. main에서는 신청이 있을 때
README의 거리 그림 주소만 바꾼다. 이유는 point()에 적었다.

이슈에서 읽는 값은 신청자 아이디와 집 종류 두 가지뿐이다. 집 종류는 아래 목록에
있어야 하고, 이슈 본문은 읽지 않는다. 아이디는 형식을 확인한 뒤에만 쓴다.
목록에 없는 집을 적은 신청에는 고를 수 있는 집을 알려 주고 닫는다.
"""
import argparse, base64, json, math, os, re, subprocess, sys, tempfile
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote
from xml.sax.saxutils import escape
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
SPRITES = ROOT / 'town' / 'sprites'
OUTPUT = ROOT / 'assets' / 'activity'
OWNER = 'Seung-Won-Yu'
REPOSITORY = OWNER + '/' + OWNER
BRANCH = 'profile-stats'
STATE = 'assets/activity/residents.json'
PREFIX = '입주 신청: '
ASKED = re.compile(r'\s*입주\s*신청(?:\s*[:\uff1a]\s*|\s+|$)(.*?)\s*', re.S)     # 콜론을 빼먹거나 전각으로 적어도 받는다
WRONG = '?'                               # 목록에 없는 집을 적은 신청
LEAVE = '이사 나가기'
HOUSES = {'파란 집': 'blue', '주황 이층집': 'orange', '초록 온실': 'green',
          '노란 텐트': 'yellow', '분홍 탑': 'pink', '하얀 이글루': 'white'}
LOGIN = re.compile(r'[A-Za-z0-9][A-Za-z0-9-]{0,38}')
LOTS, BATCH, KEEP = 16, 50, 5000
FIRST = {'login': OWNER, 'house': 'blue', 'since': '2026-12-23'}
STREET = re.compile(r'(raw\.githubusercontent\.com/' + REPOSITORY + r'/)(?:' + BRANCH + r'|[0-9a-f]{40})(?=/assets/activity/street-)')
HIDDEN = ROOT / 'town' / 'hidden.txt'   # 거리에서 뺄 아이디. 한 줄에 하나씩
SIN, COS, R2 = math.sin(math.radians(37)), math.cos(math.radians(37)), math.sqrt(2)
WEEKS = 28
QUERY = '''query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) { login contributionsCollection(from: $from, to: $to) {
    contributionCalendar { totalContributions weeks { contributionDays { date contributionCount contributionLevel } } } } }
}'''
LEVELS = {'NONE': 0, 'FIRST_QUARTILE': 1, 'SECOND_QUARTILE': 2, 'THIRD_QUARTILE': 3, 'FOURTH_QUARTILE': 4}


def command(args, *, env=None, input=None):
    done = subprocess.run(args, cwd=ROOT, env=env, input=input, text=True, capture_output=True)
    if done.returncode:
        raise RuntimeError(f'{args[0]} {args[1] if len(args) > 1 else ""} failed: {done.stderr.strip()[:400]}')
    return done.stdout.strip()


# ── 기여 기록 ─────────────────────────────────────────────────────────

def fetch_calendar():
    now = datetime.now(timezone.utc).replace(microsecond=0)
    variables = {'login': OWNER, 'from': (now - timedelta(days=365)).isoformat(), 'to': now.isoformat()}
    reply = json.loads(command(['gh', 'api', 'graphql', '--input', '-'],
                               input=json.dumps({'query': QUERY, 'variables': variables})))
    if reply.get('errors'):
        raise RuntimeError('기여 기록을 읽지 못했습니다')
    calendar = reply['data']['user']['contributionsCollection']['contributionCalendar']
    days = [(d['date'], int(d['contributionCount']), LEVELS[d['contributionLevel']])
            for w in calendar['weeks'] for d in w['contributionDays']]
    if not days:
        raise RuntimeError('기여 기록이 비어 있습니다')
    return {'total': int(calendar['totalContributions']), 'days': days}


def summarize(calendar):
    days = calendar['days']
    best = max(days, key=lambda d: d[1])
    run = longest = 0
    for _, count, _ in days:
        run = run + 1 if count else 0
        longest = max(longest, run)
    return {'total': calendar['total'], 'best_date': best[0], 'best': best[1],
            'active': sum(1 for d in days if d[1]), 'streak': longest, 'as_of': days[-1][0]}


# ── 입주민 ────────────────────────────────────────────────────────────

def parse(issue):
    """이슈 하나에서 (아이디, 집)을 꺼낸다. 입주 신청이 아니면 None. 집 자리는 이사 나가면 None, 목록에 없으면 WRONG이다."""
    title, user = issue.get('title'), issue.get('user') or {}
    login = user.get('login')
    if issue.get('pull_request') or user.get('type') != 'User' or not isinstance(title, str) or not isinstance(login, str):
        return None
    asked = ASKED.fullmatch(title)
    if not asked or not LOGIN.fullmatch(login) or login.casefold() == 'ghost':       # ghost는 지워진 계정이다
        return None
    wish = ''.join(asked[1].split())                                                 # 띄어쓰기 차이는 봐준다
    if wish == ''.join(LEAVE.split()):
        return login, None
    return login, next((key for name, key in HOUSES.items() if ''.join(name.split()) == wish), WRONG)


def move_in(residents, applicants, today):
    """한 사람에 집 한 채. 다시 신청하면 집이 바뀌고 맨 뒤로 간다. 그래야 바뀐 집이 거리에 바로 보인다."""
    residents = [dict(r) for r in residents]
    for login, house in applicants:
        known = next((r for r in residents if r['login'].casefold() == login.casefold()), None)
        if house == WRONG or (known is residents[0] and not house):
            continue
        if known is residents[0]:
            known['house'] = house
            continue
        if known:
            residents.remove(known)
        if house:
            residents.append({'login': login, 'house': house, 'since': known['since'] if known else today})
    return residents[:1] + residents[1:][-KEEP:]


def valid_state(rows):
    """저장된 목록을 다시 검사한다. 집주인은 언제나 맨 앞에 한 번만 있다. 없어진 집에 살던 사람은 기본 집으로 옮긴다."""
    good = []
    for r in rows if isinstance(rows, list) else []:
        try:
            if LOGIN.fullmatch(r['login']):
                house = r['house'] if r['house'] in HOUSES.values() else FIRST['house']
                good.append({'login': r['login'], 'house': house, 'since': str(date.fromisoformat(r['since']))})
        except (KeyError, TypeError, ValueError):
            continue
    owner = next((r for r in good if r['login'].casefold() == OWNER.casefold()), dict(FIRST))
    return [owner] + [r for r in good if r['login'].casefold() != OWNER.casefold()]


def hidden():
    rows = HIDDEN.read_text(encoding='utf-8').splitlines() if HIDDEN.exists() else []
    return {r.strip().casefold() for r in rows if r.strip() and not r.startswith('#')}


def load_residents(git):
    """주민 목록과, 그 목록을 읽은 커밋. 저장할 때 이 커밋 위에 쌓아야 그사이에 저장된 주민을 덮어쓰지 않는다."""
    if not command(git + ['ls-remote', '--heads', 'origin', 'refs/heads/' + BRANCH]):
        return valid_state([]), None
    command(git + ['fetch', '--no-tags', '--depth=1', 'origin', 'refs/heads/' + BRANCH])
    parent = command(['git', 'rev-parse', 'FETCH_HEAD'])
    if not command(['git', 'ls-tree', '--name-only', parent, STATE]):
        return valid_state([]), parent
    return valid_state(json.loads(command(['git', 'show', parent + ':' + STATE]))), parent


def pages(text):
    """gh api --paginate는 버전에 따라 배열을 이어 붙여 내보낸다. 어느 쪽이든 한 목록으로 읽는다."""
    rows, k, read = [], 0, json.JSONDecoder()
    while k < len(text):
        part, k = read.raw_decode(text, k)
        rows += part
        while k < len(text) and text[k].isspace():
            k += 1
    return rows


def pending():
    """열려 있는 신청을 오래된 것부터 읽는다. 방금 열린 이슈는 목록에 늦게 나타나기도 해서 번호로 한 번 더 읽는다."""
    rows = pages(command(['gh', 'api', '--paginate', f'repos/{REPOSITORY}/issues?state=open&sort=created&direction=asc&per_page=100']))
    now = os.environ.get('ISSUE', '')
    if now.isdigit() and all(i['number'] != int(now) for i in rows):
        one = json.loads(command(['gh', 'api', f'repos/{REPOSITORY}/issues/{now}']))
        rows += [one] if one.get('state') == 'open' else []
    found = [(int(i['number']), parse(i)) for i in rows]
    return [(number, who) for number, who in found if who][:BATCH]


def say(number, text):
    command(['gh', 'api', f'repos/{REPOSITORY}/issues/{number}/comments', '-f', 'body=' + text, '--silent'])


def sorry(number, queue):
    """이번 신청을 처리하지 못했다고 알린다. 목록을 읽기도 전에 실패했으면(None) 신청이 맞는지 직접 확인한다."""
    try:
        if queue is None:
            asked = parse(json.loads(command(['gh', 'api', f'repos/{REPOSITORY}/issues/{number}'])))
        else:
            asked = any(str(k) == number for k, _ in queue)
        if asked:
            say(number, '지금은 집을 못 지었어요. 신청은 그대로 남아 있고, 다음에 갱신할 때 다시 지을게요.')
    except (RuntimeError, ValueError) as error:
        print(f'{number}번 신청에 답하지 못했습니다: {error}', file=sys.stderr)


def point(ref):
    """프로필의 거리 그림이 ref의 그림을 가리키게 README를 고친다.

    브랜치 이름이 든 주소는 늘 같아서 GitHub 서버와 브라우저가 옛 그림을 5분씩 들고 있다. 커밋이 든 주소는 매번 새것이라 바로 보인다.
    신청이 없는 날에는 브랜치 주소로 되돌린다. 그래야 날마다 바뀌는 날씨가 main 커밋 없이 따라온다."""
    path = f'repos/{REPOSITORY}/contents/README.md'
    now = json.loads(command(['gh', 'api', path + '?ref=main']))
    text = base64.b64decode(now['content']).decode('utf-8')
    fresh, count = STREET.subn(lambda m: m[1] + ref, text)
    if not count:
        raise ValueError('README에 거리 그림이 없습니다')
    if fresh != text:
        command(['gh', 'api', '-X', 'PUT', path, '--input', '-', '--silent'], input=json.dumps({
            'message': '입주민 거리 새 그림으로 바꾸기' if ref != BRANCH else '입주민 거리 그림 주소 되돌리기', 'branch': 'main', 'sha': now['sha'],
            'content': base64.b64encode(fresh.encode('utf-8')).decode()}))


def snapshot(commit):
    """답글에 붙이는, 방금 저장한 거리 그림."""
    if not commit:
        return ''
    base = f'https://raw.githubusercontent.com/{REPOSITORY}/{commit}/assets/activity/street-'
    return (f'<picture><source media="(prefers-color-scheme: dark)" srcset="{base}dark.svg">'
            f'<img src="{base}light.svg" width="100%" alt="방금 새로 그린 입주민 거리"></picture>\n\n')


def answer(queue, away=(), commit=None, pointed=False):
    """신청마다 답하고 닫는다. 답이 먼저여야 중간에 실패해도 다음에 다시 답할 수 있다. 하나가 실패해도 나머지는 계속하고, 실패한 번호를 돌려준다."""
    link = lambda name: f'[{name}](https://github.com/{REPOSITORY}/issues/new?title={quote(PREFIX + name)})'
    street = f'[프로필의 입주민 거리](https://github.com/{OWNER}#user-content-street)'
    where = f'{street}에도 들어섰어요. 열어 둔 화면은 새로고침해 주세요.' if pointed else f'{street}에는 길면 10분 뒤에 나타나요.'
    built = f'집이 다 지어졌어요.\n\n{snapshot(commit)}{where}\n\n다시 신청하면 집이 바뀌고, {link(LEAVE)}를 제출하면 지워져요.'
    left = '거리에서 집을 치웠어요. 놀러 와 주셔서 고마워요.'
    wrong = '그런 집은 아직 없어요. 아래에서 하나를 골라 그대로 제출해 주세요.\n\n' + '\n'.join('- ' + link(n) for n in HOUSES)
    failed = []
    for number, (login, house) in queue:
        quiet = login.casefold() in away                       # 거리에서 뺀 사람의 신청은 말없이 닫는다
        text = wrong if house == WRONG else built if house else left
        reason = 'not_planned' if quiet or house == WRONG else 'completed'
        try:
            if not quiet:
                say(number, text)
            command(['gh', 'api', '-X', 'PATCH', f'repos/{REPOSITORY}/issues/{number}', '-f', 'state=closed', '-f', 'state_reason=' + reason, '--silent'])
        except RuntimeError as error:
            print(f'{number}번 신청에 답하지 못했습니다: {error}', file=sys.stderr)
            failed.append(number)
    return failed


# ── 그림 ──────────────────────────────────────────────────────────────

META = json.loads((SPRITES / 'meta.json').read_text())


def data(name):
    kind = 'font/woff2' if name.endswith('woff2') else 'image/webp'
    return f'data:{kind};base64,' + base64.b64encode((SPRITES / name).read_bytes()).decode()


def sprite(key, night, scale):
    m = META[key]
    return (f'<image id="{key}" x="{-m["ox"] * scale:.2f}" y="{-m["oy"] * scale:.2f}" width="{m["w"] * scale:.2f}" '
            f'height="{m["h"] * scale:.2f}" href="{data(f"{key}-{int(night)}.webp")}"/>')


def page(width, height, night, mobile, title, defs, css, body):
    size, small = (20, 17.5) if mobile else (16, 14)
    ink, soft = ('#f0f6fc', '#9aa4af') if night else ('#1f2328', '#59636e')
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="{escape(title, {'"': '&quot;'})}">
<title>{escape(title)}</title><style>@font-face{{font-family:D;src:url({data('display.woff2')}) format('woff2')}}@font-face{{font-family:T;src:url({data('text.woff2')}) format('woff2')}}
text{{font-family:T,-apple-system,'Apple SD Gothic Neo','Malgun Gothic','Noto Sans KR',sans-serif;fill:{soft};font-size:{size}px;letter-spacing:-.012em}}.s{{font-size:{small}px}}.d,.i{{font-family:D,-apple-system,'Malgun Gothic',sans-serif;fill:{ink};letter-spacing:-.022em}}
{css}@media(prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style><defs>{defs}</defs>
{body}</svg>
'''
    ET.fromstring(svg)
    return svg


def column(width, count, k):
    """본문 전체가 함께 쓰는 격자. 칸 사이는 20px이고 k번째 칸의 왼쪽 선과 폭을 준다."""
    size = (width - 20 * (count - 1)) / count
    return k * (size + 20), size


# 뛰는 동작은 프로필의 다른 그림과 같은 곡선을 쓴다. 살짝 눌렸다가 빠르게 뜨고, 떨어져서 한 번 더 튄다
HOP = ('@keyframes h{0%,11%,to{transform:none;animation-timing-function:ease-out}1.2%{transform:scale(1.05,.92);animation-timing-function:cubic-bezier(.2,.7,.4,1)}'
       '4.4%{transform:translateY(-7px) scale(.98,1.03);animation-timing-function:cubic-bezier(.6,0,.9,.5)}7.2%{transform:scale(1.05,.93);animation-timing-function:ease-out}8.9%{transform:translateY(-1.6px)}}')
SEASONS = {'winter': ('#8fbbe0', '#eaf4ff'), 'spring': ('#ff8fbd', '#ff9ec7'), 'summer': ('#f0b400', '#ffe27a'), 'autumn': ('#e5702a', '#ff9a4d')}


def season(day):
    return ('winter', 'spring', 'summer', 'autumn')[date.fromisoformat(day).month % 12 // 3]


def weather(day, night, width, top, height, count):
    """겨울에는 눈, 봄에는 꽃잎, 여름에는 반딧불, 가을에는 낙엽이 날린다. 움직임을 줄인 기기에서는 보이지 않는다."""
    name = season(day)
    color, fall, out = SEASONS[name][night], height - top - 12, []
    for k in range(count):
        a, b, c = (k * .618) % 1, (k * .414) % 1, (k * .732) % 1
        size, y = 3 + 2.4 * b, top + (fall * (.35 + .5 * c) if name == 'summer' else 0)
        out.append(f'<rect class="k" x="{14 + (width - 28) * a:.0f}" y="{y:.0f}" width="{size:.1f}" height="{size:.1f}" rx="1" fill="{color}" style="animation-duration:{8 + 5 * c:.1f}s;animation-delay:-{13 * b:.1f}s"/>')
    move = f'to{{opacity:0;transform:translate(-30px,{fall:.0f}px) rotate(200deg)}}' if name != 'summer' else '50%{opacity:.25;transform:translate(16px,-14px)}to{opacity:0;transform:translate(-8px,-34px)}'
    return ''.join(out), f'.k{{opacity:0;transform-box:fill-box;transform-origin:center;animation:k 10s linear infinite}}@keyframes k{{0%{{opacity:0}}12%{{opacity:.95}}82%{{opacity:.95}}{move}}}'


def fit(login, cell, full, least):
    """아이디를 한 줄에 넣을 수 있는 글자 크기. 너무 작아지면 0을 돌려주고 두 줄로 나눈다."""
    size = min(full, (cell + 6) / max(.1, breadth(login)))
    return size if size >= least else 0


WIDTH = dict(zip('-0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz…', [
    43, 67, 67, 67, 67, 67, 67, 67, 67, 67, 67, 78, 77, 74, 84, 67, 66, 78, 82, 31, 54, 75,
    60, 97, 82, 86, 74, 86, 74, 64, 62, 80, 75, 119, 72, 68, 67, 63, 71, 60, 71, 64, 39, 72,
    71, 30, 30, 67, 30, 109, 71, 67, 71, 71, 43, 54, 44, 70, 61, 97, 61, 61, 55, 89]))      # Paperlogy ExtraBold 글자 폭. 글자 크기의 100분의 1 단위


def breadth(text):
    """글자 크기를 1로 본 실제 폭. 자간 -.022em까지 더한다."""
    return sum(WIDTH.get(c, 100) / 100 - .022 for c in text)


def label(login, limit):
    """아이디가 집터보다 길면 하이픈 자리에서 두 줄로 나눈다. 폭은 글자 크기를 1로 본 값이다."""
    size = breadth
    lines = ['']
    for part in re.findall(r'[^-]*-|[^-]+', login):
        while part:
            take = part
            while size((lines[-1] if take == part else '') + take) > limit and len(take) > 1:
                take = take[:-1]
            if lines[-1] and size(lines[-1] + part) > limit:
                lines.append('')
                continue
            lines[-1] += take
            part = part[len(take):]
            if part:
                lines.append('')
    if len(lines) > 2:
        lines = [lines[0], lines[1][:-1] + '…']
    return lines


def short(day):
    d = date.fromisoformat(day)
    return f'{d.month}.{d.day}'


def korean(day):
    d = date.fromisoformat(day)
    return f'{d.month}월 {d.day}일'


def farm(calendar, night, mobile, today=None):
    info, days = summarize(calendar), calendar['days']
    weeks, start = [], 0
    for k, (day, *_rest) in enumerate(days):           # 일요일마다 새 주
        if k and date.fromisoformat(day).isoweekday() == 7:
            weeks.append(days[start:k]); start = k
    weeks.append(days[start:])
    weeks = weeks[-WEEKS:]
    columns, width = (2, 420) if mobile else (4, 846)
    cell, size, side = column(width, columns, 0)[1], 6, META['field']['side']
    scale = cell / (side * R2)                          # 밭의 양끝이 격자 선에 닿는다
    top, row = (150, 206) if mobile else (74, 206)
    height = top + row * math.ceil(4 / columns) - 4
    number = 56
    body = [f'<text class="d" x="-4" y="46" style="font-size:{number}px">{info["total"]:,}</text>']
    wide = 10 + sum(.27 if c == ',' else .63 for c in f'{info["total"]:,}') * number
    body.append(f'<text x="{wide:.0f}" y="24" class="s">최근 1년 공개 기여</text><text x="{wide:.0f}" y="45" class="s">밭에는 최근 {len(weeks)}주</text>')
    facts = [(f'제일 바빴던 날, {korean(info["best_date"])}' if info['best'] else '제일 바빴던 날', f'{info["best"]}번'), ('제일 오래 이어 간 기록', f'{info["streak"]}일')]
    for k, (name, value) in enumerate(facts):
        x, y = (column(width, 2, k)[0], 86) if mobile else (column(width, 4, 2 + k)[0], 18)
        body.append(f'<text class="s" x="{x:.1f}" y="{y}">{name}</text><text class="i" x="{x:.1f}" y="{y + 28}" style="font-size:24px">{value}</text>')
    for f in range(4):
        part = weeks[f * 7:f * 7 + 7]
        cx = column(width, columns, f % columns)[0] + cell / 2
        cy = top + row * (f // columns) + 88
        body.append(f'<use href="#field" x="{cx:.1f}" y="{cy:.1f}"/>')
        for j, week in enumerate(part):
            plants = []
            for day, count, level in week:
                if level:
                    i = date.fromisoformat(day).isoweekday() % 7
                    x, y = 2 + size * i + 3 - side / 2, 2 + size * j + 3 - side / 2
                    plants.append(f'<use href="#crop{level}" x="{cx + (y - x) / R2 * scale:.1f}" '
                                  f'y="{cy + ((x + y) / R2 * SIN - 5 * COS) * scale:.1f}"/>')
            if plants:
                body.append(f'<g class="w" style="animation-delay:{f * 3.5 + .2 + j * .4:.2f}s">' + ''.join(plants) + '</g>')
        if part:
            total = sum(d[1] for w in part for d in w)
            body.append(f'<text x="{cx:.1f}" y="{cy + 98:.1f}" text-anchor="middle" class="s">'
                        f'{short(part[0][0][0])} – {short(part[-1][-1][0])} <tspan class="i" dx="4">{total:,}번</tspan></text>')
    # 14초에 한 바퀴. 트랙터가 밭 넷을 차례로 지나가고, 지나간 줄은 거뒀다가 다시 돋는다. 멈춘 그림에서는 다 자란 모습이다
    dx, dy, reach = -(side / 2 + 5) / R2 * scale, (side / 2 + 5) / R2 * SIN * scale, (side / 2 - 4) / R2 * scale
    for f in range(4):
        x, y = column(width, columns, f % columns)[0] + cell / 2 + dx, top + row * (f // columns) + 88 + dy
        body.append(f'<g class="t{"" if f == 3 else " o"}" style="animation-delay:{f * 3.5}s"><use href="#tractor" x="{x:.1f}" y="{y:.1f}"/></g>')
    snow, drift = weather(today or info['as_of'], night, width, top - 6, height, 12 if mobile else 20)
    body.append(snow)
    css = drift + ('.w{animation:g 14s infinite}@keyframes g{0%,10.5%,to{opacity:1;transform:none}1.4%{opacity:0;transform:translateY(5px)}3.4%{opacity:0;transform:translateY(9px);animation-timing-function:cubic-bezier(.2,.8,.3,1)}'
           '6.2%{opacity:1;transform:translateY(-4px)}8.4%{transform:translateY(1px)}}'
           f'.t{{opacity:0;animation:t 14s linear infinite}}@keyframes t{{0%{{opacity:0;transform:translate({-reach * .55:.1f}px,{-reach * .55 * SIN:.1f}px)}}2%{{opacity:1}}22%{{opacity:1}}'
           f'24.5%,to{{opacity:0;transform:translate({reach:.1f}px,{reach * SIN:.1f}px)}}}}'
           '@media(prefers-reduced-motion:reduce){.t{opacity:1}.o{opacity:0}}')
    defs = ''.join(sprite(k, night, scale) for k in ['field', 'crop1', 'crop2', 'crop3', 'crop4', 'tractor'])
    title = f'커밋 농장. 최근 1년 공개 기여 {info["total"]:,}번, {korean(info["as_of"])} 기준.'
    return page(width, height, night, mobile, title, defs, css, ''.join(body))


def street(residents, night, mobile, today='2026-12-23'):
    columns, width = (4, 420) if mobile else (8, 846)
    lots_shown = min(LOTS, columns * math.ceil((len(residents) + 1) / columns))      # 빈 땅은 늘 한 줄 안에서만 보인다
    cell = column(width, columns, 0)[1]
    scale = cell / (22 * R2)                            # 집터의 양끝이 격자 선에 닿는다
    row, top = (146, 74) if mobile else (140, 68)   # 위쪽 하늘로 열기구가 지나간다
    height = top + row * (lots_shown // columns) + 4
    shown = residents[:1] + (residents[1:][-(LOTS - 1):] if len(residents) > 1 else [])
    free = lots_shown - len(shown)
    body = [f'<text class="d" x="0" y="28" style="font-size:28px">주민 {len(residents):,}명</text>']
    if len(residents) == 1:
        note = '아직 저 혼자 살아요'
    elif len(residents) > LOTS:
        note = f'최근에 온 {LOTS - 1}명만 보여요' if mobile else f'자리가 모자라서 최근에 온 {LOTS - 1}명만 보여요'
    else:
        note = '맨 뒤가 새 이웃' if mobile else '맨 뒤가 방금 온 이웃'
    body.append(f'<text x="{column(width, 2, 1)[0]:.0f}" y="27">{note}</text>')
    lots = [(r['house'], r['login']) for r in shown] + [('empty', '')] * free
    for k, (house, login) in enumerate(lots):
        cx, cy = column(width, columns, k % columns)[0] + cell / 2, top + row * (k // columns) + 74
        new = k == len(shown) - 1 and k > 0
        mark = ' class="n"' if new else ''
        body.append(f'<g{mark}><use href="#house-{house}" x="{cx:.1f}" y="{cy:.1f}"/></g>')
        full = 17.5 if mobile else 14
        size = fit(login, cell, full, 15 if mobile else 12)
        for n, line in enumerate([login] if size else label(login, (cell - 4) / full)):
            half = breadth(line) * (size or full) / 2 + 4
            x = min(max(cx, half), width - half)                      # 양끝 집의 아이디가 그림 밖으로 잘리지 않게 한다
            body.append(f'<text class="i" x="{x:.1f}" y="{cy + 49 + n * (20 if mobile else 16):.1f}" text-anchor="middle" style="font-size:{size or full:.1f}px">{escape(line)}</text>')
    half, rest = width / 2 + 45, width * .2          # 멈춘 그림에서는 오른쪽 위에 떠 있다
    body.append(f'<g class="b"><g class="c"><use href="#balloon" x="{width / 2 + rest:.1f}" y="{top + 66:.1f}"/></g></g>')
    snow, drift = weather(today, night, width, top - 20, height, 10 if mobile else 16)
    body.append(snow)
    css = HOP + drift + '.n{animation:h 6s infinite;transform-box:fill-box;transform-origin:50% 100%}'
    css += (f'.b{{animation:b 44s linear -14s infinite}}@keyframes b{{from{{transform:translateX({-half - rest:.0f}px)}}to{{transform:translateX({half - rest:.0f}px)}}}}'
            '.c{animation:c 5s ease-in-out infinite alternate}@keyframes c{to{transform:translateY(7px)}}')
    defs = ''.join(sprite('house-' + h, night, scale) for h in sorted({h for h, _ in lots})) + sprite('balloon', night, scale)
    title = f'입주민 거리. 주민 {len(residents)}명: ' + ', '.join(r['login'] for r in shown)
    return page(width, height, night, mobile, title, defs, css, ''.join(body))


def render(calendar, residents, today):
    """기여 기록이 없으면 농장을 그대로 두고 거리만 새로 그린다."""
    files = {'residents.json': json.dumps(residents, ensure_ascii=False, indent=1) + '\n'}
    if calendar:
        files['stats.json'] = json.dumps(summarize(calendar), ensure_ascii=False, indent=1) + '\n'
    for night in (False, True):
        for mobile in (False, True):
            tail = ('mobile-' if mobile else '') + ('dark' if night else 'light') + '.svg'
            if calendar:
                files['farm-' + tail] = farm(calendar, night, mobile, today)
            files['street-' + tail] = street(residents, night, mobile, today)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for name, content in files.items():
        (OUTPUT / name).write_text(content, encoding='utf-8')
    return [str((OUTPUT / name).relative_to(ROOT)) for name in files]


# ── 저장 ──────────────────────────────────────────────────────────────

def publish(git, files, parent):
    """임시 인덱스로 결과 파일만 커밋한다. 작업 브랜치는 건드리지 않는다. 그사이에 다른 실행이 먼저 저장했으면 push가 거절된다. 결과가 담긴 커밋을 돌려준다."""
    with tempfile.TemporaryDirectory(prefix='town-index-') as folder:
        env = dict(os.environ, GIT_INDEX_FILE=str(Path(folder) / 'index'))
        for role in ('AUTHOR', 'COMMITTER'):
            env[f'GIT_{role}_NAME'] = 'github-actions[bot]'
            env[f'GIT_{role}_EMAIL'] = '41898282+github-actions[bot]@users.noreply.github.com'
        command(['git', 'read-tree', parent or '--empty'], env=env)   # 브랜치에 있던 다른 파일은 그대로 둔다
        command(['git', 'add', '-f', '--sparse', '--', *files], env=env)        # Actions는 일부 폴더만 받아서 --sparse가 없으면 거절한다
        tree = command(['git', 'write-tree'], env=env)
        if parent and tree == command(['git', 'rev-parse', parent + '^{tree}']):
            return parent
        commit = command(['git', 'commit-tree', tree, *(['-p', parent] if parent else [])], env=env, input='동네 새로 그리기\n')
        command(git + ['push', 'origin', commit + ':refs/heads/' + BRANCH])
        return commit


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--publish', action='store_true', help='profile-stats 브랜치에 저장하고 신청 이슈를 닫는다')
    args = parser.parse_args()
    if args.publish and os.environ.get('GITHUB_REPOSITORY') != REPOSITORY:
        raise SystemExit('--publish는 이 저장소의 GitHub Actions에서만 실행합니다')
    git = ['git', '-c', 'credential.helper=', '-c', 'credential.helper=!gh auth git-credential']
    today, now, calendar = datetime.now(timezone(timedelta(hours=9))).date().isoformat(), os.environ.get('ISSUE', ''), None
    farming = not now.isdigit()                                 # 신청이 부른 실행은 거리만 그린다. 농장은 날마다 도는 실행이 맡는다
    if farming:
        try:
            calendar = fetch_calendar()
        except (RuntimeError, ValueError, KeyError, TypeError) as error:
            print(f'기여 기록을 읽지 못해 농장은 그대로 둡니다: {error}', file=sys.stderr)
    queue = commit = None
    try:
        (residents, parent), queue, away = load_residents(git), pending(), hidden()
        residents = move_in(residents, [who for _, who in queue if who[0].casefold() not in away], today)
        residents = residents[:1] + [r for r in residents[1:] if r['login'].casefold() not in away]
        files = render(calendar, residents, today)
        if args.publish:
            commit = publish(git, files, parent)
    except Exception:
        if args.publish and now.isdigit():
            sorry(now, queue)
        raise
    pointed = False
    if args.publish:
        try:
            point(commit if commit and queue else BRANCH)
            pointed = True
        except (RuntimeError, ValueError, KeyError, TypeError) as error:            # 집은 이미 저장됐다. 답은 하고, 주소는 다음 실행에서 다시 맞춘다
            print(f'README의 거리 그림 주소를 바꾸지 못했습니다: {error}', file=sys.stderr)
    failed = answer(queue, away, commit, pointed) if args.publish else []           # 저장에 성공한 뒤에만 닫는다
    print(json.dumps({'total': calendar and calendar['total'], 'residents': len(residents), 'applications': len(queue), 'failed': failed}))
    if failed or (farming and not calendar) or (args.publish and not pointed):
        raise SystemExit(1)                                     # 일부라도 실패하면 Actions에 빨간불을 남긴다


if __name__ == '__main__':
    main()
