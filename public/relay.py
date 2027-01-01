"""Read-only fan-out. One upstream connection streams updates to all live visitors."""
from http.client import HTTPConnection, HTTPException
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Condition, Lock, Thread
from time import monotonic, sleep
from urllib.parse import urlsplit
import gzip


def upstream():
    return HTTPConnection('127.0.0.1', 18776, timeout=14)


ROUTES = {'snapshot','trends','world','turn','person','log','names','gifts','invention','chronicle'}
latest = None
world_lock = Lock()
world_time = 0
world_body = None
changed = Condition()
viewers = 0


def stream():
    global latest
    while True:
        with changed:
            changed.wait_for(lambda: viewers > 0)
        client = upstream()
        try:
            client.request('GET','/api/live')
            response = client.getresponse()
            if response.status != 200:
                raise OSError()
            while viewers:
                line = response.readline(1024*1024)
                if not line or not line.endswith(b'\n'):
                    break
                if line.startswith(b'data: '):
                    with changed:
                        latest = line+b'\n'
                        changed.notify_all()
        except (OSError, HTTPException):
            sleep(1)
        finally:
            client.close()
            with changed:
                latest = None
        sleep(.25)


def read(route, query):
    client = upstream()
    try:
        client.request('GET', '/api/'+route+('?' + query if query else ''),
                       headers={'Accept-Encoding':'gzip'})
        res = client.getresponse()
        if res.status != 200 or not res.getheader('Content-Type','').startswith('application/json'):
            return (res.status if res.status in (400,404) else 503), b'{}'
        body = res.read()
        if res.getheader('Content-Encoding') == 'gzip':
            body = gzip.decompress(body)
        return 200, body
    finally:
        client.close()


def snapshot():
    global world_time, world_body
    with world_lock:
        if world_body is None or monotonic() - world_time > .65:
            world_body = read('world','')
            world_time = monotonic()
        return world_body


class Browser(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def watch(self):
        global viewers
        self.send_response(200)
        self.send_header('Content-Type','text/event-stream; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Accel-Buffering','no')
        self.end_headers()
        last = None
        with changed:
            viewers += 1
            changed.notify_all()
        try:
            while True:
                with changed:
                    fresh = changed.wait_for(lambda: latest is not None and latest is not last, 5)
                    if fresh:
                        last = latest
                self.wfile.write(last if fresh else b': waiting\n\n')
                self.wfile.flush()
        except OSError:
            pass
        finally:
            with changed:
                viewers -= 1

    def do_GET(self):
        try:
            path = urlsplit(self.path)
            route = path.path.removeprefix('/live/api/')
            if path.path != '/live/api/'+route or len(self.path)>2048:
                return self.send_error(404)
            if route == 'live':
                return self.watch()
            if route not in ROUTES:
                return self.send_error(404)
            code, body = snapshot() if route == 'world' else read(route, path.query)
        except (OSError, HTTPException, ValueError, EOFError):
            code, body = 503, b'{}'
        self.send_response(code)
        self.send_header('Content-Type','application/json; charset=utf-8')
        self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__=='__main__':
    Thread(target=stream, daemon=True).start()
    ThreadingHTTPServer(('127.0.0.1',18777), Browser).serve_forever()
