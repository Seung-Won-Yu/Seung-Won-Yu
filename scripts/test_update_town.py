"""python3 -m unittest scripts/test_update_town.py"""
import base64
import json, os, subprocess, sys, tempfile, unittest
from datetime import date, timedelta
from pathlib import Path
from unittest import mock
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).parent))
import update_town as town

OWNER = {'login': town.OWNER, 'house': 'blue', 'since': '2026-12-23'}


def issue(title='입주 신청: 파란 집', login='octocat', kind='User', **more):
    return dict({'number': 7, 'title': title, 'user': {'login': login, 'type': kind}}, **more)


def calendar(end=date(2026, 12, 23), length=366, count=lambda k: k % 5):
    days = [((end - timedelta(days=length - 1 - k)).isoformat(), count(k), min(4, count(k))) for k in range(length)]
    return {'total': sum(d[1] for d in days), 'days': days}


class Parse(unittest.TestCase):
    def test_accepts_only_listed_houses(self):
        self.assertEqual(town.parse(issue()), ('octocat', 'blue'))
        self.assertEqual(town.parse(issue('입주 신청: 이사 나가기')), ('octocat', None))
        self.assertEqual(town.parse(issue(' 입주신청 : 주황  이층집 ')), ('octocat', 'orange'))
        for title in ('입주 신청： 파란 집', '입주 신청 파란 집', '입주신청:파란집'):                         # 전각 콜론, 콜론 없음, 띄어쓰기 없음
            self.assertEqual(town.parse(issue(title)), ('octocat', 'blue'), title)
        for title in ('안녕하세요', '파란 집', '입주 신청서 문의', None, 3):
            self.assertIsNone(town.parse(issue(title)), title)
        for title in ('입주 신청: 금색 성', '입주 신청: ', '입주 신청', '입주 신청: 파란 집"; rm -rf / #', '입주 신청: <script>alert(1)</script>', '입주 신청: $(id)'):
            self.assertEqual(town.parse(issue(title)), ('octocat', town.WRONG), title)

    def test_rejects_bad_accounts(self):
        for login in ('', '-a', 'a' * 40, 'a b', '<svg>', 'a&b', 'a/b', '../x', 'a\n', 'ghost', 'Ghost', None):
            self.assertIsNone(town.parse(issue(login=login)), repr(login))
        self.assertIsNone(town.parse(issue(kind='Bot')))
        self.assertIsNone(town.parse(issue(pull_request={'url': 'x'})))
        self.assertIsNone(town.parse({'title': '입주 신청: 파란 집', 'user': None}))


class MoveIn(unittest.TestCase):
    def test_one_house_each(self):
        rows = town.move_in([OWNER], [('a', 'pink'), ('b', 'green'), ('A', 'white')], '2026-12-24')
        self.assertEqual([(r['login'], r['house']) for r in rows], [(town.OWNER, 'blue'), ('b', 'green'), ('A', 'white')])

    def test_changing_house_moves_to_the_end_and_keeps_the_date(self):
        rows = town.move_in([OWNER], [('a', 'pink'), ('b', 'green')], '2026-12-24')
        rows = town.move_in(rows, [('a', 'white'), ('c', town.WRONG), (town.OWNER, 'pink')], '2027-01-05')
        self.assertEqual([(r['login'], r['house'], r['since']) for r in rows],
                         [(town.OWNER, 'pink', '2026-12-23'), ('b', 'green', '2026-12-24'), ('a', 'white', '2026-12-24')])

    def test_leave(self):
        rows = town.move_in([OWNER], [('a', 'pink'), ('a', None), ('nobody', None), (town.OWNER, None)], '2026-12-24')
        self.assertEqual(rows, [OWNER])

    def test_keeps_owner_when_full(self):
        rows = town.move_in([OWNER], [(f'u{k}', 'blue') for k in range(town.KEEP + 50)], '2026-12-24')
        self.assertEqual((rows[0], len(rows), rows[-1]['login']), (OWNER, town.KEEP + 1, f'u{town.KEEP + 49}'))

    def test_state_is_checked_again(self):
        bad = [OWNER, {'login': '<b>', 'house': 'blue', 'since': '2026-01-01'}, {'login': 'ok', 'house': 'castle', 'since': '2026-01-01'}]
        self.assertEqual(town.valid_state(bad), [OWNER, {'login': 'ok', 'house': 'blue', 'since': '2026-01-01'}])      # 없어진 집이라도 사람은 남긴다
        self.assertEqual(town.valid_state([{'login': 'a', 'house': 'pink', 'since': '2026-12-24'}, None, {}, {'login': 'b', 'house': 'pink', 'since': 'x'}]),
                         [OWNER, {'login': 'a', 'house': 'pink', 'since': '2026-12-24'}])
        self.assertEqual(town.valid_state({}), [OWNER])


