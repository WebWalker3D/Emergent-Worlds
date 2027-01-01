"""Exercise the actual linked archive barrier and prospectively enabled domains."""
import json
import unittest
from unittest.mock import patch

import agency
import diplomacy
import foreign
import society
from test_civic import world


class ForeignTests(unittest.TestCase):
    def setUp(self):
        registry = patch.object(agency,'MODULES',{3:[foreign]})
        registry.start()
        self.addCleanup(registry.stop)
        self.states,self.people = {},{}
        for name,other,language in [('A','B','es'),('B','A','en')]:
            w,people = world()
            for p in people:
                p.update(town='Alderfall',coins=20)
            w.update(agency=dict(version=3,entries=[]),food=600)
            w['community']['councils']['Alderfall'].update(steward=1,court=True)
            diplomacy.register(w,name,[other])
            w['foreign'].update(language=language,contacts=[other])
            self.states[name],self.people[name] = w,people

    def relation(self,name):
        return self.states[name]['foreign'].get('relations',{}).get('A' if name=='B' else 'B',{})

    def menu(self,name,id):
        return foreign.options(self.states[name],self.people[name],self.people[name][id-1],'diplomacy')

    def shift(self,*requests):
        inbox = diplomacy.route(self.states)
        self.assertEqual(inbox,diplomacy.route(json.loads(json.dumps(self.states))))
        effects = {}
        for name,w in self.states.items():
            choices = {p['id']:dict(action='rest') for p in self.people[name]}
            for origin,id,action,text in requests:
                if origin!=name:
                    continue
                self.assertIn('f_'+action,self.menu(name,id))
                choices[id] = dict(action='f_'+action,speech=text,page='diplomacy')
            effects[name] = society.resolve(w,self.people[name],choices,incoming=inbox[name])[0]
        self.states,self.people = json.loads(json.dumps((self.states,self.people)))
        return effects

    def propose(self,text):
        self.shift(('A',1,'propose',text))
        self.shift()
        self.shift(('B',1,'accept',''))
        self.shift()

    def test_mission_and_quit(self):
        self.assertNotIn('f_propose',self.menu('A',2))
        self.propose('Mutual study.')
        for name in self.states:
            self.assertEqual(self.relation(name)['status'],'mission')
        self.propose('Visiting schools.')
        for name in self.states:
            self.assertEqual(self.relation(name)['status'],'federation')
        self.shift(('A',1,'quit',''))
        self.shift()
        self.assertEqual(self.relation('B')['status'],'independent')

    def test_dispute_tribunal_and_reconciliation(self):
        self.shift(('A',1,'dispute','Claim North Ridge.'))
        self.shift()
        self.assertTrue(self.relation('B')['dispute'])
        self.assertNotIn('f_visa',self.menu('A',2))
        self.propose('tribunal')
        self.shift(('A',1,'judge','settle'),('B',1,'judge','uphold'))
        self.shift()
        self.assertTrue(self.relation('A')['dispute'])
        self.propose('peace')
        self.assertNotIn('dispute',self.relation('A'))
        self.assertNotIn('dispute',self.relation('B'))

    def test_study(self):
        self.people['A'][1]['techniques'] = ['canals']
        self.shift(('B',3,'visa','Study'),('A',2,'lesson','Irrigation lessons'))
        self.shift()
        self.assertNotIn('f_study',self.menu('B',3))
        self.shift(('A',1,'grant',''),('B',3,'language',''))
        self.shift()
        self.shift(('B',3,'study',''))
        self.assertNotIn('techniques',self.people['B'][1])
        self.assertIn('canals',self.people['B'][2]['techniques'])
        self.assertNotIn('canals',self.states['B']['civ']['known'])

    def test_exhibit(self):
        self.states['A']['agency']['works'] = dict(catalog=dict(
            work1=dict(id='work1',owner=2,published=1,title='Dawn',text='One morning.')))
        self.shift(('A',2,'exhibit',''))
        self.shift()
        self.assertNotIn('morning',foreign.context(self.states['B'],self.people['B'][1],'diplomacy'))
        self.shift(('B',2,'language',''))
        self.assertIn('morning',foreign.context(self.states['B'],self.people['B'][1],'diplomacy'))
        self.shift(('B',2,'translate','Amanecer.'))
        self.assertIn('Amanecer.',foreign.context(self.states['B'],self.people['B'][2],'diplomacy'))

    def market(self):
        self.propose('Market.')
        self.states['A']['community']['shops']['2'] = dict(name='Crust',town='Alderfall',wage=0,shifts=0)
        self.shift(('A',2,'quote',''))
        for _ in range(3):
            self.shift()
        self.people['A'][1]['food'] = 2

    def test_matched(self):
        self.market()
        self.shift(('A',2,'ship',''),('B',3,'order',''))
        result = self.shift()
        self.assertIn('one ration',result['B'][3])
        self.assertIn('1 coin',result['A'][2])
        self.assertEqual(self.people['B'][2]['food'],1)

    def test_embargo_refunds(self):
        self.market()
        self.shift(('A',2,'ship',''),('B',3,'order',''))
        self.states['A']['foreign']['blocked'].append('B')
        result = self.shift()
        self.assertIn('refund',result['B'][3])
        self.assertIn('refund',result['A'][2])
        self.assertEqual(self.people['A'][1]['food'],1)
        self.assertEqual(self.people['B'][2]['food'],0)

    def test_unilateral(self):
        self.market()
        self.shift(('B',3,'order',''))
        result = self.shift()
        self.assertIn('refund',result['B'][3])
        self.assertEqual(self.people['B'][2]['food'],0)

    def test_legacy_boundary(self):
        self.states['A']['agency']['version'] = 2
        self.assertFalse(self.menu('A',1))
        self.shift()
        self.assertNotIn('relations',self.states['A']['foreign'])
