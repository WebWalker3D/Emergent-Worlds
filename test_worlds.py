from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout
import io
import sqlite3
import unittest
from unittest.mock import patch

import archive
import diplomacy
import lab
import simulate
import test_records
import worlds


class Borders(unittest.TestCase):
    def test_exchanges(self):
        states = {}
        for name,other,resource in [('A','B','wood'),('B','A','stone')]:
            w, people = lab.scenario({},1)
            diplomacy.register(w,name,[other])
            diplomacy.act(w,{},people[0],'exchange',other+':'+resource,'',{},[],[])
            states[name] = w
        deliveries = diplomacy.route(states)
        self.assertEqual(deliveries['A'][0]['item'],'stone')
        self.assertEqual(deliveries['B'][0]['item'],'wood')
        states['B']['foreign']['blocked'].append('A')
        refunds = diplomacy.route(states)
        self.assertEqual(refunds['A'][0]['kind'],'return')
        self.assertEqual(refunds['A'][0]['item'],'wood')

    def test_restart_barrier_and_replay(self):
        dbs = {}
        for name in ['A','B']:
            db = sqlite3.connect(':memory:')
            db.row_factory = sqlite3.Row
            self.addCleanup(db.close)
            w,people = lab.scenario({'population':12},1)
            diplomacy.register(w,name,['B' if name=='A' else 'A'])
            archive.initialize(db,lambda:(w,people))
            dbs[name] = db
        models = {n:(n,'en') for n in dbs}
        def choose(payload,aid,updates):
            raw,d,error = test_records.fake(payload,aid,updates)
            if 'expedition' in payload['options']:
                d['action']='expedition'
                raw['choices'][0]['message']['content']=lab.json.dumps(d)
            return raw,d,error
        with patch.object(simulate,'COMMUNITY',True),patch.object(archive,'MODEL','A'), \
                patch.object(simulate,'RESIDENT_LANGUAGE','en'),patch('simulate.infer',side_effect=choose), \
                ThreadPoolExecutor(2) as pool, redirect_stdout(io.StringIO()):
            simulate.turn(dbs['A'],pool,incoming=[])
            worlds.advance(dbs,models,pool,7)
            worlds.check(dbs)
        for name,db in dbs.items():
            w=archive.latest(db)
            self.assertEqual(w['tick'],7)
            self.assertTrue(w['foreign']['contacts'])
