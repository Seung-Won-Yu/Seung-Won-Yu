"""python3 -m unittest scripts/test_update_town.py"""
import json, sys, tempfile, unittest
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
        for title in ('입주 신청: 금색 성', '입주 신청: ', '안녕하세요', '파란 집', None, 3,
                      '입주 신청: 파란 집"; rm -rf / #', '입주 신청: <script>alert(1)</script>', '입주 신청: $(id)'):
            self.assertIsNone(town.parse(issue(title)), title)

    def test_rejects_bad_accounts(self):
        for login in ('', '-a', 'a' * 40, 'a b', '<svg>', 'a&b', 'a/b', '../x', 'a\n', None):
            self.assertIsNone(town.parse(issue(login=login)), repr(login))
        self.assertIsNone(town.parse(issue(kind='Bot')))
        self.assertIsNone(town.parse(issue(pull_request={'url': 'x'})))
        self.assertIsNone(town.parse({'title': '입주 신청: 파란 집', 'user': None}))


class MoveIn(unittest.TestCase):
    def test_one_house_each(self):
        rows = town.move_in([OWNER], [('a', 'pink'), ('b', 'green'), ('A', 'white')], '2026-12-24')
        self.assertEqual([(r['login'], r['house']) for r in rows], [(town.OWNER, 'blue'), ('a', 'white'), ('b', 'green')])

    def test_leave(self):
        rows = town.move_in([OWNER], [('a', 'pink'), ('a', None), ('nobody', None), (town.OWNER, None)], '2026-12-24')
        self.assertEqual(rows, [OWNER])

    def test_keeps_owner_when_full(self):
        rows = town.move_in([OWNER], [(f'u{k}', 'blue') for k in range(town.KEEP + 50)], '2026-12-24')
        self.assertEqual((rows[0], len(rows), rows[-1]['login']), (OWNER, town.KEEP + 1, f'u{town.KEEP + 49}'))

    def test_state_is_checked_again(self):
        bad = [OWNER, {'login': '<b>', 'house': 'blue', 'since': '2026-01-01'}, {'login': 'ok', 'house': 'castle', 'since': '2026-01-01'}]
        self.assertEqual(town.valid_state(bad), [OWNER])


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

    def test_street_shows_owner_and_newest(self):
        people = town.move_in([OWNER], [(f'u{k}', 'blue') for k in range(40)], '2026-12-24')
        svg = town.street(people, False, False)
        self.assertIn('>Seung-<', svg); self.assertIn('>Won-Yu<', svg); self.assertIn('>u39<', svg); self.assertNotIn('>u10<', svg); self.assertIn('41명', svg)


class Run(unittest.TestCase):
    """gh와 git을 흉내 내어 신청부터 답글까지 한 번에 돌린다."""
    def run_main(self, issues, publish=None):
        calls = []

        def fake(args, *, env=None, input=None):
            calls.append(args)
            if args[:3] == ['gh', 'api', 'graphql']:
                days = [{'date': d, 'contributionCount': c, 'contributionLevel': list(town.LEVELS)[lv]} for d, c, lv in calendar()['days']]
                return json.dumps({'data': {'user': {'contributionsCollection': {'contributionCalendar': {
                    'totalContributions': 5, 'weeks': [{'contributionDays': days}]}}}}})
            if args[:2] == ['gh', 'api'] and '/issues?' in args[2]:
                return json.dumps(issues)
            return ''
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(town, 'command', fake), \
                mock.patch.object(town, 'OUTPUT', Path(folder) / 'x'), mock.patch.object(town, 'ROOT', Path(folder)), \
                mock.patch.object(town, 'publish', publish or (lambda git, files: calls.append('published'))), \
                mock.patch.dict('os.environ', GITHUB_REPOSITORY=town.REPOSITORY), mock.patch.object(sys, 'argv', ['x', '--publish']):
            try:
                town.main()
            except RuntimeError:
                calls.append('failed')
            state = Path(folder) / 'x' / 'residents.json'
            return calls, json.loads(state.read_text()) if state.exists() else None

    def test_closes_only_applications_after_saving(self):
        calls, state = self.run_main([issue(), issue('버그 제보', 'kim', number=8), issue('입주 신청: 분홍 탑', 'lee', number=9)])
        self.assertEqual([r['login'] for r in state], [town.OWNER, 'octocat', 'lee'])
        after = calls[calls.index('published') + 1:]
        touched = {c[c.index('gh') + 2] if c[2] != '-X' else c[4] for c in after}
        self.assertTrue(all('/issues/7' in t or '/issues/9' in t for t in touched)); self.assertEqual(len(after), 4)

    def test_leaves_issue_open_when_saving_fails(self):
        def broken(git, files):
            raise RuntimeError('push rejected')
        calls, _ = self.run_main([issue()], broken)
        self.assertEqual(calls[-1], 'failed'); self.assertFalse([c for c in calls if 'state=closed' in c])


if __name__ == '__main__':
    unittest.main()
