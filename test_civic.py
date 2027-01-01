import json
import unittest
import civic
import society
import simulate


def world():
    w, people = society.genesis(ruleset=2)
    people = people[:8]
    settle(w, people, {})
    w['civ'].update(era=4, known={'grid': {'tick':1,'pid':1}})
    for p in people:
        p.update(energy=90, age=25, coins=5)
    return w, people


def settle(w, people, picks):
    choices = {p['id']: dict(action=picks.get(p['id'],'rest'), speech='Club')
               for p in people if not p.get('died')}
    return society.resolve(w, people, choices, enable=True, registry=True,
                           expansion=True, survival='life' not in w, employment=True, community=True)


class CivicTests(unittest.TestCase):
    def test_promise_requires_real_work(self):
        w, people = world()
        p = people[0]
        self.assertIn('pledge', society.options(w, people, p))
        settle(w, people, {p['id']:'pledge'})
        w, people = json.loads(json.dumps([w, people]))
        self.assertIn('promised', civic.context(w, people[0]))
        settle(w, people, {p['id']:'generate'})
        self.assertEqual(w['community']['recent'][-1]['status'], 'fulfilled')
        self.assertEqual(people[0]['reputation']['reliability'], 2)
        self.assertEqual(w['community']['metrics']['generated'], 14)

    def test_breach(self):
        w, people = world()
        settle(w, people, {1:'pledge'})
        for _ in range(4):
            settle(w, people, {})
        self.assertEqual(w['community']['recent'][-1]['status'], 'broken')

    def test_club(self):
        w, people = world()
        settle(w, people, {1:'organize'})
        settle(w, people, {1:'fund', 2:'enroll'})
        settle(w, people, {1:'request'})
        self.assertIn('accept', society.options(w, people, people[1]))
        settle(w, people, {2:'accept'})
        balance = people[1]['coins']
        settle(w, people, {2:'generate'})
        self.assertEqual(people[1]['coins'], balance+1)
        self.assertFalse(w['community']['agreements'])

    def test_prompt(self):
        w, people = world()
        settle(w, people, {1:'notice'})
        r = simulate.prepare(w, people, people[1], [], 0)
        self.assertIn('Club', r['body']['prompt'])
        self.assertIn('generate', r['options'])
