"""커밋 농장과 입주민 거리를 다시 그린다. 표준 라이브러리와 gh만 쓴다.

매일 한 번, 그리고 누군가 입주 신청 이슈를 열 때 GitHub Actions가 실행한다.
결과는 main이 아니라 profile-stats 브랜치에만 저장한다.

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
ASKED = re.compile(r'\s*입주\s*신청\s*[::]\s*(.*?)\s*', re.S)
WRONG = '?'                               # 목록에 없는 집을 적은 신청
LEAVE = '이사 나가기'
HOUSES = {'파란 집': 'blue', '주황 이층집': 'orange', '초록 온실': 'green',
          '노란 텐트': 'yellow', '분홍 탑': 'pink', '하얀 이글루': 'white'}
LOGIN = re.compile(r'[A-Za-z0-9][A-Za-z0-9-]{0,38}')
LOTS, BATCH, KEEP = 16, 50, 5000
FIRST = {'login': OWNER, 'house': 'blue', 'since': '2026-12-23'}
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
    """저장된 목록을 다시 검사한다. 집주인은 언제나 맨 앞에 한 번만 있다."""
    good = []
    for r in rows if isinstance(rows, list) else []:
        try:
            if LOGIN.fullmatch(r['login']) and r['house'] in HOUSES.values():
                good.append({'login': r['login'], 'house': r['house'], 'since': str(date.fromisoformat(r['since']))})
        except (KeyError, TypeError, ValueError):
            continue
    owner = next((r for r in good if r['login'].casefold() == OWNER.casefold()), dict(FIRST))
    return [owner] + [r for r in good if r['login'].casefold() != OWNER.casefold()]


def hidden():
    rows = HIDDEN.read_text(encoding='utf-8').splitlines() if HIDDEN.exists() else []
    return {r.strip().casefold() for r in rows if r.strip() and not r.startswith('#')}


def load_residents(git):
    if not command(git + ['ls-remote', '--heads', 'origin', 'refs/heads/' + BRANCH]):
        return valid_state([])
    command(git + ['fetch', '--no-tags', '--depth=1', 'origin', 'refs/heads/' + BRANCH])
    if not command(['git', 'ls-tree', '--name-only', 'FETCH_HEAD', STATE]):
        return valid_state([])
    return valid_state(json.loads(command(['git', 'show', 'FETCH_HEAD:' + STATE])))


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


def answer(queue, away=()):
    """신청마다 닫고 답한다. 하나가 실패해도 나머지는 계속하고, 실패한 번호를 돌려준다."""
    link = lambda name: f'[{name}](https://github.com/{REPOSITORY}/issues/new?title={quote(PREFIX + name)})'
    built = f'집이 지어졌습니다. 몇 분 뒤 [입주민 거리](https://github.com/{OWNER}#user-content-street)에서 볼 수 있습니다.\n\n같은 방법으로 다시 신청하면 집이 바뀌고, {link(LEAVE)}를 제출하면 지워집니다.'
    left = '거리에서 집을 정리했습니다. 들러 주셔서 고맙습니다.'
    wrong = '아직 없는 집이라 짓지 못했습니다. 아래에서 하나를 골라 그대로 제출해 주세요.\n\n' + '\n'.join('- ' + link(n) for n in HOUSES)
    failed = []
    for number, (login, house) in queue:
        quiet = login.casefold() in away                       # 거리에서 뺀 사람의 신청은 말없이 닫는다
        text = wrong if house == WRONG else built if house else left
        reason = 'not_planned' if quiet or house == WRONG else 'completed'
        try:
            command(['gh', 'api', '-X', 'PATCH', f'repos/{REPOSITORY}/issues/{number}', '-f', 'state=closed', '-f', 'state_reason=' + reason, '--silent'])
            if not quiet:
                say(number, text)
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
    size = min(full, (cell + 10) / max(.1, breadth(login)))
    return size if size >= least else 0


def breadth(text):
    return sum(.34 if c in 'iljtfrI1-' else .92 if c in 'mwMW' else .64 for c in text)


def label(login, limit):
    """아이디가 집터보다 길면 하이픈 자리에서 두 줄로 나눈다. 폭은 글자 크기를 1로 본 어림값이다."""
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


def farm(calendar, night, mobile):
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
    body.append(f'<text x="{wide:.0f}" y="24" class="s">최근 1년 공개 기여</text><text x="{wide:.0f}" y="45" class="s">아래 밭은 최근 {len(weeks)}주</text>')
    facts = [(f'가장 바빴던 날, {korean(info["best_date"])}', f'{info["best"]}번'), ('쉬지 않고 이어간 날', f'{info["streak"]}일')]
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
    snow, drift = weather(info['as_of'], night, width, top - 6, height, 12 if mobile else 20)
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
    note = '첫 이웃을 기다립니다' if len(residents) == 1 else '맨 뒤가 방금 온 이웃입니다' if not mobile else '맨 뒤가 새 이웃'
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
    """기여 기록을 읽지 못한 날에는 농장을 그대로 두고 거리만 새로 그린다."""
    files = {'residents.json': json.dumps(residents, ensure_ascii=False, indent=1) + '\n'}
    if calendar:
        files['stats.json'] = json.dumps(summarize(calendar), ensure_ascii=False, indent=1) + '\n'
    for night in (False, True):
        for mobile in (False, True):
            tail = ('mobile-' if mobile else '') + ('dark' if night else 'light') + '.svg'
            if calendar:
                files['farm-' + tail] = farm(calendar, night, mobile)
            files['street-' + tail] = street(residents, night, mobile, today)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for name, content in files.items():
        (OUTPUT / name).write_text(content, encoding='utf-8')
    return [str((OUTPUT / name).relative_to(ROOT)) for name in files]


# ── 저장 ──────────────────────────────────────────────────────────────

def publish(git, files):
    """임시 인덱스로 결과 파일만 커밋한다. 작업 브랜치는 건드리지 않는다."""
    parent = None
    if command(git + ['ls-remote', '--heads', 'origin', 'refs/heads/' + BRANCH]):
        command(git + ['fetch', '--no-tags', '--depth=1', 'origin', 'refs/heads/' + BRANCH])
        parent = command(['git', 'rev-parse', 'FETCH_HEAD'])
    with tempfile.TemporaryDirectory(prefix='town-index-') as folder:
        env = dict(os.environ, GIT_INDEX_FILE=str(Path(folder) / 'index'))
        for role in ('AUTHOR', 'COMMITTER'):
            env[f'GIT_{role}_NAME'] = 'github-actions[bot]'
            env[f'GIT_{role}_EMAIL'] = '41898282+github-actions[bot]@users.noreply.github.com'
        command(['git', 'read-tree', parent or '--empty'], env=env)   # 브랜치에 있던 다른 파일은 그대로 둔다
        command(['git', 'add', '-f', '--', *files], env=env)
        tree = command(['git', 'write-tree'], env=env)
        if parent and tree == command(['git', 'rev-parse', parent + '^{tree}']):
            return
        commit = command(['git', 'commit-tree', tree, *(['-p', parent] if parent else [])], env=env, input='동네 새로 그리기\n')
        command(git + ['push', 'origin', commit + ':refs/heads/' + BRANCH])


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--publish', action='store_true', help='profile-stats 브랜치에 저장하고 신청 이슈를 닫는다')
    args = parser.parse_args()
    if args.publish and os.environ.get('GITHUB_REPOSITORY') != REPOSITORY:
        raise SystemExit('--publish는 이 저장소의 GitHub Actions에서만 실행합니다')
    git = ['git', '-c', 'credential.helper=', '-c', 'credential.helper=!gh auth git-credential']
    today, now, calendar = datetime.now(timezone(timedelta(hours=9))).date().isoformat(), os.environ.get('ISSUE', ''), None
    try:
        calendar = fetch_calendar()
    except (RuntimeError, ValueError, KeyError, TypeError) as error:
        print(f'기여 기록을 읽지 못해 농장은 그대로 둡니다: {error}', file=sys.stderr)
    queue = []
    try:
        residents, queue, away = load_residents(git), pending(), hidden()
        residents = move_in(residents, [who for _, who in queue if who[0].casefold() not in away], today)
        residents = residents[:1] + [r for r in residents[1:] if r['login'].casefold() not in away]
        files = render(calendar, residents, today)
        if args.publish:
            publish(git, files)
    except Exception:
        if args.publish and any(str(number) == now for number, _ in queue):
            say(now, '지금은 집을 짓지 못했습니다. 신청은 그대로 남아 있고, 다음 갱신 때 자동으로 다시 시도합니다.')
        raise
    failed = answer(queue, away) if args.publish else []        # 저장에 성공한 뒤에만 닫는다
    print(json.dumps({'total': calendar and calendar['total'], 'residents': len(residents), 'applications': len(queue), 'failed': failed}))
    if failed or not calendar:
        raise SystemExit(1)                                     # 일부라도 실패하면 Actions에 빨간불을 남긴다


if __name__ == '__main__':
    main()