class Draw(unittest.TestCase):
    def test_every_picture_is_valid(self):
        people = town.move_in([OWNER], [(f'user-{k}', h) for k, h in enumerate(list(town.HOUSES.values()) * 5)], '2026-12-24')
        for rows in ([OWNER], people):
            for shape in (calendar(), calendar(count=lambda k: 0), calendar(length=371, count=lambda k: 4), calendar(end=date(2026, 12, 20))):
                for night in (False, True):
                    for mobile in (False, True):
                        for svg in (town.farm(shape, night, mobile), town.street(rows, night, mobile)):
                            root = ET.fromstring(svg)
                            self.assertFalse([e for e in root.iter() if e.tag.endswith(('script', 'foreignObject'))])
                            ids = {e.get('id') for e in root.iter() if e.get('id')}
                            self.assertLessEqual({e.get('href')[1:] for e in root.iter() if e.tag.endswith('use')}, ids)

    def test_long_names_use_two_lines(self):
        self.assertEqual(town.label('octocat', 6), ['octocat'])
        self.assertEqual(town.label('Seung-Won-Yu', 6), ['Seung-', 'Won-Yu'])
        for login in ('W' * 39, 'i' * 39, 'x-' * 19 + 'x', 'a'):
            for limit in (4, 6):
                lines = town.label(login, limit)
                self.assertTrue(0 < len(lines) <= 2 and all(lines), login)

    def test_names_never_touch(self):
        names = ['hyeonwoo-lee', 'minsoo-kim-92', 'frontend-dev01', 'HONGGILDONG', 'W' * 39, 'MMMM-WWWW-MMMM', 'kim', 'a-very-long-user-name', '1111111111111', 'GGGGGGGGGG', 'OOOOOOOOOOOO', 'Q' * 20, 'x' * 39, 'mw' * 19, 'HELLO-WORLD-2026']
        rows = town.move_in([OWNER], [(n, 'blue') for n in names], '2026-12-24')
        for mobile, columns, width in ((False, 8, 846), (True, 4, 420)):
            lines = {}
            for t in ET.fromstring(town.street(rows, False, mobile)).iter('{http://www.w3.org/2000/svg}text'):
                if t.get('text-anchor') == 'middle':
                    half = town.breadth(t.text) * float(t.get('style')[10:-2]) / 2
                    lines.setdefault(float(t.get('y')), []).append((float(t.get('x')) - half, float(t.get('x')) + half, t.text))
            for row in lines.values():
                row.sort()
                self.assertGreaterEqual(row[0][0], 0, row[0]); self.assertLessEqual(row[-1][1], width, row[-1])
                for a, b in zip(row, row[1:]):
                    self.assertGreater(b[0] - a[1], 8, (a, b))

    def test_width_table_matches_the_font(self):
        try:
            from fontTools.ttLib import TTFont
        except ImportError:
            self.skipTest('fonttools가 있을 때만 검사한다')
        font = TTFont(town.SPRITES / 'display.woff2')
        for c, w in town.WIDTH.items():
            self.assertAlmostEqual(font['hmtx'][font.getBestCmap()[ord(c)]][0] / font['head'].unitsPerEm * 100, w, delta=.6, msg=c)

    def test_street_says_when_houses_are_left_out(self):
        for count, said in ((town.LOTS - 1, False), (town.LOTS, True)):
            rows = town.move_in([OWNER], [(f'u{k}', 'pink') for k in range(count)], '2026-12-24')
            for mobile in (False, True):
                self.assertEqual('만 보여요' in town.street(rows, False, mobile), said, (count, mobile))

    def test_street_shows_owner_and_newest(self):
        people = town.move_in([OWNER], [(f'u{k}', 'blue') for k in range(40)], '2026-12-24')
        svg = town.street(people, False, False)
        self.assertIn('>Seung-<', svg); self.assertIn('>Won-Yu<', svg); self.assertIn('>u39<', svg); self.assertNotIn('>u10<', svg); self.assertIn('41명', svg)

    def test_empty_land_stays_in_one_row(self):
        for count, mobile, lots in ((0, False, 8), (6, False, 8), (7, False, 16), (40, False, 16), (0, True, 4), (3, True, 8), (40, True, 16)):
            rows = town.move_in([OWNER], [(f'u{k}', 'pink') for k in range(count)], '2026-12-24')
            self.assertEqual(town.street(rows, False, mobile).count('<use href="#house-'), lots, (count, mobile))

    def test_every_season(self):
        self.assertEqual([town.season(f'2026-{m:02}-01') for m in (12, 2, 3, 5, 6, 8, 9, 11)],
                         ['winter'] * 2 + ['spring'] * 2 + ['summer'] * 2 + ['autumn'] * 2)
        for m in (1, 4, 7, 10):
            ET.fromstring(town.farm(calendar(end=date(2026, m, 9)), False, False)); ET.fromstring(town.street([OWNER], True, True, f'2026-{m:02}-09'))


