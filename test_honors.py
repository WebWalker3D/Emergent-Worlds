"""Nomination must bind to an existing building and a real prior death."""
import json
import sqlite3
import unittest
import archive
import naming
import society
import verify
from test_civic import world


class Dedications(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)
        self.db.row_factory=sqlite3.Row
        w,ps=world()
        w['tick']=0
        w['projects']['Granary']['level']=1
        w['community']['towns']['Alderfall']['buildings']['Road']=dict(condition=90,builder=1,built=0)
        self.honoree=ps[-1]['name']
        ps[-1]['lifespan']=ps[-1]['age']
        archive.initialize(self.db,lambda:(w,ps))
        self.step({})

    def step(self,choices):
        db=self.db
        w=archive.latest(db)
        ps=archive.residents(db,w['tick'])
        ds={p['id']:dict(action='rest',reason='Pause') for p in ps}
        for i,(a,text) in choices.items():
            ds[i]=dict(action=a,speech=text,page='honors',reason='For our neighbor')
        archive.honor_roll(db,w,ds)
        calls={}
        for i,d in ds.items():
            r=dict(choices=[dict(message=dict(content=json.dumps(d)))])
            aid=db.execute("INSERT INTO attempts(tick,pid,status,decision,response) VALUES(?,?,'accepted',?,?)",
                           (w['tick']+1,i,archive.pack(d),archive.pack(r))).lastrowid
            calls[i]=(aid,d)
        audit={}
        effects,events,links=society.resolve(w,ps,ds,audit,version=4,justice=True,employment=True)
        archive.save(db,w,ps,calls,effects,events,links,audit)
        db.commit()
        return w

    def test_dedicate(self):
        w=archive.latest(self.db)
        archive.honor_roll(self.db,w)
        self.assertEqual(w['_honorees'],{'8':self.honoree})
        p=archive.residents(self.db,1)[0]
        i=list(naming.assets(w,p)).index('Granary')+1
        w=self.step({1:('dedicate',f'8 {i}'),2:('dedicate',f'8 {i}')})
        self.assertEqual(len(w['names']['pending']),1)
        self.assertEqual(w['names']['labels']['Granary'],'Granary')
        w=self.step({i:('support','') for i in range(2,7)})
        self.assertEqual(w['names']['dedications']['Granary']['honoree'],8)
        self.assertEqual(w['names']['labels']['Granary'],self.honoree+' Granary')
        self.assertNotIn('_honorees',w)
        verify.verify(self.db)

    def test_only_deceased_and_expiry(self):
        w=self.step({1:('dedicate','1 1')})
        self.assertFalse(w['names']['pending'])
        p=archive.residents(self.db,2)[0]
        i=list(naming.assets(w,p)).index('facility:Alderfall:Road')+1
        w=self.step({2:('dedicate',f'#8 {i}')})
        self.assertIn('facility:Alderfall:Road',w['names']['pending'])
        for _ in range(6):
            w=self.step({})
        self.assertFalse(w['names']['pending'])
        self.assertNotIn('facility:Alderfall:Road',w['names']['labels'])
        verify.verify(self.db)
