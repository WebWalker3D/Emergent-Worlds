import io
import json
import sqlite3
import unittest
from contextlib import closing, redirect_stdout
from unittest.mock import patch

import archive
import observer
import society
import simulate
import verify


def fake(payload, aid, updates):
    opts = payload['options']
    action = next((a for a in ('accept','generate','notice','rest') if a in opts), 'rest')
    decision = dict.fromkeys(payload['body']['json_schema']['required'],'')
    decision.update(action=action,reason='Follow the choice',speech='<example>')
    return dict(choices=[dict(message=dict(content=json.dumps(decision)))]),decision,None


def sample():
    db = sqlite3.connect(':memory:')
    db.row_factory = sqlite3.Row
    archive.initialize(db,lambda:society.genesis(great_people=True,ruleset=2))
    with simulate.futures.ThreadPoolExecutor(4) as pool, patch('simulate.infer',side_effect=fake), redirect_stdout(io.StringIO()):
        for active in (False,True,False,False):
            with patch.object(simulate,'COMMUNITY',active):
                assert simulate.turn(db,pool)
    return db


class HistoryTests(unittest.TestCase):
    def test_civic_activate_and_replay(self):
        db = sample()
        self.addCleanup(db.close)
        with redirect_stdout(io.StringIO()):
            verify.verify(db)
        snap = lambda t: observer.query(db,'/api/snapshot',{'tick':[str(t)]})
        self.assertIsNone(snap(9))
        self.assertNotIn('community',snap(1)['world'])
        self.assertEqual(snap(4)['world']['community']['since'],2)
        self.assertEqual(len(snap(4)['people']),100)
        self.assertTrue(snap(4)['world']['community']['board'])
        data = observer.query(db,'/api/trends',{'tick':['4']})
        self.assertEqual(len(data['rows']),5)
        self.assertEqual(data['rows'][4]['actions']['notice'],100)
        self.assertEqual(data['rows'][4]['attempts'],100)

    def test_decision_report(self):
        import diagnostics
        with closing(sample()) as db:
            report = diagnostics.report(db,3,4)
            self.assertEqual(report['attempts']['accepted'],200)
            self.assertEqual(report['actions']['notice'],dict(offered=200,chosen=200,unselected=0,blocked=0))
            self.assertEqual(report['resources']['generation_shifts_measured'],2)
            self.assertIsNone(report['p95_prompt'])
            self.assertEqual(report['exact_reason_repeats'],100)
