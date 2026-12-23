"""커밋 농장과 입주민 거리를 다시 그린다. 표준 라이브러리와 gh만 쓴다.

매일 한 번, 그리고 누군가 입주 신청 이슈를 열 때 GitHub Actions가 실행한다.
결과는 main이 아니라 profile-stats 브랜치에만 저장한다.

이슈에서 읽는 값은 신청자 아이디와 집 종류 두 가지뿐이다. 집 종류는 아래 목록과
정확히 같아야 하고, 이슈 본문은 읽지 않는다. 아이디는 형식을 확인한 뒤에만 쓴다.
"""
import argparse, base64, json, math, os, re, subprocess, tempfile
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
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
LEAVE = '이사 나가기'
HOUSES = {'파란 집': 'blue', '주황 이층집': 'orange', '초록 온실': 'green',
          '노란 텐트': 'yellow', '분홍 탑': 'pink', '하얀 이글루': 'white'}
LOGIN = re.compile(r'[A-Za-z0-9][A-Za-z0-9-]{0,38}')
LOTS, BATCH, KEEP = 16, 30, 5000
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
    """이슈 하나에서 (아이디, 집)을 꺼낸다. 약속한 제목이 아니면 None."""
    title, user = issue.get('title'), issue.get('user') or {}
    login = user.get('login')
    if issue.get('pull_request') or user.get('type') != 'User':
        return None
    if not isinstance(title, str) or not isinstance(login, str) or not title.startswith(PREFIX):
        return None
    wish = title[len(PREFIX):].strip()
    if not LOGIN.fullmatch(login) or (wish not in HOUSES and wish != LEAVE):
        return None
    return login, HOUSES.get(wish)          # 이사 나가면 집 자리가 None


def move_in(residents, applicants, today):
    """한 사람에 집 한 채. 다시 신청하면 집만 바뀌고 순서는 그대로다."""
    residents = [dict(r) for r in residents]
    for login, house in applicants:
        known = next((r for r in residents if r['login'].casefold() == login.casefold()), None)
        if not house:
            if known and known is not residents[0]:
                residents.remove(known)
        elif known:
            known['house'] = house
        else:
            residents.append({'login': login, 'house': house, 'since': today})
    return residents[:1] + residents[1:][-KEEP:]


def valid_state(rows):
    return [{'login': r['login'], 'house': r['house'], 'since': str(date.fromisoformat(r['since']))}
            for r in rows if LOGIN.fullmatch(r['login']) and r['house'] in HOUSES.values()]


def hidden():
    rows = HIDDEN.read_text(encoding='utf-8').splitlines() if HIDDEN.exists() else []
    return {r.strip().casefold() for r in rows if r.strip() and not r.startswith('#')}


def load_residents(git):
    first = [{'login': OWNER, 'house': 'blue', 'since': '2026-12-23'}]
    if not command(git + ['ls-remote', '--heads', 'origin', 'refs/heads/' + BRANCH]):
        return first
    command(git + ['fetch', '--no-tags', '--depth=1', 'origin', 'refs/heads/' + BRANCH])
    if not command(['git', 'ls-tree', '--name-only', 'FETCH_HEAD', STATE]):
        return first
    return valid_state(json.loads(command(['git', 'show', 'FETCH_HEAD:' + STATE]))) or first


def pending():
    rows = json.loads(command(['gh', 'api', f'repos/{REPOSITORY}/issues?state=open&sort=created&direction=asc&per_page=100']))
    found = [(int(i['number']), parse(i)) for i in rows]
    return [(number, who) for number, who in found if who][:BATCH]


def answer(queue):
    built = f'집이 지어졌습니다. 몇 분 뒤 [입주민 거리](https://github.com/{OWNER}#user-content-street)에서 볼 수 있습니다.\n\n같은 방법으로 다시 신청하면 집이 바뀝니다.'
    left = '거리에서 집을 정리했습니다. 들러 주셔서 고맙습니다.'
    for number, house in queue:
        text = built if house else left
        path = f'repos/{REPOSITORY}/issues/{number}'
        command(['gh', 'api', path + '/comments', '-f', 'body=' + text, '--silent'])
        command(['gh', 'api', '-X', 'PATCH', path, '-f', 'state=closed', '-f', 'state_reason=completed', '--silent'])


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


