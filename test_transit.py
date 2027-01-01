import json
import unittest

import commerce
import council
import districts
import frontier
from test_civic import world
import transit


class Travel(unittest.TestCase):
    def setUp(self):
        self.w,self.people = world()
        self.w.update(agency={'version':2},wood=40,stone=40,weather='Clear')
        self.w['lands']['Highwater'].update(founded=1,capacity=8,level=1)
        districts.sync(self.w)
        council.sync(self.w)
        self.people[-1]['town']='Highwater'
        self.messages = {p['id']:[] for p in self.people}
        self.events,self.links = [],[]

    @property
    def state(self):
        return self.w['agency']['transit']

    def menu(self,i):
        return transit.options(self.w,self.people,self.people[i-1],'travel')

    def pick(self,i,a,text='',target=None,blocked=False):
        if target is None:
            self.assertIn(a,self.menu(i))
            target = self.menu(i)[a][1]
        by_id = {p['id']:p for p in self.people}
        detail = transit.act(self.w,by_id,by_id[i],a,target,dict(speech=text),
                             self.messages,self.events,self.links)
        self.assertEqual(detail.startswith('Blocked:'),blocked,detail)

    def advance(self,n=1):
        for _ in range(n):
            self.w['tick'] += 1
            districts.finish(self.w,self.people,self.messages,self.events)
            transit.finish(self.w,self.people,self.messages,self.events)
            self.w,self.people = json.loads(json.dumps([self.w,self.people]))
            self.w['employment'] = {}

    def test_walk_work_return(self):
        self.pick(1,'t_walk_6')
        self.pick(2,'t_walk_6')
        self.assertEqual(self.people[0]['energy'],80)
        self.assertEqual(self.people[0]['town'],'Alderfall')
        self.assertEqual(set(transit.restrict(self.w,self.people[0],
                         dict(rest=('',None),talk=('',2),migrate=('',None),note_important=('',None)))),
                         {'rest','note_important'})
        self.assertFalse(transit.restrict(self.w,self.people[3],dict(share=('',1))))
        leg = self.state['passengers']['1']
        self.advance(leg['arrival']-self.w['tick'])
        self.assertEqual(self.state['passengers']['1']['status'],'visiting')
        target = self.menu(2)['t_work'][1]
        before = self.w['food']
        self.pick(1,'t_work')
        self.pick(2,'t_work',target=target,blocked=True)
        self.assertEqual(self.w['food'],before+9)
        self.assertEqual(self.people[1]['energy'],80)
        self.assertEqual(self.w['employment']['Highwater']['filled'],1)
        self.assertEqual(self.w['employment']['Highwater']['jobs'],1)
        self.assertEqual(frontier.production_block(self.w,'Highwater')[0],'jobs')
        self.pick(1,'t_walk_0')
        self.advance(7)
        self.assertNotIn('1',self.state['passengers'])
        self.assertEqual(self.people[0]['town'],'Alderfall')
        self.assertEqual(len(self.state['recent']),3)

    def test_rail_timetable(self):
        for t in self.w['community']['towns'].values():
            t['buildings']['Station']=dict(condition=10,built=1,builder=1)
        self.assertNotIn('t_ride_6',self.menu(1))
        self.w['civ']['known']['rail']={}
        self.pick(1,'t_ride_6')
        self.assertEqual(self.people[0]['coins'],3)
        self.assertEqual(self.w['community']['councils']['Alderfall']['funds'],2)
        self.advance()
        self.assertNotIn('t_ride_6',self.menu(2))
        self.advance()
        self.assertEqual(self.state['passengers']['1']['status'],'visiting')
        self.assertIn('t_ride_0',self.menu(1))

    def test_owner_fare_race_and_capacity(self):
        self.pick(1,'t_open','Highwater')
        before = self.menu(2)['t_ride_6'][1]
        self.pick(1,'t_price','2')
        self.pick(2,'t_ride_6',target=before,blocked=True)
        self.assertEqual(self.people[1]['coins'],5)
        for i in (2,3,4):
            self.pick(i,'t_ride_6')
        self.pick(5,'t_ride_6',blocked=True)
        self.assertEqual(self.people[4]['coins'],5)
        self.assertEqual(self.people[0]['coins'],9)
        self.assertEqual(len(self.links),3)
        self.people[0].update(died=1,will=7)
        self.advance()
        self.assertEqual(next(iter(self.state['lines'].values()))['owner'],7)

    def test_water_shipping_and_trade(self):
        self.pick(1,'t_port')
        self.pick(8,'t_port')
        c = self.w['community']
        c['towns']['Alderfall']['stock']['wood']=30
        self.pick(3,'t_ship')
        self.assertEqual(c['towns']['Alderfall']['stock']['wood'],10)
        self.pick(2,'t_ride_6')
        self.assertEqual(self.state['passengers']['2']['mode'],'ferry')
        self.advance(3)
        c = self.w['community']
        self.assertEqual(c['towns']['Highwater']['stock']['wood'],20)
        self.assertFalse(c['freight'])
        self.people[7]['food']=5
        self.people[1]['food']=0
        by_id = {p['id']:p for p in self.people}
        commerce.act(self.w,by_id,by_id[8],'ask',None,'2',self.messages,self.events,self.links)
        self.pick(2,'t_market')
        self.assertEqual(by_id[2]['food'],2)
        self.assertEqual(by_id[8]['coins'],7)
        self.assertEqual(by_id[2]['town'],'Alderfall')
