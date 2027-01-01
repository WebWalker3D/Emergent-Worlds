"""Private read-only HTTP service. No inference endpoint or write connection."""
import gzip
import json
import sqlite3
import time
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import archive as store
import records
import civic
import ecology
import progress
import gifts

BACKEND = 'llama.cpp'
LANGUAGE = 'en'
WEB = Path(__file__).with_name('web')
FILES = {'index.html', 'app.js', 'map.js', 'view.js', 'pixels.js', 'kit.js', 'layouts.js', 'actors.js', 'atlas.js', 'portraits.js',
         'style.css', 'mark.svg', 'icons.js'}
MEDIA_TYPES = {'.html': 'text/html', '.js': 'text/javascript',
               '.css': 'text/css', '.svg': 'image/svg+xml'}


def public_decision(d):
    if d and d.get('page'):
        return dict(action=d['action'],reason='Private deliberation',speech='')
    return d


def attempt(row, full=False):
    data = {k: row[k] for k in ('id', 'pid', 'tick', 'status', 'started', 'ended', 'error')}
    data['decision'] = public_decision(store.unpack(row['decision'])) if row['decision'] else None
    if full:
        data['request'] = store.unpack(row['request'])
        data['response'] = store.unpack(row['response']) if row['response'] else None
        req=data['request']
        if req.get('protected'):
            data['request']=dict(runtime=req['runtime'],body={'model':req['body']['model']},
                                 options=dict.fromkeys(req['options'],'Private'),
                                 memories=[],messages=[{'content':'Private'}]*2)
            data['response']=None
            data['error']=None
    return data


def frame(row):
    return dict(tick=row['tick'], pid=row['pid'], action=row['action'], effect=row['effect'],
                memory=row['memory'], person=store.unpack(row['state']), links=store.unpack(row['links']))


def period(db, tick):
    row = db.execute('SELECT * FROM worlds WHERE tick=?', (tick,)).fetchone()
    if row:
        return dict(world=store.unpack(row['state']), events=json.loads(row['events']), created=row['created'])


def overview(db):
    world = store.latest(db)
    tick = world['tick']
    def resident(r):
        return dict(store.unpack(r['state']), action=r['action'], effect=r['effect'])

    people, deceased = [], []
    for r in db.execute('SELECT * FROM frames WHERE tick=? ORDER BY pid', (tick,)):
        p = resident(r)
        if not (p.get('died') or p.get('departed')):
            people.append(p)
    # The memorial indexes final frames, avoiding a scan of the entire archive.
    memorial = world.get('life', {}).get('memorial', {})
    for pid, died in sorted(memorial.items(), key=lambda item: (-item[1], int(item[0]))):
        row = db.execute("SELECT state,action,effect FROM frames WHERE tick=? AND pid=?",
                         (died, int(pid))).fetchone()
        if row is not None:
            deceased.append(resident(row))
    people_by_id = {p['id']: p for p in people}
    count = 0
    for r in db.execute("SELECT pid,status,decision FROM attempts WHERE tick=? ORDER BY id", (tick+1,)):
        who = people_by_id.get(r['pid'])
        if who is None:
            continue
        who['status'] = r['status']
        if r['status'] == 'accepted':
            count += 1
            who['intent'] = store.unpack(r['decision'])['action']
    feed = [attempt(r) for r in db.execute("""SELECT * FROM attempts WHERE tick>=? AND status='accepted'
             ORDER BY ended DESC LIMIT 14""", (tick,))]
    health = db.execute("SELECT * FROM health WHERE id=1").fetchone()
    history = []
    for r in db.execute('SELECT * FROM worlds ORDER BY tick DESC LIMIT 48'):
        w = store.unpack(r['state'])
        history.append({k: w[k] for k in ('tick', 'food', 'stone', 'wood', 'treasury')})
    development = None
    if 'civ' in world:
        development = dict(eras=progress.ERAS,catalog=progress.CATALOG,
                           pressure=progress.pressure(world), prices=[progress.price(progress.costs(i)) for i in range(6)])
    return dict(world=world, people=people, deceased=deceased, development=development, feed=feed, progress=count, model=store.MODEL,
                backend=BACKEND, language=LANGUAGE, speed=store.speed(db),
                civicActions=sorted(civic.ACTIONS.union(ecology.ACTIONS, *(m.ACTIONS for m in civic.MODULES))) if 'community' in world else [],
                now=time.time(), health=dict(health) if health else None, history=history[::-1],
                events=period(db, tick)['events'], gifts=gifts.history(db, limit=5))


