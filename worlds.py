"""Step independent civilizations at a durable dispatch barrier.

--init creates new experiments. --link instead binds existing, stopped archives
at their next settlement. Each country keeps its own original calendar.
"""
import argparse
from contextlib import ExitStack, closing
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import re
import sqlite3

import archive
import diplomacy
import go
import lab
import simulate
import verify


def state(db,tick):
    return archive.unpack(db.execute('SELECT state FROM worlds WHERE tick=?',(tick,)).fetchone()[0])


def _offsets(dbs):
    # A legacy linked experiment begins at local T0.
    return {n:archive.latest(db).get('foreign',{}).get('linked',0) for n,db in dbs.items()}


def _barrier(dbs, offsets):
    ticks = {n:archive.latest(db)['tick']-offsets[n] for n,db in dbs.items()}
    if min(ticks.values()) < -1 or max(ticks.values())-min(ticks.values())>1:
        raise ValueError('Archives out of sync')
    return ticks


def _route(snapshots):
    # Match in local sender time. Only then translate to the recipient's
    # calendar, keeping the recorded dispatch and every prior frame untouched.
    inbox = diplomacy.route(snapshots)
    for name,items in inbox.items():
        tick = snapshots[name]['tick']
        for i,d in enumerate(items):
            if d['tick']!=tick:
                items[i] = dict(d,source_tick=d['tick'],tick=tick)
    return inbox


def check(dbs,offsets=None):
    offsets = offsets or _offsets(dbs)
    ends = _barrier(dbs,offsets)
    for db in dbs.values():
        verify.verify(db)
    for step in range(1,max(ends.values())+1):
        incoming = _route({n:state(db,offsets[n]+step-1) for n,db in dbs.items()})
        for name,db in dbs.items():
            tick = offsets[name]+step
            if step<=ends[name] and state(db,tick)['foreign']['inbox']!=incoming[name]:
                raise ValueError(f'{name} dispatch mismatch on turn {tick}')


def advance(dbs,models,pool,turns,offsets=None,backends=None):
    simulate.COMMUNITY = True
    offsets = offsets or _offsets(dbs)
    for _ in range(turns):
        ticks = _barrier(dbs,offsets)
        start = min(ticks.values())
        snapshots = {n:state(db,offsets[n]+start) for n,db in dbs.items()}
        inbox = _route(snapshots) if start>=0 else {n:[] for n in dbs}
        empty = {n for n,db in dbs.items() if not archive.residents(db,offsets[n]+start)}
        returns = {n for n,items in inbox.items() if any(d['kind']=='m_return' for d in items)}
        terminal = empty-returns
        if terminal and not any(ticks[n]==start for n in returns):
            print('Stopped at extinction boundary',start)
            return
        for name,db in dbs.items():
            # An actual passenger in transit must be able to return to the
            # original archive even if its last remaining resident died.
            if ticks[name]>start or terminal and name not in returns:
                continue
            archive.MODEL,simulate.RESIDENT_LANGUAGE = models[name]
            if backends:
                simulate.OLLAMA_URL,simulate.PARALLEL = backends[name]
            link = None
            if start<0:
                link = dict(name=name,neighbors=[n for n in dbs if n!=name],
                            language=simulate.RESIDENT_LANGUAGE)
            if not simulate.turn(db,pool,incoming=inbox[name],link=link):
                raise RuntimeError(f'{name}: incomplete shift. Resume this folder to reuse accepted calls.')


def _fingerprint(db,tick):
    frame = db.execute('SELECT state FROM worlds WHERE tick=?',(tick,)).fetchone()
    if frame is None:
        raise ValueError('Missing original link boundary')
    digest = hashlib.sha256(frame[0])
    for row in db.execute('SELECT state FROM frames WHERE tick=? ORDER BY pid',(tick,)):
        digest.update(row[0])
    return digest.hexdigest()


def _paths(plan,root):
    paths,seen = {},set()
    for name,spec in plan.items():
        path = Path(spec['archive']) if 'archive' in spec else root/name/'alder.sqlite3'
        if 'archive' in spec and not path.is_absolute():
            raise ValueError('Archive paths must be absolute')
        if not path.is_file():
            raise ValueError('Missing country: '+name)
        path = path.resolve(strict=True)
        st = path.stat()
        identity = st.st_dev,st.st_ino
        if identity in seen or st.st_nlink>1:
            raise ValueError('Each archive must be a distinct file without hard links')
        seen.add(identity)
        paths[name] = path
    return paths


