from contextlib import closing,redirect_stdout
import io
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
import archive
import lab
import simulate
from test_records import sample


class Experiments(unittest.TestCase):
    def test_fork_at_boundary(self):
        with tempfile.TemporaryDirectory() as tmp, closing(sample()) as db:
            src = Path(tmp)/'source.db'
            out = Path(tmp)/'branch'
            with db:
                db.execute("INSERT INTO gifts(request_id,resource,amount,requested_tick) VALUES('secret','food',1,4)")
                db.execute("INSERT INTO attempts(tick,pid,status) VALUES(5,1,'running')")
            with closing(sqlite3.connect(src)) as copy:
                db.backup(copy)
            with redirect_stdout(io.StringIO()):
                lab.fork(src,out,3)
            with closing(lab.read(out/'alder.sqlite3')) as child:
                self.assertEqual(archive.latest(child)['tick'],3)
                self.assertEqual(child.execute('SELECT COUNT(*) FROM gifts').fetchone()[0],0)
                self.assertEqual(child.execute('SELECT MAX(tick) FROM attempts').fetchone()[0],3)
                self.assertEqual(lab.metrics(child,3)['population'],100)
            self.assertEqual(archive.latest(db)['tick'],4)
            with self.assertRaises(FileExistsError):
                lab.fork(src,out,3)
            lab.evidence(src,Path(tmp)/"evidence.jsonl",4)
            with (Path(tmp)/"evidence.jsonl").open() as fp:
                item=json.loads(fp.readline())
            self.assertEqual(item["tick"],4)
            self.assertIn(item["selected"],item["offered"])
            self.assertNotIn(item["selected"],item["unselected"])
            lab.export(src,Path(tmp)/'stats.jsonl')
            self.assertEqual(len((Path(tmp)/'stats.jsonl').read_text().splitlines()),5)

    def test_seed(self):
        w,p = lab.scenario({'randomize_traits':True,'population':8},22)
        self.assertEqual(len(p),8)
        with patch.object(simulate,'RUN_SEED','22'):
            prepare=lambda i: simulate.prepare(w,p,p[i],[],0)['body']['seed']
            first = prepare(0)
            self.assertNotEqual(first,prepare(1))
            self.assertEqual(first,prepare(0))
        with self.assertRaises(ValueError):
            lab.scenario({'wood':-1},22)