def public(data):
    if isinstance(data,list):
        return [public(item) for item in data]
    if isinstance(data,dict):
        if 'agency' in data and 'tick' in data:
            # Never return sealed texts or unpublished drafts in snapshots.
            tick=data['tick']
            reg=data['agency']
            reg['entries']=[e for e in reg.get('entries',[]) if e.get('published') and e.get('opens',0)<=tick]
            works=reg.get('works',{})
            if 'catalog' in works:
                works['catalog']={k:b for k,b in works['catalog'].items()
                                  if b.get('published') and b.get('opens',0)<=tick}
        return {k:public(v) for k,v in data.items() if not k.startswith('_')}
    return data


def query(db,route,args):
    return public(_query(db,route,args))


def _query(db, route, args):
    def number(key, default=None):
        x = args.get(key, [None])[0]
        if not x:
            return default
        if not x.isdecimal() or len(x) > 12:
            raise ValueError()
        return int(x)
    pid = number('pid')
    tick = number('tick')
    before = number('before', 10**13)
    if route == '/api/snapshot' and tick is not None:
        if 'records' in args:
            rows=list(db.execute('SELECT * FROM public_records WHERE tick<=? AND id<? ORDER BY id DESC LIMIT 21',
                                 (tick,before)))
            return dict(rows=[dict(r) for r in rows[:20]],more=len(rows)>20)
        if 'work' in args:
            key=args['work'][0]
            if len(key)>32 or not key.isalnum():
                raise ValueError()
            end=min(tick,store.latest(db)['tick'])
            rows=list(db.execute('SELECT id,data FROM publications WHERE work=? AND visible<=? AND id<? ORDER BY id DESC LIMIT 41',
                                 (key,end,before)))
            return dict(rows=[dict(store.unpack(r['data']),sequence=r['id']) for r in rows[:40]],more=len(rows)>40)
        return records.snapshot(db,tick)
    if route == '/api/trends' and tick is not None:
        return dict(rows=list(records.series(db,tick)))
    if route == '/api/world':
        return overview(db)
    if route == '/api/gifts':
        rows = gifts.history(db, limit=41, before=before)
        return dict(rows=rows[:40], more=len(rows)>40)
    if route == '/api/names':
        key = args.get('key',[''])[0]
        rows = db.execute("SELECT id,data FROM names WHERE id<? " +
                          ("AND subject=? " if key else "")+"ORDER BY id DESC LIMIT 41",
                          (before,key) if key else (before,)).fetchall()
        return dict(rows=[dict(store.unpack(r['data']),id=r['id']) for r in rows[:40]],
                    more=len(rows)>40)
    if route == '/api/invention':
        key = args.get('key',[''])[0]
        if key not in progress.CATALOG:
            raise ValueError()
        result = []
        sql = """SELECT f.tick,f.pid,f.action,f.effect,l.data
            FROM frames f JOIN ledger l ON f.tick=l.tick AND f.pid=l.pid
            WHERE f.action IN ('study','explore','apply','tend') AND f.tick<?
            ORDER BY f.tick DESC,f.pid DESC"""
        for row in db.execute(sql,(before,)):
            entry = store.unpack(row['data'])
            action, target = row['action'], entry['target']
            if action == 'tend' and entry.get('fallback_used'):
                action, target = entry['fallback'], entry['fallback_target']
            if action in ('study','explore','apply') and target == key:
                result.append(dict(tick=row['tick'], pid=row['pid'], action=action,
                                   effect=row['effect'], rank=entry['rank']))
        return dict(rows=sorted(result,key=lambda r:(-r['tick'],r['rank'])))
    if route == '/api/turn' and pid and tick is not None:
        def get(t):
            r = db.execute('SELECT * FROM frames WHERE tick=? AND pid=?', (t, pid)).fetchone()
            return frame(r) if r else None
        pre, post = get(tick-1), get(tick)
        calls = [attempt(r, True) for r in db.execute(
            'SELECT * FROM attempts WHERE tick=? AND pid=? ORDER BY id', (tick, pid))]
        if post or calls:
            ledger = db.execute('SELECT data FROM ledger WHERE tick=? AND pid=?', (tick,pid)).fetchone()
            recalled = [r['tick'] for r in db.execute(
                """SELECT tick,request FROM attempts WHERE pid=? AND tick>? AND tick<=?
                   AND status='accepted' ORDER BY tick""", (pid,tick,tick+48))
                if any(m['tick']==tick for m in store.unpack(r['request'])['memories'])]
            return dict(before=pre, after=post, attempts=calls, start=period(db,tick-1), end=period(db,tick),
                        recalled=recalled, gifts=gifts.at_turn(db,tick,pid),
                        ledger=store.unpack(ledger[0]) if ledger else None)
    if route == '/api/log':
        clauses, values = ['a.id < ?'], [before]
        for col, val in [('a.pid', pid), ('a.tick', tick), ('a.status', args.get('status', [''])[0]),
                         ('f.action', args.get('action', [''])[0])]:
            if val:
                clauses.append(col+'=?')
                values.append(val)
        sql = """SELECT a.id,a.tick,a.pid,a.started,a.ended,a.status,a.decision,a.error,f.effect,b.state
             FROM attempts a LEFT JOIN frames f ON a.tick=f.tick AND a.pid=f.pid AND a.id=f.attempt
             JOIN frames b ON b.tick=a.tick-1 AND b.pid=a.pid
             WHERE """ + ' AND '.join(clauses) + ' ORDER BY a.id DESC LIMIT 41'
        rows = db.execute(sql, values).fetchall()
        return dict(rows=[dict(attempt(r),effect=r['effect'],name=store.unpack(r['state'])['name'])
                          for r in rows[:40]],more=len(rows)>40)
    if route == '/api/person' and pid:
        rows = db.execute("""SELECT f.*,a.decision FROM frames f LEFT JOIN attempts a ON f.attempt=a.id
                        WHERE f.pid=? AND f.tick<? ORDER BY f.tick DESC LIMIT 21""", (pid, before)).fetchall()
        return dict(rows=[dict(frame(r), decision=public_decision(store.unpack(r['decision'])) if r['decision'] else None)
                          for r in rows[:20]], more=len(rows)>20)
    if route == '/api/chronicle':
        rows = db.execute('SELECT tick FROM worlds WHERE tick<? ORDER BY tick DESC LIMIT 21',(before,)).fetchall()
        return dict(rows=[period(db,r[0]) for r in rows[:20]], more=len(rows)>20)


