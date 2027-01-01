import unittest
from unittest.mock import patch
import sqlite3
import json
import archive
import observer
import simulate
import society
import verify
import agency


class Agency(unittest.TestCase):
    def test_menu_privacy_replay(self):
        db=sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        db.row_factory=sqlite3.Row
        def start():
            w,p=society.genesis(ruleset=2)
            return w,p[:5]
        archive.initialize(db,start)
        def infer(req,aid,updates):
            fields=req['body']['json_schema']['properties']
            d=dict.fromkeys(fields,'')
            d.update(action='rest',reason='Pause')
            if 'page' in fields:
                d.update(page=fields['page']['enum'][0])
            if 'self_goal' in req['options']:
                d.update(action='self_goal',speech='SECRET',reason='SECRET')
                updates.put((aid,'SECRET'))
            elif 'open_goals' in req['options']:
                d.update(action='open_goals')
            return dict(choices=[dict(message=dict(content=json.dumps(d)))]),d,None
        with patch('simulate.infer',side_effect=infer),patch('simulate.COMMUNITY',True),simulate.futures.ThreadPoolExecutor(2) as pool:
            for tick in range(1,4):
                self.assertTrue(simulate.turn(db,pool))
                archive.initialize(db,start)
        self.assertEqual(5,db.execute("select count(*) from attempts where status='browsed'").fetchone()[0])
        self.assertEqual(15,db.execute("select count(*) from attempts where status='accepted'").fetchone()[0])
        self.assertEqual('SECRET',archive.residents(db,3)[0]['_goals']['goal'])
        for route in ('world','turn','snapshot','person','log','chronicle'):
            self.assertNotIn('SECRET',json.dumps(observer.query(db,'/api/'+route,{'pid':['1'],'tick':['3']})))
        verify.verify(db)
