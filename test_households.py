"""Exercise bound choices, delayed consent, scarcity, inheritance and replay."""
import json
import unittest

import households as h
from test_civic import world


class Households(unittest.TestCase):
    def setUp(self):
        self.w,self.people = world()
        self.w.update(agency={'version':2},wood=50,stone=50)
        self.db = {p['id']:p for p in self.people}
        for p in self.people:
            p.update(coins=10,food=3,town='Alderfall')
        self.messages = {k:[] for k in self.db}
        self.links,self.events = [],[]

    def choose(self,id,a,contact=None,text='',blocked=False):
        p = self.db[id]
        p['contact'] = contact
        key = 'h_'+a
        for domain in h.DOMAINS:
            menu = h.options(self.w,self.people,p,domain)
            self.assertLessEqual(len(menu),16)
            if key in menu:
                r = h.act(self.w,self.db,p,key,menu[key][1],dict(speech=text),
                          self.messages,self.events,self.links)
                self.assertEqual(r.startswith('Blocked:'),blocked,r)
                return r
        self.fail('Missing menu entry '+key)

    def settle(self):
        self.w['tick'] += 1
        h.finish(self.w,self.people,self.messages,self.events)
        self.w,self.people = json.loads(json.dumps([self.w,self.people]))
        self.db = {p['id']:p for p in self.people}
        self.s = self.w['agency']['households']

    def offer(self,kind,source=1,recipient=2):
        self.choose(source,kind,recipient)
        self.settle()
        self.choose(recipient,'accept',source)
        self.settle()

    def test_eligibility(self):
        p,q = self.people[:2]
        p['contact'] = q['id']
        for k,v in (('age',17),('guardian',1),('parent',1),('adoptive_parent',1),('single',True)):
            prior = q.get(k)
            q[k] = v
            self.assertNotIn('h_date', h.options(self.w,self.people,p,'family'))
            q[k] = prior
        q.update(age=10,guardian=1)
        self.offer('adopt')
        self.assertIsNone(self.db[2]['parent'])
        self.assertEqual(self.db[2]['adoptive_parent'],1)
        self.assertEqual(h.heir_id(self.db[1],self.db),2)

    def test_friendships_and_privacy(self):
        self.offer('friend')
        self.offer('best')
        self.choose(1,'feeling',2,'rivalry')
        self.choose(2,'confide',1,'private content')
        self.assertNotIn('private content',str([self.messages,self.links,self.w]))
        self.assertIn('private content',h.context(self.w,self.db[1],'relationships'))
        self.assertNotIn('private content',h.context(self.w,self.db[1],'homes'))
        self.assertNotIn('rivalry',self.db[2]['_feelings']['1'])
        self.assertEqual(self.db[1]['_feelings']['2']['rivalry'],1)
        self.choose(1,'estrange',2)
        self.assertFalse(self.db[2]['friends'])
        self.assertFalse(self.db[1]['best'])

    def test_mutual_consent(self):
        self.choose(1,'date',2)
        self.settle()
        self.choose(2,'decline',1)
        self.settle()
        self.assertNotIn('partner',self.db[1])
        self.choose(1,'date',2)
        self.settle()
        self.choose(2,'accept',1)
        self.choose(1,'withdraw',2)
        self.settle()
        self.assertNotIn('partner',self.db[2])
        self.offer('date')
        self.assertEqual(self.db[1]['partner'],2)
        self.offer('marry')
        self.assertEqual(self.db[2]['union_status'],'married')
        self.choose(2,'separate',1)
        self.settle()
        self.offer('reconcile')
        self.choose(2,'split',1)
        self.assertNotIn('partner',self.db[1])
        self.assertNotIn('partner',self.db[2])

    def test_competing_dates(self):
        self.choose(1,'date',2)
        self.choose(2,'date',3)
        self.settle()
        self.choose(2,'accept',1)
        self.choose(3,'accept',2)
        self.settle()
        self.assertEqual(sum('partner' in p for p in self.people),2)

    def test_scarce_inputs(self):
        self.w['wood'] = 4
        self.choose(1,'build')
        msg = h.act(self.w,self.db,self.db[2],'h_build',None,{},self.messages,self.events,self.links)
        self.assertTrue(msg.startswith('Blocked:'))
        self.assertEqual(self.w['wood'],0)
        self.assertEqual(self.w['stone'],46)

    def test_lease_and_sale(self):
        self.choose(1,'build')
        self.settle()
        k = self.db[1]['house']
        self.offer('lease')
        self.assertEqual(self.db[2]['house'],k)
        self.choose(2,'rent')
        self.assertEqual(self.db[1]['coins'],12)
        self.choose(1,'store')
        self.choose(2,'take')
        self.assertEqual((self.db[1]['food'],self.db[2]['food']),(2,4))
        self.choose(1,'furnish',text='chair')
        self.choose(1,'list')
        self.settle()
        self.choose(3,'buy')
        self.assertEqual(self.s['homes'][k]['owner'],3)
        self.assertEqual(self.db[1]['coins'],18)
        self.assertEqual(self.db[3]['coins'],4)
        for _ in range(28):
            self.settle()
        self.assertNotIn('house',self.db[2])
        self.assertIn('house',self.db[1])
        self.choose(1,'repair')
        self.assertEqual(self.s['homes'][k]['condition'],100)

    def test_disputed_estate(self):
        self.choose(1,'build')
        self.settle()
        k = self.db[1]['house']
        self.choose(1,'carve',text='Ring')
        self.settle()
        self.choose(1,'will',2)
        self.db[1].update(children=[3],died=self.w['tick']+1)
        self.settle()
        self.assertEqual(self.s['homes'][k]['owner'],2)
        self.assertEqual(self.db[2]['keepsakes'],list(self.s['items']))
        self.choose(3,'contest')
        self.choose(2,'concede')
        self.assertEqual(self.db[3]['titles'],[k])
        self.choose(2,'give_item',4)
        self.assertEqual(next(iter(self.s['items'].values()))['owner'],4)

    def test_unclaimed_estate(self):
        self.choose(1,'carve',text='Etching')
        self.settle()
        self.choose(1,'build')
        self.db[1].update(died=self.w['tick']+1)
        self.settle()
        self.choose(2,'claim')
        self.choose(3,'collect')
        self.assertEqual(len(self.db[2]['titles']),1)
        self.assertEqual(len(self.db[3]['keepsakes']),1)

    def test_wager_and_recreation(self):
        self.offer('wager')
        self.assertEqual(sorted([self.db[1]['coins'],self.db[2]['coins']]),[9,11])
        self.choose(1,'invent',text='Guess a color')
        self.settle()
        self.offer('game')
        self.assertIn('Guess a color',str(self.s['stories']))
        self.choose(2,'angle')
        self.assertEqual(self.db[2]['energy'],85)
        self.assertEqual(self.db[2]['food'],3)

    def test_no_initial_households(self):
        before = json.loads(json.dumps(self.people))
        self.settle()
        self.assertEqual(self.people,before)
        self.assertFalse(self.s['homes'])
        self.assertFalse(self.s['items'])

    def test_v4_gate(self):
        for version in (2,3):
            self.w['agency']['version'] = version
            base = self.db[1]
            actions = set().union(*(h.options(self.w,self.people,base,d) for d in h.DOMAINS))
            self.assertFalse(actions & {'h_'+x for x in h.EXTRA})
            self.settle()
            self.assertEqual(set(self.s),{'homes','items','offers','stories'})

    def test_housing_assistance(self):
        self.w['agency']['version'] = 4
        self.w['weather'] = 'Storm'
        capacity = self.w['lands']['Alderfall']['capacity']
        self.choose(1,'build')
        self.choose(2,'independent')
        self.settle()
        self.assertEqual(self.db[2]['energy'],87)
        self.choose(2,'housing_request')
        self.settle()
        self.assertIn('#2 seeks',h.context(self.w,self.db[1],'homes'))
        self.offer('room')
        self.assertNotIn('unsheltered',self.db[2])
        self.assertNotIn('housing_request',self.db[2])
        self.assertEqual(self.w['lands']['Alderfall']['capacity'],capacity)
        self.choose(2,'move_out')
        self.settle()
        self.choose(2,'independent')
        self.settle()
        self.choose(2,'lodging')
        self.assertNotIn('unsheltered',self.db[2])

    def test_locked_food(self):
        self.w['agency']['version'] = 4
        self.choose(1,'build')
        self.settle()
        self.offer('room')
        self.choose(2,'locker')
        self.settle()
        self.assertNotIn('h_take',h.options(self.w,self.people,self.db[1],'homes'))
        self.assertEqual(self.db[2]['food'],2)
        self.choose(2,'move_out')
        self.settle()
        self.choose(2,'retrieve')
        self.assertEqual(self.db[2]['food'],3)
        self.assertNotIn('_vault',self.db[2])
        self.choose(1,'locker')
        self.db[1].update(will=3,died=self.w['tick']+1)
        self.settle()
        self.assertEqual(self.db[3]['food'],4)
        self.assertEqual(self.s['homes'][self.db[3]['titles'][0]]['sealed'],0)

    def test_extended_family(self):
        self.w['agency']['version'] = 4
        self.db[1]['parent']=8
        self.db[2].update(parent=8,age=14)
        self.db[3]['parent']=8
        self.choose(1,'kin_invite')
        self.settle()
        self.choose(2,'kin_join')
        self.choose(3,'kin_decline')
        self.settle()
        self.assertEqual(next(iter(self.s['circles'].values()))['attendance'],[1,2])
        self.choose(1,'kin_support',2)
        self.assertEqual([self.db[i]['food'] for i in (1,2)],[2,4])
        self.settle()
        for _ in range(7):
            self.settle()
        self.assertFalse(self.s['circles'])

    def test_contact_boundaries(self):
        self.w['agency']['version'] = 4
        self.choose(1,'distance',2)
        self.settle()
        self.db[2]['contact']=1
        self.assertNotIn('h_date',h.options(self.w,self.people,self.db[2],'family'))
        self.choose(1,'resume',2)
        self.settle()
        self.assertIn('h_date',h.options(self.w,self.people,self.db[2],'family'))
        self.choose(2,'challenge',1,'Beat my time')
        self.assertEqual(self.db[2]['_feelings']['1']['rivalry'],1)
        self.assertNotIn('_feelings',self.db[1])

    def test_team_sport(self):
        self.w['agency']['version'] = 4
        self.choose(1,'cup',text='Sprint relay')
        self.settle()
        self.choose(2,'red')
        self.choose(3,'blue')
        self.choose(4,'watch')
        self.choose(5,'vacation')
        self.settle()
        self.choose(2,'score')
        self.choose(3,'practice')
        self.choose(5,'outing')
        self.settle()
        self.choose(3,'score')
        self.choose(5,'return_work')
        for _ in range(6):
            self.settle()
        m = self.s['results'][-1]
        self.assertIn(m['outcome'],('red','blue','tie'))
        self.assertEqual(m['rounds'],2)
        self.assertEqual(m['audience'],[4])
        self.assertFalse(self.s['meets'])
        self.assertNotIn('vacation',self.db[5])
        self.assertEqual(self.db[3]['energy'],80)

    def test_no_fabricated_winner(self):
        self.w['agency']['version'] = 4
        self.choose(1,'cup',text='Open sports')
        for _ in range(9):
            self.settle()
        self.assertEqual(self.s['results'][0]['outcome'],'no contest')
