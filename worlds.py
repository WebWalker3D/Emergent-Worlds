"""Step interlinked, independent civilizations with a durable dispatch barrier."""
import argparse
from contextlib import ExitStack, closing
from concurrent.futures import ThreadPoolExecutor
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


def check(dbs):
    for db in dbs.values():
        verify.verify(db)
    ends = [archive.latest(db)['tick'] for db in dbs.values()]
    if max(ends)-min(ends)>1:
        raise ValueError('Archives differ by more than one shift')
    for tick in range(1,max(ends)+1):
        incoming = diplomacy.route({n:state(db,tick-1) for n,db in dbs.items()})
        for name,db in dbs.items():
            if tick<=ends[list(dbs).index(name)] and state(db,tick)['foreign']['inbox']!=incoming[name]:
                raise ValueError(f'{name} dispatch mismatch on turn {tick}')


def advance(dbs,models,pool,turns):
    simulate.COMMUNITY = True
    for _ in range(turns):
        ticks = {n:archive.latest(db)['tick'] for n,db in dbs.items()}
        start = min(ticks.values())
        if max(ticks.values())-start>1:
            raise ValueError('Archives out of sync')
        snapshots = {n:state(db,start) for n,db in dbs.items()}
        if any(not archive.residents(db,start) for db in dbs.values()):
            print('Stopped at extinction boundary',start)
            return
        inbox = diplomacy.route(snapshots)
        for name,db in dbs.items():
            if ticks[name]>start:
                continue
            archive.MODEL,simulate.RESIDENT_LANGUAGE = models[name]
            if not simulate.turn(db,pool,incoming=inbox[name]):
                raise RuntimeError(f'{name}: incomplete shift. Resume this folder to reuse accepted calls.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('--init',type=Path)
    parser.add_argument('--turns',type=int,default=0)
    parser.add_argument('--verify',action='store_true')
    parser.add_argument('--url',default='http://127.0.0.1:11434')
    args = parser.parse_args()
    root = args.folder
    config = root/'worlds.json'
    plan = json.loads((args.init or config).read_text(encoding='utf8'))
    if not 2<=len(plan)<=8 or any(not re.fullmatch('[A-Za-z][A-Za-z0-9_-]{0,31}',k) for k in plan):
        parser.error('Choose 2 to 8 unique ASCII world names')
    if args.turns<0:
        parser.error('Turns cannot be negative')
    if args.init:
        initial = {}
        for i,(name,spec) in enumerate(plan.items()):
            if spec.get('language','en') not in ('en','es') or not spec.get('model'):
                parser.error('Specify a model and en or es for each country')
            w,p = lab.scenario(spec.get('scenario',{}),429+i)
            diplomacy.register(w,name,[n for n in plan if n!=name])
            initial[name] = (w,p)
        root.mkdir(mode=0o700,parents=True,exist_ok=False)
        for name,world in initial.items():
            with closing(lab.create(root/name)) as db:
                archive.initialize(db,lambda:world)
        config.write_text(json.dumps(plan,indent=2),encoding='utf8')
    with ExitStack() as stack:
        dbs = {}
        for name in plan:
            path = root/name/'alder.sqlite3'
            if not path.is_file():
                raise ValueError('Missing country: '+name)
            stack.enter_context(simulate.lock_file(path.with_suffix('.lock')))
            db = stack.enter_context(closing(sqlite3.connect(path)))
            db.row_factory = sqlite3.Row
            if not db.execute('SELECT 1 FROM worlds LIMIT 1').fetchone():
                raise ValueError('Empty archive')
            if args.turns:
                archive.initialize(db,lab.society.genesis)
            if archive.latest(db)['foreign']['name']!=name:
                raise ValueError('Wrong country')
            dbs[name] = db
        if args.turns:
            url = args.url.rstrip('/')
            models = {n:(go.check_ollama(url,d['model']),d.get('language','en')) for n,d in plan.items()}
            simulate.OLLAMA_URL = url+'/api/chat'
            simulate.PARALLEL = 4
            simulate.RUN_SEED = '429'
            with ThreadPoolExecutor(4) as pool:
                advance(dbs,models,pool,args.turns)
        if args.verify:
            check(dbs)


if __name__=='__main__':
    main()
