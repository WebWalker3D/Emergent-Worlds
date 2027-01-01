"""Exercise both browser surfaces and the write boundary using a disposable world."""
from contextlib import closing
import json
from pathlib import Path
import secrets
from tempfile import TemporaryDirectory
from threading import Thread
import unittest
from unittest.mock import patch
from urllib.request import Request, urlopen
from urllib.error import HTTPError

import archive
import gifts
import keeper
import observer
import simulate
import society
import verify


class KeeperTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.enterContext(patch.object(archive,'DB',Path(temp.name).resolve()/'alder.sqlite3'))
        self.db = self.enterContext(closing(archive.connect()))
        archive.initialize(self.db,society.genesis)
        self.key = secrets.token_urlsafe(32)
        self.owner = self.start(keeper.server(0, self.key))
        self.public = self.start(observer.ThreadingHTTPServer(('127.0.0.1',0),observer.Handler))
        self.gift = dict(request_id='grant-id-private',resource='food',amount=50,pid=None)

    def start(self,http):
        self.enterContext(http)
        Thread(target=http.serve_forever,kwargs={'poll_interval':.05},daemon=True).start()
        self.addCleanup(http.shutdown)
        return 'http://127.0.0.1:'+str(http.server_port)

    def request(self, url, body=None, auth=True, **headers):
        if auth:
            headers['Authorization']='Bearer '+self.key
        data = json.dumps(body).encode() if body is not None else None
        if data:
            headers.setdefault('Content-Type','application/json')
        try:
            with urlopen(Request(url,data,headers),timeout=5) as reply:
                return reply.status, reply.read().decode()
        except HTTPError as exc:
            exc.close()
            return exc.code, ''

    def test_private_surface_and_readonly_observer(self):
        path=self.owner+'/api/gifts'
        for url,body,key,headers,code in [
            (self.public+'/keeper.html',None,True,{},404),
            (self.public+'/api/gifts',self.gift,True,{},501),
            (self.owner+'/api/status',None,False,{},401),
            (path,self.gift,False,{},401),
            (path,self.gift,False,{'Authorization':'Bearer incorrect'},401),
            (path,self.gift,True,{'Origin':self.public},403),
            (path,self.gift,True,{'Host':'other.invalid:8000'},403),
            (path,self.gift,True,{'Content-Type':'text/plain'},415),
            (path,dict(self.gift,amount=-100),True,{},400),
            (path,dict(self.gift,resource="wood",pid=3),True,{},400),
            (path,dict(self.gift,token='unexpected'),True,{},400),
        ]:
            with self.subTest(url=url, code=code):
                self.assertEqual(self.request(url,body,key,**headers)[0],code)
        self.assertEqual(gifts.history(self.db),[])
        for url in [self.public+'/',self.owner+'/',self.public+'/api/world',self.owner+'/api/status']:
            code,text = self.request(url)
            self.assertEqual(code,200)
            self.assertNotIn(self.key,text)
        self.assertEqual(len(json.loads(self.request(self.owner+'/api/status')[1])['people']),100)

    def test_gifts_replay_prompt_and_provenance(self):
        path=self.owner+'/api/gifts'
        pending=self.request(path,self.gift,Origin=self.owner)
        self.assertEqual(pending[0],200)
        self.assertEqual(self.request(path,self.gift),pending)
        self.assertEqual(self.request(path,dict(self.gift,amount=20))[0],400)
        self.assertEqual(self.request(path,dict(self.gift,request_id='b',amount=7,pid=3))[0],200)
        listed=self.request(self.public+'/api/gifts',auth=False)[1]
        self.assertNotIn('grant-id-private',listed)
        self.assertEqual(len(json.loads(listed)['rows']),2)
        self.assertEqual(archive.latest(self.db)['tick'],0)
        act=dict(action="rest",reason="Sleep",speech="",belief="",motivation="")
        answer=dict(choices=[dict(message=dict(content=json.dumps(act)))])
        with simulate.futures.ThreadPoolExecutor(2) as pool, patch('simulate.infer',return_value=(answer,act,None)):
            self.assertTrue(simulate.turn(self.db,pool))
            public=observer.query(self.db,'/api/turn',dict(pid=['1'],tick=['1']))
            private=observer.query(self.db,'/api/turn',dict(pid=['3'],tick=['1']))
            self.assertEqual(len(public['gifts']),1)
            self.assertEqual(len(private['gifts']),2)
            self.assertIn('Owner gifts',private['after']['memory'])
            self.assertEqual(public['gifts'][0]['applied'],50)
            self.assertEqual(private['after']['person']['food'],7)
            self.assertTrue(simulate.turn(self.db,pool))
        ask=observer.query(self.db,'/api/turn',dict(pid=['3'],tick=['2']))['attempts'][0]['request']
        self.assertIn("50 food",ask['body']['prompt'])
        self.assertIn("Owner gifts",ask['body']['prompt'])
        self.assertEqual(gifts.at_turn(self.db,2),[])
        verify.verify(self.db)
        self.assertEqual(json.loads(self.request(path,self.gift)[1])['gift']['status'],'applied')
        self.assertEqual(len(gifts.history(self.db)),2)

    def test_clock_authorization_and_persistence(self):
        path=self.owner+'/api/speed'
        body={'speed':'half'}
        self.assertEqual(self.request(path,body,False)[0],401)
        self.assertEqual(self.request(path,body,Origin=self.public)[0],403)
        self.assertEqual(self.request(self.public+'/api/speed',body)[0],501)
        for invalid in ('turbo',None,1,[],False):
            self.assertEqual(self.request(path,{'speed':invalid})[0],400)
        self.assertEqual(archive.speed(self.db),'full')
        for speed in ['half','quarter','pause','full']:
            self.assertEqual(self.request(path,{'speed':speed})[0],200)
            archive.initialize(self.db,society.genesis)
            self.assertEqual(archive.speed(self.db),speed)
            for url in (self.public+'/api/world',self.owner+'/api/status'):
                self.assertEqual(json.loads(self.request(url)[1])['speed'],speed)
        self.assertEqual(archive.latest(self.db)['tick'],0)

    def test_pause_mid_turn_restart_and_hold_last_decision(self):
        from test_records import fake
        path=self.owner+'/api/speed'
        def speed(name):
            self.assertEqual(self.request(path,{'speed':name})[0],200)
        ids=[]
        def model(request,aid,updates):
            ids.append(aid)
            if len(ids) in (2,100):
                speed('pause')
            return fake(request,aid,updates)
        class Restart(Exception):
            pass
        with simulate.futures.ThreadPoolExecutor(1) as pool, patch('simulate.infer',side_effect=model), patch('simulate.PARALLEL',1):
            for count in (2,100):
                with patch('simulate.time.sleep',side_effect=Restart), self.assertRaises(Restart):
                    simulate.turn(self.db,pool)
                self.assertEqual(len(ids),count)
                self.assertEqual(archive.latest(self.db)['tick'],0)
                self.assertEqual(self.db.execute("SELECT COUNT(*) FROM attempts WHERE status='accepted'").fetchone()[0],count)
                archive.initialize(self.db,society.genesis)
                self.assertEqual(archive.speed(self.db),'pause')
                with patch('simulate.time.sleep',side_effect=Restart), self.assertRaises(Restart):
                    simulate.turn(self.db,pool)
                self.assertEqual(len(ids),count)
                speed('full')
            self.assertTrue(simulate.turn(self.db,pool))
            self.assertEqual(len(ids),100)
            verify.verify(self.db)

    def test_pacing_scales_and_never_catches_up_in_bursts(self):
        pacer=simulate.Pacer(self.db,1,100)
        pacer.unit=.36
        pacer.last=100
        self.assertAlmostEqual(pacer.delay('half',100),.76)
        self.assertAlmostEqual(pacer.delay('quarter',100),1.56)
        self.assertEqual(pacer.delay('pause',500),float('inf'))
        self.assertEqual(pacer.delay('quarter',600),0)
        pacer.last=600
        self.assertAlmostEqual(pacer.delay('quarter',600),1.56)
        self.assertEqual(pacer.delay('full',600),0)

    def test_population_limit_is_private_deferred_and_replayable(self):
        from test_records import fake
        import lab
        path=self.owner+'/api/population'
        self.assertEqual(self.request(path,{'cap':1000},False)[0],401)
        self.assertEqual(self.request(path,{'cap':1000},Origin=self.public)[0],403)
        self.assertEqual(self.request(self.public+'/api/population',{'cap':1000})[0],501)
        for invalid in (0,1001,True,1.5,'100',None):
            self.assertEqual(self.request(path,{'cap':invalid})[0],400)
        with simulate.futures.ThreadPoolExecutor(2) as pool, patch('simulate.infer',side_effect=fake):
            simulate.turn(self.db,pool)
            self.assertEqual(archive.latest(self.db)['life']['target'],100)
            self.assertEqual(self.request(path,{'cap':150})[0],200)
            self.assertEqual(self.request(path,{'cap':1000})[0],200)
            archive.initialize(self.db,society.genesis)
            self.assertEqual(archive.latest(self.db)['life']['target'],100)
            self.assertEqual(archive.population_change(self.db,2),1000)
            simulate.turn(self.db,pool)
            self.assertEqual(archive.latest(self.db)['life']['target'],1000)
            self.assertEqual(self.request(path,{'cap':25})[0],200)
            simulate.turn(self.db,pool)
            self.assertEqual(archive.latest(self.db)['life']['target'],25)
            self.assertEqual(len(archive.residents(self.db,3)),100)
        verify.verify(self.db)
        lab.fork(archive.DB,archive.DB.parent/'branch',2)