class Handler(BaseHTTPRequestHandler):
    def stream(self):
        self.send_response(200)
        self.send_header('Content-Type', 'text/event-stream; charset=utf-8')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Accel-Buffering', 'no')
        self.end_headers()
        last = None
        try:
            with closing(store.connect(readonly=True)) as db:
                while True:
                    row = db.execute('SELECT payload FROM broadcast WHERE id=1').fetchone()
                    if row and row[0] != last:
                        last = row[0]
                        self.wfile.write(b'data: '+json.dumps(store.unpack(last)).encode()+b'\n\n')
                        self.wfile.flush()
                        ping = time.monotonic()
                    elif not last or time.monotonic()-ping > 4:
                        self.wfile.write(b': keepalive\n\n')
                        self.wfile.flush()
                        ping = time.monotonic()
                    time.sleep(.12 if row else .5)
        except (ConnectionError, OSError):
            return

    def do_GET(self):
        url = urlsplit(self.path)
        if url.path == '/api/live':
            return self.stream()
        if url.path.startswith('/api/'):
            try:
                with closing(store.connect(readonly=True)) as db:
                    db.execute('BEGIN')
                    data = query(db, url.path, parse_qs(url.query, max_num_fields=10))
                if data is None:
                    return self.send_error(404)
                body = json.dumps(data, ensure_ascii=False).encode()
                kind = 'application/json'
            except ValueError:
                return self.send_error(400)
            except sqlite3.Error:
                return self.send_error(503)
        else:
            name = 'index.html' if url.path == '/' else url.path[1:]
            if name not in FILES or not (WEB / name).is_file():
                return self.send_error(404)
            body = (WEB / name).read_bytes()
            kind = MEDIA_TYPES[Path(name).suffix]
        self.send_response(200)
        if len(body)>1024 and 'gzip' in self.headers.get('Accept-Encoding',''):
            body = gzip.compress(body, compresslevel=3)
            self.send_header('Content-Encoding', 'gzip')
        self.send_header('Content-Type', kind+'; charset=utf-8')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Content-Security-Policy', "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def watch(path, port):
    """Serve a saved archive without starting a simulation or model."""
    global BACKEND
    if path:
        store.DB = path.resolve()
        with closing(store.connect(readonly=True)) as db:
            store.latest(db)
            latest = db.execute("SELECT request FROM attempts WHERE status='accepted' ORDER BY id DESC LIMIT 1").fetchone()
            if latest:
                request = store.unpack(latest['request'])
                BACKEND = request.get('runtime','recorded')
                store.MODEL = request.get('body',{}).get('model','unknown')
            else:
                BACKEND, store.MODEL = 'archive', 'No decisions yet'
    with ThreadingHTTPServer(('127.0.0.1',port), Handler) as http:
        print(f'Observer: http://127.0.0.1:{http.server_port}/',flush=True)
        http.serve_forever()


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--archive',type=Path)
    parser.add_argument('--port',type=int,default=17881)
    args = parser.parse_args()
    watch(args.archive,args.port)
