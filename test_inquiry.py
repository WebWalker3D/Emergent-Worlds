"""Rehearse the archive path with a later generation, isolated from any writer.

Use 'python test_inquiry.py --copy PATH' for the same rehearsal against a local,
already migrated copy. The source is opened read-only. Synthetic decisions and
temporary state are confined to an independent in-memory SQLite database.
"""
import json
import re
import sqlite3
import sys
import unittest
from contextlib import closing
from unittest.mock import patch

import archive
import inquiry
import lab
import naming
import observer
import simulate
import society
import verify


def branch(source):
    w=archive.latest(source)
    tick=w['tick']
    db=sqlite3.connect(':memory:')
    db.row_factory=sqlite3.Row
    db.execute('CREATE TABLE worlds(tick INTEGER PRIMARY KEY,created REAL,state BLOB,events TEXT)')
    db.execute('INSERT INTO worlds VALUES(?,?,?,?)',tuple(source.execute('SELECT * FROM worlds WHERE tick=?',(tick,)).fetchone()))
    db.execute('CREATE TABLE public_record_state(id INTEGER PRIMARY KEY, through_tick INTEGER)')
    db.execute('INSERT INTO public_record_state VALUES(1,?)',(tick,))
    archive.initialize(db,lambda:None)
    with db:
        db.executemany('INSERT INTO public_records VALUES(?,?,?,?,?,?)',source.execute(
            'SELECT * FROM public_records WHERE tick<=?',(tick,)))
        db.executemany('INSERT INTO frames VALUES(?,?,?,?,?,?,?,?)',source.execute(
            """SELECT * FROM frames WHERE tick>=? OR (tick,pid) IN
               (SELECT tick,pid FROM public_records WHERE kind='death')""",(max(0,tick-48),)))
    return db


def rehearse(source):
    with closing(branch(source)) as db, simulate.futures.ThreadPoolExecutor(2) as pool:
        w=archive.latest(db)
        start=w['tick']
        actor=next(p for p in archive.residents(db,start)
                   if p.get('born') and p['age']>=6 and any(t<p['born'] for t in w['life']['memorial'].values()))
        pid=actor['id']
        observed=[]
        def step(page,action,speech=''):
            choice=[]
            def respond(payload,aid,updates):
                fields=payload['body']['json_schema']['properties']
                d=dict.fromkeys(fields,'')
                d.update(reason='Isolated menu test',action='rest')
                if 'page' in fields:
                    d['page']=fields['page']['enum'][0]
                if re.search(r' #'+str(pid)+r', age ',payload['messages'][1]['content']):
                    opts=payload['options']
                    d['action']='open_'+page if page and 'open_'+page in opts else action
                    assert d['action'] in opts,(action,list(opts))
                    if d['action']==action:
                        d['speech']=speech
                        observed.append(payload['messages'][1]['content'])
                        choice.append(action)
                return dict(choices=[dict(message=dict(content=json.dumps(d)))]),d,None
            with patch('simulate.infer',side_effect=respond),patch('simulate.COMMUNITY',True):
                assert simulate.turn(db,pool)
            if page:
                assert choice==[action]
            return next(p for p in archive.residents(db,archive.latest(db)['tick']) if p['id']==pid)
        if w.get('agency',{}).get('version',0)<4:
            step('', 'rest')
            observed.clear()
        p=step('history','r_death')
        assert 'Memorial register:' not in observed[0]
        while True:
            page=p['_reading']
            eligible=[r for r in page['records'] if r['tick']<p['born']]
            if eligible:
                break
            assert page['more']
            p=step('history','r_more')
        death=eligible[0]
        key='#'+str(death['pid'])
        p=step('history','r_person',key)
        assert death['subject'] in observed[-1]
        assert any('Founder' in r['text'] for r in p['_reading']['records'])
        p=step('history','r_project',key)
        assert 'Founder' in observed[-1]
        assets=list(naming.assets(archive.latest(db),p))
        while True:
            selection=next(((i,r) for i,r in enumerate(p['_reading']['records'],1)
                            if r['subject'] in assets and r['tick']<death['tick']),None)
            if selection:
                break
            assert p['_reading']['more'],'no eligible structure'
            p=step('history','r_more')
        i,record=selection
        p=step('history','r_keep'+str(i))
        assert record['text'] in observed[-1]
        assert p['_sources'][-1]==record
        asset=record['subject']
        index=list(naming.assets(archive.latest(db),p)).index(asset)+1
        ref='R'+str(record['id'])
        step('honors','dedicate',f"{key} {index} {ref}")
        assert ref in observed[-1]
        latest=archive.latest(db)
        b=latest['names']['pending'][asset]
        assert b['source']==record and b['honoree']==death['pid'] and b['proposer']==pid
        assert not b['yes']
        assert latest['names']['labels'][asset]==w['names']['labels'][asset]
        verify.verify(db,start+1)
        return dict(branch=start,researcher=pid,birth=actor['born'],founder=b['honoree'],
                    death=death['tick'],asset=asset,source=ref,contributed=record['tick'],
                    status='proposed only',turn=latest['tick'])


class Research(unittest.TestCase):
    def test_search(self):
        with closing(sqlite3.connect(':memory:')) as db:
            db.row_factory=sqlite3.Row
            archive.initialize(db,society.genesis)
            first,more=inquiry.select(db,'person','',0)
            self.assertTrue(more)
            second,_=inquiry.select(db,'person','',0,first[-1]['id'])
            self.assertEqual(first,inquiry.select(db,'person','',0,second[0]['id'],True)[0])
            self.assertFalse(inquiry.select(db,'all',"' OR 1=1",0)[0])
            self.assertEqual(inquiry.select(db,'all','R'+str(first[0]['id']),0)[0],first[:1])
            self.assertFalse(inquiry.select(db,'all','',-1)[0])

    def test_private(self):
        from test_civic import world
        w,ps=world()
        w['agency']=dict(version=4,entries=[])
        p=ps[0]
        r=dict(id=1,kind='testimony',tick=0,subject='case',pid=4,text='unconfirmed')
        p['_reading']=dict(records=[r])
        p['_sources']=[r]
        p['domain']='history'
        req=simulate.prepare(w,ps,p,[],0)
        self.assertTrue(req['protected'])
        self.assertIn('unconfirmed',req['messages'][1]['content'])
        self.assertNotIn('unconfirmed',str(observer.public(p)))
        self.assertNotIn('unconfirmed',simulate.prepare(w,ps,ps[1],[],0)['messages'][1]['content'])
        self.assertTrue(inquiry.act(w,{},p,'r_challenge',None,{'speech':'R7 doubt'}, {},[],[]).startswith('Blocked:'))
        inquiry.act(w,{},p,'r_challenge',None,{'speech':'R1 doubt'}, {},[],[])
        self.assertEqual(w['community']['board'][-1]['source'],r)
        inquiry.act(w,{},p,'r_forget',None,{'speech':'R1'}, {},[],[])
        self.assertFalse(p['_sources'])


if __name__=='__main__':
    if sys.argv[1:2]==['--copy']:
        with closing(lab.read(sys.argv[2])) as src:
            print(rehearse(src))
    else:
        unittest.main()
