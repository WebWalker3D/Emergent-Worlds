"""Check the release allowlist and the read-only HTTP boundary."""
from contextlib import closing
from http.client import HTTPConnection
from pathlib import Path
import tempfile
from threading import Thread
import unittest
from unittest.mock import patch

from public import build, relay


class PublicObserver(unittest.TestCase):
    def test_live_api_allowlist(self):
        import re
        conf = (Path(__file__).parent/'public/civ.conf').read_text()
        expression = next(line.split()[2] for line in conf.splitlines()
                          if line.strip().startswith('location ~ ^/live/api/'))
        for name in relay.ROUTES | {'live','trends','snapshot'}:
            self.assertTrue(re.fullmatch(expression,'/live/api/'+name))
        for name in ('keeper','export','completion','fork','speed'):
            self.assertNotIn(name,relay.ROUTES)
            self.assertFalse(re.fullmatch(expression,'/live/api/'+name))

    def test_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/'www'
            build.build(out)
            self.assertEqual({p.name for p in (out/'live').iterdir()},
                             {'index.html','app.js','style.css','map.js','atlas.js',
                              'portraits.js','mark.svg','icons.js','view.js','pixels.js',
                              'kit.js','layouts.js','actors.js'})
            for page in (out/'index.html', out/'live'/'index.html'):
                html = page.read_text()
                self.assertIn('aria-label="Kairo sites"', html)
                self.assertNotIn('<!-- KAIRO_NAV -->', html)
            self.assertIn('href="/live/"',(out/'index.html').read_text())
            self.assertIn("EventSource('/live/api/live')",(out/'live'/'app.js').read_text())

    def test_public_requests(self):
        with relay.ThreadingHTTPServer(('127.0.0.1',0),relay.Browser) as http, patch.object(relay, 'upstream') as upstream:
            Thread(target=http.serve_forever,kwargs={'poll_interval':.05},daemon=True).start()
            def send(method, path):
                with closing(HTTPConnection('127.0.0.1',http.server_port,timeout=3)) as con:
                    con.request(method,path,headers={'Cookie':'irrelevant','Authorization':'irrelevant'})
                    return con.getresponse().status
            try:
                for path in ('/live/keeper.html','/live/api/status','/live/api/completion','/api/world'):
                    self.assertEqual(send('GET',path),404)
                self.assertEqual(send('POST','/live/api/gifts'),501)
                upstream.assert_not_called()
                response = upstream.return_value.getresponse.return_value
                response.getheader.side_effect = ['application/json',None]
                response.status = 200
                response.read.return_value = b'{"rows":[]}'
                self.assertEqual(send('GET','/live/api/gifts?before=8'),200)
                upstream.return_value.request.assert_called_once_with(
                    'GET','/api/gifts?before=8',headers={'Accept-Encoding':'gzip'})
            finally:
                http.shutdown()
