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

    def test_scheduled_barter_is_voluntary_and_conserves_cargo(self):
        states = {}
        for name,other in [('A','B'),('B','A')]:
            w,people = lab.scenario({'wood':50,'stone':50},1)
            diplomacy.register(w,name,[other])
            w['foreign']['contacts'].append(other)
            w["community"] = {"councils":{}}
            w["civ"] = {"known":{}}
            states[name] = w
        p = people[0]
        p["town"] = "Alderfall"
        p['energy']=100
        out = {}
        diplomacy.options(states['A'],people,p,out,{})
        diplomacy.act(states['A'],{},p,'quote_trade',out['quote_trade'][1],'',{},[],[])
        for w in states.values():
            self.assertEqual(w['wood'],50)
            w['tick']=2
        diplomacy.receive(states['B'],diplomacy.route(states)['B'],[])
        states = lab.json.loads(lab.json.dumps(states))
        for w in states.values():
            w['foreign']['dispatches']=[]
            w['tick']=3
            urgent={}
            diplomacy.options(w,people,p,{},urgent)
            diplomacy.act(w,{},p,'meet_trade',urgent['meet_trade'][1],'',{},[],[])
            w['tick']=4
            diplomacy.finish(w,people,{},[])
            self.assertFalse(w['foreign']['market'])
        inbox=diplomacy.route(states)
        for name,w in states.items():
            w['tick']=5
            diplomacy.receive(w,inbox[name],[])
        self.assertEqual((states['A']['wood'],states['A']['stone']),(46,54))
        self.assertEqual((states['B']['wood'],states['B']['stone']),(54,46))