class Save(unittest.TestCase):
    """임시 저장소 두 개로 실제 git을 돌린다."""
    def test_saves_and_reads_back(self):
        with tempfile.TemporaryDirectory() as folder:
            hub, work = Path(folder) / 'hub.git', Path(folder) / 'work'
            run = lambda *a, cwd=folder: subprocess.run(['git', '-c', 'init.defaultBranch=main', *a], cwd=cwd, check=True, capture_output=True, text=True).stdout
            run('init', '--bare', str(hub)); run('init', str(work)); run('remote', 'add', 'origin', str(hub), cwd=work)
            run('sparse-checkout', 'set', 'scripts', 'town/sprites', cwd=work)                       # Actions처럼 일부 폴더만 받은 상태
            path = work / town.STATE; path.parent.mkdir(parents=True)
            with mock.patch.object(town, 'ROOT', work):
                self.assertEqual(town.load_residents(['git']), ([OWNER], None))                      # 아직 브랜치가 없을 때
                people = town.move_in([OWNER], [('a', 'pink')], '2026-12-24')
                path.write_text(json.dumps(people)); (path.parent / 'farm-light.svg').write_text('농장')
                town.publish(['git'], [town.STATE, 'assets/activity/farm-light.svg'], None)
                saved, first = town.load_residents(['git']); self.assertEqual(saved, people)
                people = town.move_in(people, [('b', 'green')], '2026-12-25'); path.write_text(json.dumps(people))
                newest = town.publish(['git'], [town.STATE], first)                          # 거리만 저장해도 농장은 남는다
                self.assertEqual(run('show', town.BRANCH + ':assets/activity/farm-light.svg', cwd=hub), '농장')
                saved, second = town.load_residents(['git']); self.assertEqual(saved, people)
                self.assertEqual([newest, second], [run('rev-parse', town.BRANCH, cwd=hub).strip()] * 2)
                self.assertEqual(town.publish(['git'], [town.STATE], second), second)        # 바뀐 것이 없으면 커밋하지 않는다
                self.assertEqual(run('rev-list', '--count', town.BRANCH, cwd=hub).strip(), '2')
                path.write_text(json.dumps(town.move_in([OWNER], [('late', 'white')], '2026-12-26')))
                for stale in (first, None):                                                  # 그사이에 다른 실행이 저장했으면 덮어쓰지 않는다
                    with self.assertRaises(RuntimeError):
                        town.publish(['git'], [town.STATE], stale)
                self.assertEqual(town.load_residents(['git'])[0], people)

    def test_reads_joined_and_separate_pages(self):
        self.assertEqual(town.pages('[1, 2]\n[3]'), [1, 2, 3]); self.assertEqual(town.pages('[1][]'), [1]); self.assertEqual(town.pages('[]'), [])


class Letters(unittest.TestCase):
    def test_fonts_hold_every_letter_on_the_pictures(self):
        try:
            from fontTools.ttLib import TTFont
        except ImportError:
            self.skipTest('fonttools가 있을 때만 검사한다')
        drawn = set()
        many = [OWNER] + [{'login': f'user{k}', 'house': 'green', 'since': '2026-12-23'} for k in range(9)]
        for mobile in (False, True):
            pages = [town.farm(calendar(), False, mobile)] + [town.street(who, False, mobile, '2026-12-23') for who in ([OWNER], many)]
            for page in pages:
                drawn |= {c for node in ET.fromstring(page).iter() if node.tag.endswith('text') for c in ''.join(node.itertext())}
        for name in ('display', 'text'):
            held = TTFont(town.SPRITES / f'{name}.woff2').getBestCmap()
            self.assertEqual(sorted(c for c in drawn if ord(c) not in held), [], name)


RAW = f'https://raw.githubusercontent.com/{town.REPOSITORY}/'
README = f'<img src="{RAW}{town.BRANCH}/assets/activity/street-dark.svg"> <img src="{RAW}{town.BRANCH}/assets/activity/farm-dark.svg"> <img src="{RAW}main/assets/ui/head-street-m-day.svg">'


