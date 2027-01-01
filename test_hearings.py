"""Court findings are votes on available claims, never automatic truth."""
import json
import unittest

import hearings as j
import observer
from test_civic import world


class HearingTests(unittest.TestCase):
    def setUp(self):
        self.w,self.people = world()
        self.w['agency'] = {}
        for p in self.people:
            p.update(coins=4,food=4,town='Alderfall')
        self.events = []
        self.messages = {p['id']:[] for p in self.people}
        self.refresh()

    def refresh(self):
        self.db = {p['id']:p for p in self.people}
        self.court = self.w['community']['councils']['Alderfall']
        self.s = self.w['agency'].get('hearings',{})

    def menu(self,pid,contact=None):
        p = self.db[pid]
        p['contact'] = contact
        out = {}
        for d in j.DOMAINS:
            out.update(j.options(self.w,self.people,p,d))
            self.assertLessEqual(len(j.context(self.w,p,d)),250)
        return out

    def choose(self,pid,a,contact=None,text='Statement'):
        key = 'j_'+a
        menu = self.menu(pid,contact)
        self.assertIn(key,menu)
        r = j.act(self.w,self.db,self.db[pid],key,menu[key][1],
                  dict(speech=text),self.messages,self.events,[])
        self.assertFalse(r.startswith('Blocked:'),r)

    def advance(self,n=1):
        for _ in range(n):
            self.w['tick'] += 1
            j.finish(self.w,self.people,self.messages,self.events)
            self.w,self.people = json.loads(json.dumps([self.w,self.people]))
            self.refresh()

    def code(self):
        self.court['court'] = True
        self.choose(1,'propose')
        self.advance()
        self.choose(2,'yes')
        self.choose(3,'yes')
        self.advance(6)
        self.assertEqual(self.s['codes']['Alderfall']['adopted'],self.w['tick'])

    def test_prospective(self):
        self.assertNotIn('j_propose',self.menu(1))
        self.choose(1,'demand',2,'Concealed text')
        self.advance()
        self.choose(2,'refuse')
        self.advance()
        self.code()
        self.assertNotIn('j_report',self.menu(2))
        self.assertNotIn('Concealed text',json.dumps(observer.public(self.people)))
        self.assertEqual(self.db[2]['coins'],4)

    def test_evidence(self):
        self.code()
        self.court.update(steward=3,funds=5)
        self.choose(3,'divert')
        self.advance()
        self.assertEqual(self.court['funds'],4)
        self.assertNotIn('j_report',self.menu(2))
        self.choose(2,'audit')
        self.advance()
        self.assertNotIn('j_report',self.menu(4))
        self.choose(2,'report')
        self.advance()
        c = next(iter(self.s['cases'].values()))
        self.assertEqual(c['actor'],3)
        self.assertIn('Ledger',c['document'])
        self.choose(3,'answer')
        self.choose(5,'testify')
        self.advance(3)
        self.assertNotIn('j_convict',self.menu(3))
        self.assertNotIn('j_convict',self.menu(2))
        self.choose(4,'acquit')
        self.choose(6,'acquit')
        self.advance(4)
        self.assertEqual(self.s['closed'][-1]['outcome'],'acquitted')
        self.assertNotIn('j_report',self.menu(2))

    def wrongful(self):
        self.code()
        self.choose(1,'allege',2,'I accuse without proof')
        self.advance(4)
        self.choose(3,'convict')
        self.choose(4,'convict')
        self.advance(4)
        self.assertEqual(next(iter(self.s['cases'].values()))['stage'],'review')
        self.assertEqual(self.db[2]['coins'],4)

    def test_appeal(self):
        self.wrongful()
        self.choose(2,'appeal',text='Appeal')
        self.advance(4)
        self.choose(6,'acquit')
        self.choose(7,'acquit')
        self.advance(4)
        self.assertEqual(self.s['closed'][-1]['outcome'],'reversed')
        self.assertEqual(self.db[2]['coins'],4)

    def test_financial_conservation(self):
        self.wrongful()
        self.advance(3)
        self.assertEqual((self.court['funds'],self.db[2]['coins']),(1,3))
        self.choose(2,'repay')
        self.assertEqual((self.db[1]['coins'],self.db[2]['coins']),(5,2))
        self.assertEqual(self.db[2]['reputation']['accountability'],0)

    def test_pardon_and_service(self):
        self.wrongful()
        self.court['steward'] = 3
        self.choose(3,'pardon')
        self.assertEqual(self.s['closed'][-1]['outcome'],'pardoned')
        self.wrongful_again()

    def wrongful_again(self):
        self.choose(1,'allege',2)
        self.advance(4)
        self.choose(3,'convict')
        self.choose(4,'convict')
        self.advance(7)
        town = self.w['community']['towns']['Alderfall']
        town['forest'] = 50
        self.choose(2,'service')
        self.assertEqual(town['forest'],51)
        self.assertEqual(self.s['closed'][-1]['outcome'],'community service')

    def test_contract(self):
        self.code()
        self.choose(1,'forge')
        self.advance()
        self.choose(1,'advance',2)
        self.advance()
        self.assertEqual(self.db[1]['_conduct'][-1]['kind'],'fraud')
        self.choose(2,'agree')
        self.advance()
        self.assertEqual((self.db[1]['coins'],self.db[2]['coins']),(5,3))
        self.choose(1,'breach')
        self.advance()
        self.choose(2,'report')
        self.assertIn('Delivery refused',next(iter(self.s['cases'].values()))['document'])

    def test_crew_and_trade(self):
        self.choose(1,'crew',2)
        self.advance()
        self.choose(2,'agree')
        self.advance()
        self.choose(1,'back')
        self.advance()
        self.assertEqual((self.db[1]['coins'],self.db[2]['coins']),(3,5))
        self.choose(2,'leave')
        self.advance()
        self.assertNotIn('_crew',self.db[1])
        self.choose(1,'offbook',2)
        self.advance()
        self.choose(2,'agree')
        self.assertEqual((self.db[1]['food'],self.db[2]['food']),(3,5))
        self.assertEqual((self.db[1]['coins'],self.db[2]['coins']),(4,4))

    def test_repeal(self):
        self.wrongful()
        self.court['court'] = False
        self.advance(4)
        self.assertEqual(self.db[2]['coins'],4)
        self.assertFalse(self.s['codes'])
        self.assertFalse(self.s['cases'])