class ExistingArchives(unittest.TestCase):
    """Owner links two independent local saves without forking either."""

    def setUp(self):
        from pathlib import Path
        import tempfile
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.cluster = self.root/'cluster'
        self.config = self.root/'links.json'
        self.plan,self.original = {},{}
        for field in ('COMMUNITY','RESIDENT_LANGUAGE','OLLAMA_URL','PARALLEL','RUN_SEED'):
            self.addCleanup(setattr,simulate,field,getattr(simulate,field))
        self.addCleanup(setattr,archive,'MODEL',archive.MODEL)
        simulate.COMMUNITY,simulate.OLLAMA_URL = True,None
        for name,count in [('First',3),('Next',1)]:
            path = self.root/(name+'.sqlite3')
            self.plan[name] = dict(archive=str(path),model=archive.MODEL,
                                   backend='llama.cpp',language='en' if name=='First' else 'es')
            db = sqlite3.connect(path)
            db.row_factory = sqlite3.Row
            try:
                archive.initialize(db,lambda:lab.scenario({'population':12},count))
                with patch('simulate.infer',side_effect=test_records.fake),ThreadPoolExecutor(2) as pool,redirect_stdout(io.StringIO()):
                    for _ in range(count):
                        self.assertTrue(simulate.turn(db,pool))
                self.original[name] = self.history(db,count)
            finally:
                db.close()
        self.config.write_text(lab.json.dumps(self.plan),encoding='utf8')

    @staticmethod
    def history(db,tick):
        return [tuple(row) for table in ('worlds','frames','attempts','ledger')
                for row in db.execute('SELECT * FROM '+table+' WHERE tick<=? ORDER BY rowid',(tick,))]

    def run_cli(self,*args):
        import sys

        def choose(payload,aid,updates):
            raw,d,error = test_records.fake(payload,aid,updates)
            if 'expedition' in payload['options']:
                d['action']='expedition'
                raw['choices'][0]['message']['content']=lab.json.dumps(d)
            return raw,d,error

        with patch.object(sys,'argv',['worlds.py',str(self.cluster),*map(str,args)]), \
                patch('simulate.infer',side_effect=choose),redirect_stdout(io.StringIO()):
            worlds.main()

    def test_split_link_restart_and_local_calendar(self):
        from contextlib import closing
        original = simulate.turn
        calls = []
        def interrupt(db,pool,**kwargs):
            calls.append(kwargs['link']['name'])
            if len(calls)==2:
                return False
            return original(db,pool,**kwargs)

        with patch('simulate.turn',side_effect=interrupt),self.assertRaisesRegex(RuntimeError,'incomplete shift'):
            self.run_cli('--link',self.config,'--turns',1)
        self.assertEqual(calls,['First','Next'])
        self.run_cli('--turns',1,'--verify')
        self.run_cli('--turns',5)
        self.run_cli('--verify')
        for name,tick in [('First',3),('Next',1)]:
            with closing(lab.read(self.plan[name]['archive'])) as db:
                self.assertEqual(self.original[name],self.history(db,tick))
                self.assertNotIn('foreign',worlds.state(db,tick))
                w = archive.latest(db)
                self.assertEqual(w['tick'],tick+6)
                self.assertEqual(w['foreign']['linked'],tick+1)
                self.assertEqual(w['foreign']['language'],self.plan[name]['language'])
                self.assertTrue(w['foreign']['contacts'])

    def test_preflight_all_locks_before_changing_any_archive(self):
        with simulate.lock_file(self.root/'Next.lock'),self.assertRaises(OSError):
            self.run_cli('--link',self.config,'--turns',1)
        self.assertFalse(self.cluster.exists())
        with sqlite3.connect(self.plan['First']['archive']) as db:
            self.assertEqual(self.original['First'],self.history(db,3))
            self.assertEqual(db.execute('SELECT MAX(tick) FROM worlds').fetchone()[0],3)
        db.close()

    def test_reject_unsafe_paths(self):
        for wrong in ('relative.db',self.plan['First']['archive'],str(self.root/'absent')):
            self.plan['Next']['archive'] = wrong
            self.config.write_text(lab.json.dumps(self.plan),encoding='utf8')
            with self.assertRaises(ValueError):
                self.run_cli('--link',self.config,'--turns',1)
            self.assertFalse(self.cluster.exists())

    def test_no_midturn_link(self):
        db = sqlite3.connect(self.plan['Next']['archive'])
        db.execute("INSERT INTO attempts(tick,pid,status) VALUES(2,1,'accepted')")
        db.commit()
        db.close()
        with self.assertRaisesRegex(ValueError,'settled turn'):
            self.run_cli('--link',self.config,'--turns',1)
        self.assertFalse(self.cluster.exists())

    def test_prepared_manifest_rejects_detached_advance(self):
        self.run_cli('--link',self.config)
        db = sqlite3.connect(self.plan['First']['archive'])
        db.row_factory = sqlite3.Row
        with patch('simulate.infer',side_effect=test_records.fake),ThreadPoolExecutor(2) as pool,redirect_stdout(io.StringIO()):
            self.assertTrue(simulate.turn(db,pool))
        db.close()
        with self.assertRaisesRegex(ValueError,'does not match'):
            self.run_cli('--turns',1)

    def test_foreign_schedule_uses_local_clock(self):
        states = {}
        for name,tick,other in [('First',1000,'Next'),('Next',7,'First')]:
            w = dict(tick=tick,agency=dict(version=3))
            diplomacy.register(w,name,[other])
            states[name] = w
        states['First']['foreign']['dispatches'].append(dict(
            kind='f_quote',origin='First',dest='Next',actor=1,language='en',item='',text='',tick=1000))
        incoming = worlds._route(states)
        self.assertEqual(incoming['Next'][0]['source_tick'],1000)
        self.assertEqual(states['First']['foreign']['dispatches'][0]['tick'],1000)
        for name,other in [('First','Next'),('Next','First')]:
            w = states[name]
            w['tick'] += 1
            diplomacy.receive(w,incoming[name],[])
            self.assertEqual(w['foreign']['relations'][other]['trade']['at'],w['tick']+3)
