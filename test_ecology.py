"""Exercise real menus, settlement, competition, care and expiry."""
import json
import unittest

import ecology
import society
from test_civic import world, settle


class EcologyTests(unittest.TestCase):
    def setUp(self):
        self.w,self.ps = world()
        self.w.update(food=500,wood=50)
        for p in self.ps:
            p.update(food=6,town='Alderfall')
        self.assertFalse(ecology.ACTIONS.intersection(society.options(self.w,self.ps,self.ps[0])))
        ecology.finish(self.w,self.ps,{})
        self.stock = self.w['community']['wildlife']['Alderfall']
        self.stock.update(hare=2,dog=2,horse=2)

    def choose(self,key):
        for _ in range(6):
            if key in society.options(self.w,self.ps,self.ps[0]):
                return settle(self.w,self.ps,{1:key})[0][1]
            settle(self.w,self.ps,{})
        self.fail(key)

    def test_growing(self):
        self.choose('garden')
        self.choose('cultivate')
        self.w,self.ps = json.loads(json.dumps([self.w,self.ps]))
        p = self.ps[0]
        before = p['food']
        self.choose('reap')
        self.assertEqual(p['food'],before+4)
        self.assertFalse(p['garden']['grown'])
        self.choose('pot')
        p['energy']=20
        self.choose('water')
        self.assertGreater(p['energy'],40)
        for _ in range(12):
            settle(self.w,self.ps,{})
        self.assertNotIn('garden',p)
        self.assertNotIn('houseplant',p)

    def test_companions(self):
        self.choose('adopt')
        p = self.ps[0]
        p['energy']=15
        self.choose('play')
        self.assertGreater(p['energy'],40)
        p['food']=3
        self.choose('feed_animal')
        self.assertEqual(p['food'],1)
        self.choose('release_animal')
        self.assertNotIn('animal',p)
        p['food']=6
        self.choose('tame')
        self.assertEqual(p['animal']['species'],'horse')
        self.choose('haul')
        self.assertEqual(self.w['wood'],56)
        self.w['community']['councils']['Alderfall']['conservation']=True
        self.w['community']['towns']['Alderfall']['forest']=30
        self.assertNotIn('haul',society.options(self.w,self.ps,p))
        for _ in range(12):
            settle(self.w,self.ps,{})
        self.assertNotIn('animal',p)

    def test_last_hare(self):
        self.stock['hare']=1
        ids=[p['id'] for p in self.ps if 'hunt' in society.options(self.w,self.ps,p)]
        self.assertGreater(len(ids),1)
        effects=settle(self.w,self.ps,dict.fromkeys(ids,'hunt'))[0]
        self.assertEqual(sum('Hunted' in effects[i] for i in ids),1)
        self.assertEqual(sum('Nothing spent' in effects[i] for i in ids),len(ids)-1)
