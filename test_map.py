"""Checks the map's pure logic in Node: recorded outcomes, layouts and walking routes."""
import json
from pathlib import Path
import shutil
import subprocess
import unittest

import frontier
import ecology
import justice
import naming
import progress
import society
import survival

WEB = Path(__file__).with_name('web')
NODE = shutil.which('node')
LOADER = """
const fs = require('fs'), vm = require('vm');
for (const name of ['pixels', 'layouts', 'actors', 'map'])
  vm.runInThisContext(fs.readFileSync(process.argv[1] + '/' + name + '.js', 'utf8'), {filename: name});
const out = {};
"""


def run(script, data=None):
    result = subprocess.run([NODE, '-e', LOADER + script + '\nconsole.log(JSON.stringify(out))',
                             str(WEB), json.dumps(data)], capture_output=True, text=True, timeout=280)
    if result.returncode:
        raise AssertionError(result.stderr[-3000:])
    return json.loads(result.stdout)


@unittest.skipUnless(NODE, 'Node is not installed')
class MapLogic(unittest.TestCase):
    def test_outcomes_follow_the_record(self):
        cases = [
            ('tend', 'Alderfall: all 6/6 jobs taken. No energy spent. No fallback chosen. Ate 1 ration.'),
            ('tend', 'Alderfall: all 6/6 jobs taken. Fallback forage: Foraged 1 personal ration at Orchards.'),
            ('tend', 'Produced 6 public food in Alderfall. Spent 15 energy. Ate from the pantry.'),
            ('talk', 'Fern Lin spoke to Omar Moss. Fern said “Hello.” Ate from the pantry.'),
            ('tend', 'Alderfall has no remaining jobs or storage space. No energy spent.'),
            ('rest', None),
        ]
        rows = run('out.rows = JSON.parse(process.argv[2]).map(([action, effect]) => Actors.outcome({action, effect}))',
                   cases)['rows']
        self.assertEqual([(r['action'], r['worked']) for r in rows],
                         [('tend', False), ('forage', True), ('tend', True), ('talk', True),
                          ('tend', False), ('rest', True)])
        self.assertEqual(rows[3]['partner'], 'Omar Moss')
        self.assertEqual(run("out.pose = Actors.pose('tend', false)")['pose'], 'wait')

    def test_every_action_has_a_pose(self):
        actions = (set(society.GATHER) | set(society.ROLES.values()) | frontier.ACTIONS | progress.ACTIONS
                   | ecology.ACTIONS | justice.ACTIONS | survival.ACTIONS | set(naming.ACTIONS)
                   | {'rest', 'vote', 'build', 'talk', 'seek', 'visit', 'steal', 'trade', 'share'})
        poses = run('out.poses = Object.fromEntries(JSON.parse(process.argv[2]).map(a => [a, Actors.POSES[a] || null]))',
                    sorted(actions))['poses']
        self.assertEqual([a for a, pose in poses.items() if not pose], [])

    def test_residents_take_sensible_places(self):
        people = [dict(id=i, name=f'P{i}', place='Commons', action='rest', effect='Rested.', age=30) for i in range(1, 101)]
        people[0].update(action='talk', effect='P1 spoke to P2. P1 said “Hi.”')
        people.append(dict(id=101, name='New', place='Commons', action='birth', effect='', age=0, born=8, parent=5))
        rows = run("""
const people = JSON.parse(process.argv[2]), plan = Pixels.finish(planTown({tick: 8}, 'Alderfall'));
const seats = Village.arrange(plan, people, new Map(), 8), again = Village.arrange(plan, people, seats, 9);
out.seats = Object.fromEntries([...seats].map(([id, s]) => [id, [s.x, s.y, s.pose, s.face]]));
out.next = Object.fromEntries([...again].map(([id, s]) => [id, [s.x, s.y, s.pose]]));
""", people)
        seats, later = rows['seats'], rows['next']
        self.assertEqual(len({tuple(s[:2]) for s in seats.values()}), 101)
        near = lambda a, b: abs(seats[a][0]-seats[b][0]) + abs(seats[a][1]-seats[b][1])
        self.assertLess(near('1', '2'), 60)
        self.assertEqual(seats['1'][3], 1 if seats['2'][0] >= seats['1'][0] else -1)
        self.assertEqual(seats['101'][2], 'cradle')
        self.assertLess(near('101', '5'), 60)
        self.assertEqual(later['101'][2], 'stand')
        moved = [i for i in seats if i not in ('1', '101') and seats[i][:2] != later[i][:2]]
        self.assertEqual(moved, [])

    def test_memorial_stays_in_view(self):
        out = run("""
out.hidden = []; out.moved = [];
for (const land of ['River', 'Plains', 'Forest', 'Mountains', 'Volcano', 'Snow', 'Coast']) {
  const world = {civ: {era: 1}, lands: {T: {biome: land, level: 6, founded: 1}}}, town = land === 'River' ? 'Alderfall' : 'T';
  const before = Pixels.finish(planTown(world, town)), plan = Pixels.finish(planTown({...world, graves: 60}, town));
  const {x, y} = plan.props.find(p => p.k === 'memorial'), same = p => p.k + p.x + ',' + p.y;
  for (const p of plan.props) if (!p.floor && Math.abs(p.x - x) < 56 && p.y > y - 30 && p.y < y + 56) out.hidden.push(land + ' ' + same(p));
  const now = new Set(plan.props.map(same));
  if (before.props.some(p => !now.has(same(p)))) out.moved.push(land);
}""")
        self.assertEqual(out, {'hidden': [], 'moved': []})

    def test_layouts_are_walkable(self):
        out = run("""
        const places = ['Orchards','Woodlands','Quarry','Market','Commons','Harbor'];
        out.problems = []; out.plans = 0;
        const check = (world, town, name) => {
          const plan = Pixels.finish(planTown(world, town));
          out.plans++;
          const bad = (x, y) => plan.blocked(x, y);
          for (const a of places) {
            if (!plan.places[a]) { out.problems.push(name + ' lacks ' + a); continue; }
            const spots = plan.spots(a, 'stand', 100);
            const unique = new Set(spots.map(s => s[0] + ',' + s[1]));
            if (unique.size !== 100) out.problems.push(name + ' ' + a + ' has ' + unique.size + ' spots');
            if (spots.some(([x, y]) => bad(x, y))) out.problems.push(name + ' ' + a + ' has a blocked spot');
            for (const kind of ['harvest', 'fish', 'log', 'mine', 'build']) {
              const work = plan.spots(a, kind, 40);
              if (work.length !== 40 || work.some(([x, y]) => bad(x, y))) out.problems.push(name + ' ' + a + ' ' + kind);
            }
            for (const b of places) if (a < b) {
              const from = spots[0], to = plan.spots(b, 'stand', 100)[99];
              const path = plan.route(from, to);
              if (!path) { out.problems.push(name + ' no route ' + a + ' to ' + b); continue; }
              for (let i = 2; i < path.length; i += 2) {
                const n = Math.ceil(Math.hypot(path[i] - path[i-2], path[i+1] - path[i-1]) / 3);
                for (let t = 0; t <= n; t++) {
                  const x = path[i-2] + (path[i] - path[i-2]) * t / n, y = path[i-1] + (path[i+1] - path[i-1]) * t / n;
                  if (bad(x, y)) { out.problems.push(name + ' route ' + a + ' to ' + b + ' blocked at ' + Math.round(x) + ',' + Math.round(y)); i = 1e9; break; }
                }
              }
            }
          }
        };
        const done = {progress: 0, goal: 24, level: 6};
        const projects = Object.fromEntries(['Irrigation','Breakwater','Tree nursery','Stoneworks','Granary','Bathhouse'].map(k => [k, done]));
        for (let era = 0; era <= 6; era++) check({civ: {era}, projects}, 'Alderfall', 'River era ' + era);
        for (const biome of ['Plains','Forest','Mountains','Volcano','Snow','Coast'])
          for (let level = 1; level <= 6; level++)
            check({civ: {era: 6}, lands: {T: {biome, level, founded: 1}}}, 'T', biome + ' level ' + level);
        """)
        self.assertEqual(out['problems'][:12], [])
        self.assertEqual(out['plans'], 43)


if __name__ == '__main__':
    unittest.main()