def _preflight(stack,plan,root,linking,writing):
    paths = _paths(plan,root)
    # Acquire every canonical lock before opening any database for writing,
    # including the side effects of archive.initialize on interrupted calls.
    for path in sorted(paths.values()):
        stack.enter_context(simulate.lock_file(path.with_suffix('.lock')))
    dbs,offsets = {},{}
    mode = 'rw' if writing else 'ro'
    for name,path in paths.items():
        spec = plan[name]
        db = stack.enter_context(closing(sqlite3.connect(f'{path.as_uri()}?mode={mode}',uri=True,timeout=30)))
        db.row_factory = sqlite3.Row
        if not db.execute('SELECT 1 FROM worlds WHERE tick=0').fetchone():
            raise ValueError('Missing founding frame: '+name)
        w = archive.latest(db)
        tick = w['tick']
        if linking:
            if 'foreign' in w:
                raise ValueError('Already linked: '+name)
            if not archive.residents(db,tick):
                raise ValueError('Extinct archive: '+name)
            if db.execute('SELECT 1 FROM attempts WHERE tick>? LIMIT 1',(tick,)).fetchone():
                raise ValueError('Drain to a settled turn before linking: '+name)
            spec.update(archive=str(path),base=tick,fingerprint=_fingerprint(db,tick))
        if 'archive' in spec:
            base = spec.get('base')
            if (type(base) is not int or base<0 or base>tick
                    or _fingerprint(db,base)!=spec.get('fingerprint')):
                raise ValueError('Archive boundary differs from the saved link: '+name)
            offsets[name] = base+1
        else:
            offsets[name] = 0
        f = w.get('foreign')
        if tick==offsets[name]-1 and f is None:
            pass  # Initial activation or partial first barrier.
        elif (not f or f['name']!=name or f.get('linked',0)!=offsets[name]
              or set(f['neighbors'])!=set(plan)-{name}):
            raise ValueError('Archive does not match this cluster: '+name)
        dbs[name] = db
    _barrier(dbs,offsets)
    return dbs,offsets


def _no_genesis():
    raise RuntimeError('Refusing to create a replacement civilization')


def _models(plan,url):
    models,backends = {},{}
    for name,spec in plan.items():
        model = spec['model']
        if spec.get('backend','ollama')=='ollama':
            model = go.check_ollama(url,model)
            backends[name] = (url+'/api/chat',4)
        else:
            if model!=archive.MODEL:
                raise ValueError('Use the existing llama.cpp model: '+archive.MODEL)
            backends[name] = (None,simulate.PARALLEL)
        models[name] = (model,spec.get('language','en'))
    return models,backends


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--init',type=Path)
    mode.add_argument('--link',type=Path,help='JSON mapping of names to absolute archive, backend (llama.cpp or ollama), model and language. Use --turns 1 to activate.')
    parser.add_argument('--turns',type=int,default=0)
    parser.add_argument('--verify',action='store_true')
    parser.add_argument('--url',default='http://127.0.0.1:11434')
    args = parser.parse_args()
    root = args.folder
    config = root/'worlds.json'
    plan = json.loads((args.init or args.link or config).read_text(encoding='utf8'))
    if not isinstance(plan,dict) or not 2<=len(plan)<=8 or any(not re.fullmatch('[A-Za-z][A-Za-z0-9_-]{0,31}',k) for k in plan):
        parser.error('Choose 2 to 8 unique ASCII world names')
    if args.turns<0:
        parser.error('Turns cannot be negative')
    for spec in plan.values():
        if not isinstance(spec,dict) or spec.get('language','en') not in ('en','es') or not spec.get('model'):
            parser.error('Specify a model and en or es for each country')
        if spec.get('backend','ollama') not in ('ollama','llama.cpp'):
            parser.error('Choose ollama or llama.cpp')
        if args.link and (not spec.get('archive') or not spec.get('backend') or 'scenario' in spec):
            parser.error('Link each existing archive with an explicit backend and no scenario')
        if args.init and 'archive' in spec:
            parser.error('Use --link for existing archives')
    if args.init:
        initial = {}
        for i,(name,spec) in enumerate(plan.items()):
            w,p = lab.scenario(spec.get('scenario',{}),429+i)
            diplomacy.register(w,name,[n for n in plan if n!=name])
            w['foreign']['language'] = spec.get('language','en')
            initial[name] = (w,p)
        root.mkdir(mode=0o700,parents=True,exist_ok=False)
        for name,world in initial.items():
            with closing(lab.create(root/name)) as db:
                archive.initialize(db,lambda:world)
        config.write_text(json.dumps(plan,indent=2),encoding='utf8')
    with ExitStack() as stack:
        dbs,offsets = _preflight(stack,plan,root,bool(args.link),bool(args.turns))
        if args.turns:
            models,backends = _models(plan,args.url.rstrip('/'))
        if args.link:
            # Persist offsets before the first call so a partially completed
            # linking barrier can resume without rebasing either country's clock.
            root.mkdir(mode=0o700,parents=True,exist_ok=False)
            config.write_text(json.dumps(plan,indent=2),encoding='utf8')
            print('First linked settlements:',offsets)
        if args.turns:
            for db in dbs.values():
                archive.initialize(db,_no_genesis)
            if not any(offsets.values()):
                simulate.RUN_SEED = '429'
            with ThreadPoolExecutor(max(n for _,n in backends.values())) as pool:
                advance(dbs,models,pool,args.turns,offsets,backends)
        if args.verify:
            check(dbs,offsets)


if __name__=='__main__':
    main()
