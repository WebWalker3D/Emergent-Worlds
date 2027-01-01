"""Exercise opt-in passage via real turn settlement, two independent saves and replay."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout
import io
import json
import re
import sqlite3
import unittest
from unittest.mock import patch

import archive
import diplomacy
import migration
import observer
import simulate
from test_civic import world
import worlds


class MigrationTests(unittest.TestCase):
    def setUp(self):
        for k in ('COMMUNITY','RESIDENT_LANGUAGE','OLLAMA_URL'):
            self.addCleanup(setattr,simulate,k,getattr(simulate,k))
        self.addCleanup(setattr,archive,'MODEL',archive.MODEL)
        simulate.OLLAMA_URL = None
        self.pool = ThreadPoolExecutor(2)
        self.addCleanup(self.pool.shutdown)
        self.dbs = {}
        self.models = dict(A=('A','en'),B=('B','es'))
        self.orders = {}
        for obj in (patch('agency.VERSION',4),patch('simulate.infer',side_effect=self.infer),redirect_stdout(io.StringIO())):
            obj.__enter__()
            self.addCleanup(obj.__exit__,None,None,None)

    def start(self,clash=False,full=False,asset=False,extinct=None):
        for name,other in [('A','B'),('B','A')]:
            w,people = world()
            # Synthetic fixtures only. Make the test worlds active at their
            # first saved frame, then use real prompts and archive writes.
            w.update(tick=0,agency=dict(version=4,entries=[]),food=450)
            for p in people:
                p.update(town='Alderfall',domain='diplomacy')
            diplomacy.register(w,name,[other])
            w['foreign']['contacts'] = [other]
            w['community']['councils']['Alderfall']['steward']=1
            if name=='A':
                migrant = people[1]
                if not clash:
                    migrant.update(name='Unique Resident',original_name='Unique Resident')
                if asset:
                    migrant['savings']=2
                migrant.update(_goals=dict(goal='private-boundary'),relationships={'3':28},
                               houseplant=dict(since=0,until=14))
            if name==extinct:
                for p in people:
                    if name=='A' and p['id']==2:
                        continue
                    p.update(birthday=6 if name=='A' else 5,lifespan=p['age']+1)
            if full and name=='B':
                w['life']['target']=len(people)
            db = sqlite3.connect(':memory:')
            db.row_factory = sqlite3.Row
            self.addCleanup(db.close)
            archive.initialize(db,lambda:(w,people))
            self.dbs[name] = db

    def infer(self,payload,aid,updates):
        body = payload['body']
        pid = int(re.search(r'#(\d+), age',payload['messages'][1]['content']).group(1))
        name = body['model']
        action = self.orders.get((name,pid),'rest')
        self.assertIn(action,payload['options'])
        d = dict.fromkeys(body['json_schema']['required'],'')
        d.update(action=action,reason='Testing')
        return dict(choices=[dict(message=dict(content=json.dumps(d)))]),d,None

    def advance(self,*orders):
        self.orders = {(name,id):'f_'+action for name,id,action in orders}
        worlds.advance(self.dbs,self.models,self.pool,1)
        for db in self.dbs.values():
            archive.initialize(db,worlds._no_genesis)

    def residents(self,name):
        db = self.dbs[name]
        return archive.residents(db,archive.latest(db)['tick'])

    def visa(self):
        self.advance(('A',2,'residency'))
        self.advance()
        self.advance(('B',1,'permit'))
        self.advance()

    def test_replay_interrupted_passage(self):
        self.start()
        self.visa()
        self.advance(('A',2,'emigrate'))
        self.assertEqual(len(self.residents('A')),7)
        departure = archive.residents(self.dbs['A'],5,include_dead=True)[1]
        self.assertEqual(departure['departed'],5)
        self.assertNotIn('private-boundary',json.dumps(observer.query(self.dbs['A'],'/api/world',{})))
        # Settle destination first then stop, resume and verify each history.
        snapshots = {n:archive.latest(db) for n,db in self.dbs.items()}
        incoming = worlds._route(snapshots)['B']
        self.orders = {}
        simulate.turn(self.dbs['B'],self.pool,incoming=incoming)
        self.advance()
        self.assertEqual([len(self.residents(n)) for n in self.dbs],[7,9])
        arrived = self.residents('B')[-1]
        self.assertEqual(arrived['id'],9)
        self.assertEqual(arrived['passport'],'A:2')
        self.assertEqual(arrived['overseas']['relationships'],{'3':28})
        self.assertEqual(arrived['relationships'],{})
        for field in ('coins','food','age','health','energy','_goals','name'):
            self.assertEqual(arrived[field],departure[field])
        self.assertTrue(arrived['_cross_memory'])
        self.assertEqual(arrived['houseplant']['until'],15)
        self.assertNotIn('private-boundary',json.dumps(observer.query(self.dbs['B'],'/api/world',{})))
        self.advance(('B',9,'naturalize'))
        self.advance(('B',1,'citizen'))
        self.assertEqual(self.residents('B')[-1]['citizenship'],'B')
        self.assertFalse(archive.latest(self.dbs['A'])['foreign']['travel']['held'])
        worlds.check(self.dbs)

    def test_refused_identity(self):
        self.start(clash=True)
        self.visa()
        self.advance(('A',2,'emigrate'))
        self.advance()
        self.assertEqual(len(self.residents('B')),8)
        self.advance()
        returned = self.residents('A')[1]
        self.assertEqual(returned['id'],2)
        self.assertEqual(returned['arrived'],7)
        self.assertNotIn('departed',returned)
        self.assertFalse(archive.latest(self.dbs['A'])['foreign']['travel']['held'])
        worlds.check(self.dbs)

    def test_population_limit(self):
        self.start(full=True)
        self.visa()
        self.advance(('A',2,'emigrate'))
        self.advance()
        self.advance()
        self.assertEqual([len(self.residents(n)) for n in self.dbs],[8,8])
        worlds.check(self.dbs)

    def test_no_asset_abandonment(self):
        self.start(asset=True)
        self.visa()
        self.advance(('A',2,'emigrate'))
        self.assertEqual(len(self.residents('A')),8)
        self.assertEqual(self.residents('A')[1]['savings'],2)
        self.assertFalse(archive.latest(self.dbs['A'])['foreign']['dispatches'])
        worlds.check(self.dbs)

    def test_refusal_after_last_compatriot_dies(self):
        self.start(clash=True,extinct='A')
        self.visa()
        self.advance(('A',2,'emigrate'))
        self.advance()
        self.assertFalse(self.residents('A'))
        self.advance()
        self.assertEqual([p['id'] for p in self.residents('A')],[2])
        self.assertEqual(len(self.residents('B')),8)
        worlds.check(self.dbs)

    def test_terminal_border_returns_traveler(self):
        self.start(extinct='B')
        self.visa()
        self.advance(('A',2,'emigrate'))
        self.assertFalse(self.residents('B'))
        self.advance()
        self.assertEqual(len(self.residents('A')),8)
        self.assertFalse(self.residents('B'))
        worlds.check(self.dbs)

    def test_inactive_without_unique_worlds(self):
        self.start()
        w = archive.latest(self.dbs['A'])
        w['agency']['version'] = 3
        self.assertFalse(migration.active(w))
        w['agency']['version'] = 4
        w['foreign']['neighbors'] = ['a']
        self.assertFalse(migration.active(w))