class Run(unittest.TestCase):
    """gh와 git을 흉내 내어 신청부터 답글까지 한 번에 돌린다."""
    def run_main(self, issues, publish=None, broken=lambda args: False, event='', single=None, away='', readme=README):
        calls = []

        def fake(args, *, env=None, input=None):
            calls.append(args)
            if broken(args):
                raise RuntimeError('흉내 낸 실패')
            if args[:3] == ['gh', 'api', 'graphql']:
                days = [{'date': d, 'contributionCount': c, 'contributionLevel': list(town.LEVELS)[lv]} for d, c, lv in calendar()['days']]
                return json.dumps({'data': {'user': {'contributionsCollection': {'contributionCalendar': {
                    'totalContributions': 5, 'weeks': [{'contributionDays': days}]}}}}})
            if args[-1].endswith('/contents/README.md?ref=main'):
                return json.dumps({'sha': 'old', 'content': base64.encodebytes(readme.encode()).decode()})
            if '/contents/README.md' in ' '.join(args):
                calls.append(['readme', json.loads(input)])
            if '--paginate' in args:
                return json.dumps(issues)
            if args[:2] == ['gh', 'api'] and args[-1] == f'repos/{town.REPOSITORY}/issues/{event}':
                return json.dumps(single)
            return ''
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); (root / 'hidden.txt').write_text(away)
            with mock.patch.object(town, 'command', fake), mock.patch.object(town, 'OUTPUT', root / 'x'), mock.patch.object(town, 'ROOT', root), \
                    mock.patch.object(town, 'HIDDEN', root / 'hidden.txt'), \
                    mock.patch.object(town, 'publish', publish or (lambda git, files, parent: calls.append(['published', *files]))), \
                    mock.patch.dict('os.environ', GITHUB_REPOSITORY=town.REPOSITORY, ISSUE=event), mock.patch.object(sys, 'argv', ['x', '--publish']), \
                    open(os.devnull, 'w') as quiet, mock.patch.object(sys, 'stderr', quiet), mock.patch.object(sys, 'stdout', quiet):
                try:
                    town.main()
                    calls.append(['ok'])
                except SystemExit:
                    calls.append(['red'])
                except RuntimeError:
                    calls.append(['failed'])
            state = root / 'x' / 'residents.json'
            return calls, json.loads(state.read_text()) if state.exists() else None

    def closed(self, calls):
        return [int(c[4].rsplit('/', 1)[1]) for c in calls if 'state=closed' in c]

    def said(self, calls):
        return {int(c[2].split('/')[-2]): c[4] for c in calls if len(c) > 4 and c[2].endswith('/comments')}

    def test_closes_only_applications_after_saving(self):
        calls, state = self.run_main([issue(), issue('버그 제보', 'kim', number=8), issue('입주 신청: 분홍 탑', 'lee', number=9)])
        self.assertEqual([r['login'] for r in state], [town.OWNER, 'octocat', 'lee'])
        saved = next(k for k, c in enumerate(calls) if c[0] == 'published')
        self.assertFalse(self.closed(calls[:saved])); self.assertEqual(self.closed(calls), [7, 9]); self.assertEqual(set(self.said(calls)), {7, 9})
        self.assertEqual(calls[-1], ['ok'])

    def written(self, calls):
        return [base64.b64decode(c[1]['content']).decode() for c in calls if c[0] == 'readme']

    def test_shows_the_new_street_right_away(self):
        """브랜치 주소의 그림은 몇 분 동안 옛것일 수 있어, 신청이 있으면 프로필과 답글이 방금 저장한 커밋의 그림을 가리킨다."""
        sha = 'a1' * 20
        calls, _ = self.run_main([issue(), issue('입주 신청: 이사 나가기', 'lee', number=8), issue('입주 신청: 성', 'kim', number=9)], lambda *_: sha)
        said = self.said(calls)
        for tail in ('dark', 'light'):
            self.assertIn(f'/{sha}/assets/activity/street-{tail}.svg', said[7])
        self.assertNotIn('10분', said[7]); self.assertNotIn('<img', said[8] + said[9]); self.assertEqual(calls[-1], ['ok'])
        self.assertEqual(self.written(calls), [README.replace(town.BRANCH + '/assets/activity/street-', sha + '/assets/activity/street-')])
        pinned = self.written(calls)[0]
        calls, _ = self.run_main([issue()], lambda *_: 'b2' * 20, readme=pinned)                  # 다음 신청은 앞 커밋을 새 커밋으로 바꾼다
        self.assertEqual(self.written(calls), [pinned.replace(sha, 'b2' * 20)])
        calls, _ = self.run_main([], lambda *_: 'c3' * 20, readme=pinned)                         # 신청이 없는 날에는 브랜치 주소로 돌아간다
        self.assertEqual(self.written(calls), [README])
        calls, _ = self.run_main([], lambda *_: 'c3' * 20)                                        # 이미 돌아가 있으면 main에 커밋하지 않는다
        self.assertFalse(self.written(calls)); self.assertEqual(calls[-1], ['ok'])

    def test_answers_even_if_the_profile_cannot_be_changed(self):
        calls, state = self.run_main([issue()], lambda *_: 'a1' * 20, broken=lambda a: 'PUT' in a)
        self.assertEqual(len(state), 2); self.assertEqual(self.closed(calls), [7]); self.assertIn('10분', self.said(calls)[7]); self.assertEqual(calls[-1], ['red'])

    def test_leaves_issue_open_when_saving_fails(self):
        def reject(git, files, parent):
            raise RuntimeError('push rejected')
        calls, _ = self.run_main([issue()], reject, event='7')
        self.assertEqual(calls[-1], ['failed']); self.assertFalse(self.closed(calls)); self.assertIn('다시 지을게요', self.said(calls)[7])
        early = lambda args: 'ls-remote' in args or '--paginate' in args                 # 신청 목록을 읽기도 전에 실패해도 알린다
        calls, _ = self.run_main([], broken=early, event='7', single=issue())
        self.assertEqual(calls[-1], ['failed']); self.assertFalse(self.closed(calls)); self.assertIn('다시 지을게요', self.said(calls)[7])
        calls, _ = self.run_main([], broken=early, event='7', single=issue('입주 신청서 문의'))
        self.assertFalse(self.said(calls))
        calls, _ = self.run_main([issue()], reject)                    # 매일 도는 갱신에서는 같은 말을 되풀이하지 않는다
        self.assertFalse(self.said(calls))

    def test_unknown_house_gets_choices(self):
        calls, state = self.run_main([issue('입주 신청: 금색 <성>')])
        self.assertEqual(state, [OWNER]); self.assertEqual(self.closed(calls), [7])
        self.assertIn('파란 집', self.said(calls)[7]); self.assertNotIn('금색', self.said(calls)[7])

    def test_one_failure_does_not_stop_the_rest(self):
        calls, state = self.run_main([issue(), issue(login='lee', number=9)], broken=lambda a: 'state=closed' in a and a[4].endswith('/7'))
        self.assertEqual(len(state), 3); self.assertEqual(self.closed(calls)[-1], 9); self.assertEqual(calls[-1], ['red'])
        calls, _ = self.run_main([issue(), issue(login='lee', number=9)], broken=lambda a: a[2:3] == [f'repos/{town.REPOSITORY}/issues/7/comments'])
        self.assertEqual(self.closed(calls), [9]); self.assertEqual(calls[-1], ['red'])          # 답하지 못한 신청은 닫지 않는다

    def test_street_survives_when_contributions_fail(self):
        calls, state = self.run_main([issue()], broken=lambda a: 'graphql' in a)
        files = next(c for c in calls if c[0] == 'published')
        self.assertEqual(len(state), 2); self.assertFalse([f for f in files if 'farm' in f or 'stats' in f]); self.assertEqual(self.closed(calls), [7]); self.assertEqual(calls[-1], ['red'])

    def test_an_application_redraws_only_the_street(self):
        calls, _ = self.run_main([issue()], event='7', broken=lambda a: 'graphql' in a)
        files = next(c for c in calls if c[0] == 'published')
        self.assertFalse([c for c in calls if 'graphql' in c]); self.assertFalse([f for f in files if 'farm' in f or 'stats' in f])
        self.assertEqual(self.closed(calls), [7]); self.assertEqual(calls[-1], ['ok'])

    def test_reads_the_issue_that_started_the_run(self):
        calls, state = self.run_main([], event='7', single=issue(state='open'))
        self.assertEqual(len(state), 2); self.assertEqual(self.closed(calls), [7])
        calls, state = self.run_main([], event='7', single=issue(state='closed'))
        self.assertEqual(state, [OWNER]); self.assertFalse(self.closed(calls))

    def test_hidden_people_are_closed_without_a_word(self):
        calls, state = self.run_main([issue()], away='# 메모\nOctoCat\n')
        self.assertEqual(state, [OWNER]); self.assertEqual(self.closed(calls), [7]); self.assertFalse(self.said(calls))


if __name__ == '__main__':
    unittest.main()