def label(login, limit):
    """아이디가 집터보다 길면 하이픈 자리에서 두 줄로 나눈다. 폭은 글자 크기를 1로 본 어림값이다."""
    size = lambda t: sum(.34 if c in 'iljtfrI1-' else .92 if c in 'mwMW' else .64 for c in t)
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
    body.append(f'<text x="{wide:.0f}" y="45">최근 1년 공개 기여</text>')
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
                body.append(f'<g class="w" style="animation-delay:{(f * 7 + j) * 45}ms">' + ''.join(plants) + '</g>')
        if part:
            total = sum(d[1] for w in part for d in w)
            body.append(f'<text x="{cx:.1f}" y="{cy + 98:.1f}" text-anchor="middle" class="s">'
                        f'{korean(part[0][0][0])}부터 <tspan class="i">{total:,}</tspan></text>')
    last = column(width, columns, 3 % columns)[0] + cell / 2, top + row * (3 // columns) + 88
    dx, dy = -(side / 2 + 5) / R2 * scale, (side / 2 + 5) / R2 * SIN * scale
    reach = (side / 2 - 6) / R2 * scale
    body.append(f'<g class="t"><use href="#tractor" x="{last[0] + dx:.1f}" y="{last[1] + dy:.1f}"/></g>')
    css = ('.w{animation:g .5s cubic-bezier(.2,1.4,.4,1) backwards}@keyframes g{from{opacity:0;transform:translateY(7px)}}'
           f'.t{{animation:t 9s linear infinite}}@keyframes t{{0%{{opacity:0;transform:translate({-reach:.1f}px,{-reach * SIN:.1f}px)}}8%{{opacity:1}}92%{{opacity:1}}'
           f'to{{opacity:0;transform:translate({reach:.1f}px,{reach * SIN:.1f}px)}}}}')
    defs = ''.join(sprite(k, night, scale) for k in ['field', 'crop1', 'crop2', 'crop3', 'crop4', 'tractor'])
    title = f'커밋 농장. 최근 1년 공개 기여 {info["total"]:,}번, {korean(info["as_of"])} 기준.'
    return page(width, height, night, mobile, title, defs, css, ''.join(body))


def street(residents, night, mobile):
    columns, width = (4, 420) if mobile else (8, 846)
    cell = column(width, columns, 0)[1]
    scale = cell / (22 * R2)                            # 집터의 양끝이 격자 선에 닿는다
    row, top = (146, 74) if mobile else (140, 68)   # 위쪽 하늘로 열기구가 지나간다
    height = top + row * (LOTS // columns) + 4
    shown = residents[:1] + (residents[1:][-(LOTS - 1):] if len(residents) > 1 else [])
    free = LOTS - len(shown)
    body = [f'<text class="d" x="0" y="28" style="font-size:28px">주민 {len(residents):,}명</text>']
    note = f'빈 땅 {free}곳' + ('' if mobile else '이 남아 있습니다') if free else '최근에 온 이웃'
    body.append(f'<text x="{column(width, 2, 1)[0]:.0f}" y="27">{note}</text>')
    lots = [(r['house'], r['login']) for r in shown] + [('empty', '')] * free
    for k, (house, login) in enumerate(lots):
        cx, cy = column(width, columns, k % columns)[0] + cell / 2, top + row * (k // columns) + 74
        new = k == len(shown) - 1 and k > 0
        mark = ' class="n"' if new else ''
        body.append(f'<g{mark}><use href="#house-{house}" x="{cx:.1f}" y="{cy:.1f}"/></g>')
        for n, line in enumerate(label(login, (cell - 4) / (17.5 if mobile else 14))):
            body.append(f'<text class="i s" x="{cx:.1f}" y="{cy + 49 + n * (20 if mobile else 16):.1f}" text-anchor="middle">{escape(line)}</text>')
    half, rest = width / 2 + 45, width * .2          # 멈춘 그림에서는 오른쪽 위에 떠 있다
    body.append(f'<g class="b"><g class="c"><use href="#balloon" x="{width / 2 + rest:.1f}" y="{top + 66:.1f}"/></g></g>')
    css = '.n{animation:n 3.2s cubic-bezier(.3,1.5,.5,1) infinite}@keyframes n{0%,60%,to{transform:none}72%{transform:translateY(-9px)}84%{transform:none}91%{transform:translateY(-3px)}}'
    css += (f'.b{{animation:b 44s linear -14s infinite}}@keyframes b{{from{{transform:translateX({-half - rest:.0f}px)}}to{{transform:translateX({half - rest:.0f}px)}}}}'
            '.c{animation:c 5s ease-in-out infinite alternate}@keyframes c{to{transform:translateY(7px)}}')
    defs = ''.join(sprite('house-' + h, night, scale) for h in sorted({h for h, _ in lots})) + sprite('balloon', night, scale)
    title = f'입주민 거리. 주민 {len(residents)}명: ' + ', '.join(r['login'] for r in shown)
    return page(width, height, night, mobile, title, defs, css, ''.join(body))


def render(calendar, residents):
    files = {'stats.json': json.dumps(summarize(calendar), ensure_ascii=False, indent=1) + '\n',
             'residents.json': json.dumps(residents, ensure_ascii=False, indent=1) + '\n'}
    for night in (False, True):
        for mobile in (False, True):
            tail = ('mobile-' if mobile else '') + ('dark' if night else 'light') + '.svg'
            files['farm-' + tail] = farm(calendar, night, mobile)
            files['street-' + tail] = street(residents, night, mobile)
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
    calendar, residents, queue = fetch_calendar(), load_residents(git), pending()
    today = datetime.now(timezone(timedelta(hours=9))).date().isoformat()
    residents = move_in(residents, [who for _, who in queue], today)
    residents = residents[:1] + [r for r in residents[1:] if r['login'].casefold() not in hidden()]
    files = render(calendar, residents)
    if args.publish:
        publish(git, files)
        answer([(number, house) for number, (_, house) in queue])   # 저장에 성공한 뒤에만 닫는다
    print(json.dumps({'total': calendar['total'], 'residents': len(residents), 'moved_in': len(queue)}))


if __name__ == '__main__':
    main()
