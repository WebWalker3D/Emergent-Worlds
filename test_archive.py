"""Integration tests use isolated SQLite files and a simulated transport."""
import json
from pathlib import Path
from queue import SimpleQueue
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
import io
import archive
import observer
import simulate
import society
import verify


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        filename = patch.object(archive, "DB", Path(temp.name)/'test.db')
        filename.start()
        self.addCleanup(filename.stop)
        self.db = archive.connect()
        self.addCleanup(self.db.close)
        archive.initialize(self.db, society.genesis)
        self.w = archive.latest(self.db)
        self.people = archive.residents(self.db, 0)

    def test_readonly(self):
        db = archive.connect(True)
        self.addCleanup(db.close)
        with self.assertRaises(sqlite3.OperationalError):
            db.execute("DELETE FROM frames")
        data = observer.query(db, '/api/world', {})
        self.assertEqual(len(data['people']), 100)
        self.assertEqual(data['progress'], 0)
        with self.assertRaises(ValueError):
            observer.query(db,'/api/person',{'pid':['not an id']})

    def test_stream(self):
        p = self.people[0]
        req = simulate.prepare(self.w,self.people,p,archive.recall(self.db,1,1),0)
        d = dict(action="rest", reason="Sleep", speech="", belief="", motivation="")
        encoded = json.dumps(d)
        chunks = [dict(content=part,stop=False) for part in (encoded[:5],encoded[5:])]
        chunks.append(dict(content="",stop=True,stop_type="eos",tokens_evaluated=77,
                           tokens_predicted=5,model="test",timings={}))
        data = ''.join('data: '+json.dumps(c)+'\n\n' for c in chunks)
        with patch('urllib.request.urlopen',return_value=io.BytesIO(data.encode())):
            q = SimpleQueue()
            result, decision, error = simulate.infer(req, 123, q)
        self.assertIsNone(error)
        self.assertEqual((123,encoded[:5]), q.get_nowait())
        self.assertEqual(len(result['chunks']),3)
        self.assertEqual(d,decision)
        with patch('urllib.request.urlopen', return_value=io.BytesIO(b'')):
            result, decision, error = simulate.infer(req, 124, q)
        self.assertIsNone(decision)
        self.assertTrue(error)

    def test_interruption_and_replay(self):
        db=self.db
        act=dict(action="rest",reason="Sleep",speech="",belief="",motivation="")
        response=dict(choices=[dict(message=dict(content=json.dumps(act)))])
        with db:
            db.execute("INSERT INTO attempts(tick,pid,status,request) VALUES(1,1,'running',?)",(archive.pack({'memories':[]}),))
            simulate.broadcast(db,1,{1:{'id':1,'text':'pending'}},{})
            for i in range(2,101):
                db.execute("""INSERT INTO attempts(tick,pid,status,request,response,decision)
                        VALUES(1,?,'accepted',?,?,?)""",(i,archive.pack({'memories':[]}),
                        archive.pack(response),archive.pack(act)))
        archive.initialize(db,society.genesis)
        row=db.execute('SELECT * FROM attempts WHERE id=1').fetchone()
        self.assertEqual(row['status'],'interrupted')
        self.assertEqual(archive.unpack(row['response'])['partial'],'pending')
        with simulate.futures.ThreadPoolExecutor(1) as pool:
            with patch('simulate.infer', return_value=(response,act,None)) as model:
                self.assertTrue(simulate.turn(db,pool))
                self.assertEqual(model.call_count,1)
        verify.verify(db)
        t=observer.query(db,'/api/turn',{'pid':['1'],'tick':['1']})
        self.assertEqual([a['status'] for a in t['attempts']],['interrupted','accepted'])
        self.assertEqual(t['before']['person']['id'],1)
        self.assertEqual(t['after']['person']['energy'],min(100,self.people[0]['energy']+42))
        self.assertIn('rank', t['ledger'])
        self.assertEqual(len(observer.query(db,'/api/log',{})['rows']),40)
        for i in range(1,101):
            records=observer.query(db,'/api/person',{'pid':[str(i)]})
            self.assertEqual([r['pid'] for r in records['rows']], [i,i])
            self.assertEqual(archive.recall(db,2,i)[0]['tick'],1)


if __name__=='__main__':
    unittest.main()
