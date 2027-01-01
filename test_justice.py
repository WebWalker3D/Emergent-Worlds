"""Use only offered actions to establish a court and decide contested cases."""
import json
import unittest

import justice
import simulate
import society
from test_civic import settle, world


class JusticeTests(unittest.TestCase):
    def setUp(self):
        self.w,self.people=world()
        justice.begin(self.w)
        for p in self.people:
            p.update(place='Commons',coins=2)
        self.w['food']=500

    def offered(self,pid):
        return society.options(self.w,self.people,self.people[pid-1])

    def advance(self,picks=None):
        settle(self.w,self.people,picks or {})

    def choose(self,action):
        for _ in range(30):
            for p in self.people:
                if action in self.offered(p['id']):
                    self.advance({p['id']:action})
                    return
            self.advance()
        self.fail('Never offered '+action)

    def hearing(self):
        c=self.w['community']
        self.assertFalse(c['councils']['Alderfall'].get('court'))
        self.choose('court_motion')
        self.advance({1:'aye',2:'aye',3:'nay'})
        for _ in range(7):
            self.advance()
        self.assertTrue(c['councils']['Alderfall']['court'])
        for _ in range(30):
            self.choose('pickpocket')
            self.assertEqual(sum(p['coins'] for p in self.people),16)
            if c['cases']:
                break
        k,r=next(iter(c['cases'].items()))
        self.assertEqual(r['loss'],'1 coin')
        self.assertNotIn('filed',r)
        self.advance({r['victim']:'complain'})
        self.advance({r['actor']:'defend'})
        self.advance()
        self.w,self.people=json.loads(json.dumps([self.w,self.people]))
        self.assertNotIn('uphold',self.offered(r['actor']))
        self.assertNotIn('dismiss',self.offered(r['victim']))
        jurors=[p['id'] for p in self.people if 'uphold' in self.offered(p['id'])]
        msg=simulate.prepare(self.w,self.people,self.people[jurors[0]-1],[],0)['body']['prompt']
        self.assertIn("Reply: 'Club'",msg)
        return k,r['actor'],r['victim'],jurors

    def test_voluntary_payment(self):
        k,actor,victim,jurors=self.hearing()
        self.advance({jurors[0]:'uphold',jurors[1]:'uphold'})
        self.assertNotIn('dismiss',self.offered(jurors[0]))
        for _ in range(4):
            self.advance()
        self.assertEqual(self.w['community']['cases'][k]['stage'],'upheld')
        before=self.people[victim-1]['coins']
        self.advance()
        self.assertEqual(before,self.people[victim-1]['coins'])
        self.advance({actor:'compensate'})
        self.assertEqual(before+1,self.people[victim-1]['coins'])
        self.assertEqual(self.w['community']['justice']['closed'][-1]['outcome'],'paid')

    def test_tie_and_dismissal(self):
        for vote,outcome in [('uphold','no ruling'),('dismiss','dismissed')]:
            with self.subTest(outcome=outcome):
                self.setUp()
                k,actor,victim,jurors=self.hearing()
                self.advance({jurors[0]:vote,jurors[1]:'dismiss'})
                for _ in range(4):
                    self.advance()
                self.assertFalse(self.w['community']['cases'])
                self.assertEqual(self.w['community']['justice']['closed'][-1]['outcome'],outcome)
