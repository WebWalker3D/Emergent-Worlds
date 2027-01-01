"""Local history forks, structured scenario files and paired experiments."""
import argparse
from contextlib import closing
import csv
import hashlib
import json
from pathlib import Path
import random
import sqlite3
import subprocess
import sys

import archive
import records
import diagnostics
import society
import survival
import verify


def read(path):
    db = sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True)
    db.row_factory = sqlite3.Row
    db.execute('BEGIN')
    return db


def create(folder):
    folder.mkdir(mode=0o700,parents=True,exist_ok=False)
    db = sqlite3.connect(folder/'alder.sqlite3')
    db.row_factory = sqlite3.Row
    return db


def fork(source, folder, tick=None):
    """Copy only settled simulation rows to a new schema, never raw DB pages."""
    with closing(read(source)) as old:
        latest = old.execute('SELECT MAX(tick) FROM worlds').fetchone()[0]
        if tick is None:
            tick = latest
        if not 0<=tick<=latest or not old.execute('SELECT 1 FROM worlds WHERE tick=?',(tick,)).fetchone():
            raise ValueError('Choose an existing settled turn')
        with closing(create(folder)) as db:
            archive.initialize(db,society.genesis)
            with db:
                if old.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='population_limits'").fetchone():
                    db.executemany('INSERT INTO population_limits VALUES(?,?)',
                                   old.execute('SELECT tick,cap FROM population_limits WHERE tick<=?',(tick,)))
                if old.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='publications'").fetchone():
                    db.executemany('INSERT INTO publications VALUES(?,?,?,?,?)',
                                   old.execute('SELECT * FROM publications WHERE tick<=?',(tick,)))
                for table in ('worlds','frames','attempts','names','ledger','gifts'):
                    db.execute('DELETE FROM '+table)
                    columns = [r['name'] for r in db.execute('PRAGMA table_info('+table+')')]
                    values = list(columns)
                    if table=='gifts':
                        values[columns.index('request_id')] = """CASE WHEN request_id GLOB 'gods.emergency.food.*'
                            THEN 'gods.emergency.food.export.' ELSE 'export.' END || id"""
                    # Failed calls can contain server error bodies. Only accepted decisions
                    # are required for replay and historical inference inspection.
                    where = " AND status IN ('accepted','browsed')" if table=='attempts' else ''
                    rows = old.execute('SELECT '+','.join(values)+' FROM '+table+' WHERE tick<=?'+where,(tick,))
                    db.executemany('INSERT INTO '+table+' VALUES('+','.join('?' for _ in columns)+')',rows)
                import history_index
                db.execute('DELETE FROM public_records')
                db.execute('DELETE FROM public_record_state')
                history_index.initialize(db)
            if db.execute('PRAGMA quick_check').fetchone()[0]!='ok':
                raise RuntimeError('Invalid archive copy')
            verify.verify(db)
    return tick


def metrics(db, tick):
    w = archive.unpack(db.execute('SELECT state FROM worlds WHERE tick=?',(tick,)).fetchone()[0])
    people = archive.residents(db,tick)
    money = sorted(p['coins']+p.get('savings',0) for p in people)
    n = len(money)
    total = sum(money)
    gini = sum((2*i-n-1)*x for i,x in enumerate(money,1))/(n*total) if total else 0
    row = next(records.series(db,tick,1))
    row.update(mean_health=round(sum(p.get('health',100) for p in people)/max(1,n),2),
               cash_gini=round(gini,5), towns=sum(t['founded'] is not None for t in w.get('lands',{}).values()),
               organizations=len(w.get('community',{}).get('groups',{})),
               positive_bonds=sum(sum(v>0 for v in p['relationships'].values()) for p in people),
               accepted_tokens=0)
    reg=w.get('agency',{})
    u=reg.get('unions',{})
    row.update(resident_groups=len(u.get('groups',{})),cultural_records=len(reg.get('entries',[])),
               affiliations=sum(len(p.get('affiliations',{})) for p in people),
               relationships=sum(bool(p.get('partner')) for p in people)//2,
               homes=len(reg.get('households',{}).get('homes',{})),
               techniques=sum(len(p.get('techniques',{})) for p in people),
               active_goals=sum(len(p.get('_goals',{})) for p in people),
               wildlife=sum(sum(s.values()) for s in w.get('community',{}).get('wildlife',{}).values()),
               institutions_by_type=dict(__import__('collections').Counter(g['kind'] for g in u.get('groups',{}).values())))
    for r in db.execute("SELECT response FROM attempts WHERE tick=? AND status='accepted'",(tick,)):
        usage = archive.unpack(r[0]).get('usage',{})
        row['accepted_tokens'] += (usage.get('prompt_tokens') or 0)+(usage.get('completion_tokens') or 0)
    return row


def export(path, output, start=0):
    with closing(read(path)) as db, output.open('x',encoding='utf8') as fp:
        for row in db.execute('SELECT tick FROM worlds WHERE tick>=? ORDER BY tick',(start,)):
            print(json.dumps(metrics(db,row['tick']),sort_keys=True),file=fp)


def scenario(definition, seed):
    """Declarative mods. No executable user code."""
    if set(definition)-{'food','stone','wood','treasury','population','randomize_traits','growth','information'}:
        raise ValueError('Unknown scenario parameter')
    w, people = society.genesis(great_people=True,ruleset=2)
    for key,limit in dict(food=w['pantry_capacity'],wood=1000,stone=1000,treasury=100000).items():
        if key in definition:
            value = definition[key]
            if type(value)!=int or not 0<=value<=limit:
                raise ValueError(key)
            w[key] = value
    count = definition.get('population',100)
    if type(count)!=int or not 2<=count<=100:
        raise ValueError('population must be 2..100')
    people = people[:count]
    for p in people:
        p['relationships'] = {k:v for k,v in p['relationships'].items() if int(k)<=count}
    if definition.get('randomize_traits'):
        traits = [p['trait'] for p in people]
        random.Random(seed).shuffle(traits)
        for p,trait in zip(people,traits):
            p['trait'] = trait
    if definition.get('information','global') not in ('global','local'):
        raise ValueError('Choose global or local information')
    if definition.get('information')=='local':
        w['information'] = 'local'
    if definition.get('growth'):
        w['growth'] = True
        w['growth_limit'] = survival.MAX_POPULATION
    return w, people


def matrix(config, root):
    plan = json.loads(config.read_text(encoding='utf8'))
    allowed = {'models','turns','replications','scenarios','seed','parallel','ollama_url','source','tick'}
    if set(plan)-allowed:
        raise ValueError('Unsupported experiment keys')
    models = plan['models']
    scenarios = plan.get('scenarios',[{}])
    reps = plan.get('replications',1)
    turns = plan['turns']
    if not models or not scenarios or not isinstance(models,list) or not isinstance(scenarios,list):
        raise ValueError('Set models and scenarios to nonempty lists')
    if type(reps)!=int or type(turns)!=int or min(reps,turns)<1:
        raise ValueError('Positive turns and replications required')
    if 'source' in plan and 'scenarios' in plan:
        raise ValueError('Branch an existing save or define fresh scenarios')
    if 'tick' in plan and 'source' not in plan:
        raise ValueError('A starting tick requires a source archive')
    for spec in models:
        if set(spec)-{'backend','model','language','society'} or spec['backend'] not in ('llama.cpp','ollama'):
            raise ValueError('Invalid model configuration')
        if spec['backend']=='ollama' and not spec.get('model'):
            raise ValueError('Ollama requires a model')
    root.mkdir(mode=0o700,parents=True,exist_ok=False)
    code = Path(__file__).resolve().parent
    files = {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(code.glob('*.py'))}
    manifest = dict(plan=plan, sources=files, python=sys.version)
    (root/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf8')
    with (root/'results.csv').open('x',newline='',encoding='utf8') as fp:
        writer = None
        for i,params in enumerate(scenarios):
            for rep in range(reps):
                seed = int(plan.get('seed',429))+rep
                for j,spec in enumerate(models):
                    dest = root/f'scenario-{i}-rep-{rep}-model-{j}'
                    if 'source' in plan:
                        start = fork(plan['source'], dest, plan.get('tick'))
                    else:
                        initial = scenario(params,seed)
                        with closing(create(dest)) as db:
                            archive.initialize(db,lambda:initial)
                        start = 0
                    cmd = [sys.executable,str(code/'go.py'),'--data',str(dest),'--no-browser','--port','0',
                           '--backend',spec['backend'],'--turns',str(turns),'--seed',str(seed),
                           '--resident-language',spec.get('language','en')]
                    if spec['backend']=='ollama':
                        cmd += ['--model',spec['model']]
                        if plan.get('ollama_url'):
                            cmd += ['--ollama-url',plan['ollama_url']]
                    if spec.get('society',True):
                        cmd.append('--society')
                    if 'parallel' in plan:
                        cmd += ['--parallel',str(plan['parallel'])]
                    subprocess.run(cmd,check=True)
                    source = dest/'alder.sqlite3'
                    with closing(read(source)) as db:
                        verify.verify(db,start+1)
                        end = archive.latest(db)['tick']
                        if end>start:
                            result = diagnostics.report(db,start+1,end)
                            (dest/'report.json').write_text(json.dumps(result,indent=2),encoding='utf8')
                        if end!=start+turns and archive.residents(db,end):
                            raise RuntimeError('Unexpected experiment length')
                        row = dict(run=dest.name,seed=seed,start=start,**metrics(db,end))
                        row['actions'] = json.dumps(row['actions'],sort_keys=True)
                        if writer is None:
                            writer = csv.DictWriter(fp,fieldnames=list(row))
                            writer.writeheader()
                        writer.writerow(row)
                        fp.flush()
                    export(source,dest/'metrics.jsonl',start)


def evidence(path,output,start=1):
    """Local, sensitive decision evidence. Unselected options need no invented reason."""
    with closing(read(path)) as db, output.open('xb') as fp:
        output.chmod(0o600)
        end=archive.latest(db)['tick']
        sql="""SELECT a.id,a.tick,a.pid,a.status,a.request,a.response,a.decision,
               f.effect,f.links,l.data FROM attempts a
               LEFT JOIN frames f ON f.tick=a.tick AND f.pid=a.pid AND f.attempt=a.id
               LEFT JOIN ledger l ON l.tick=f.tick AND l.pid=f.pid
               WHERE a.tick BETWEEN ? AND ? ORDER BY a.tick,a.id"""
        for r in db.execute(sql,(start,end)):
            req=archive.unpack(r['request']) if r['request'] else {}
            decision=archive.unpack(r['decision']) if r['decision'] else None
            trace=archive.unpack(r['data']) if r['data'] else {}
            raw=archive.unpack(r['response']) if r['response'] else {}
            offered=req.get('options',{})
            chosen=(decision or {}).get('action')
            data=dict(attempt=r['id'],tick=r['tick'],pid=r['pid'],status=r['status'],
                      selected=chosen,decision=decision,offered=offered,
                      unselected=[k for k in offered if k!=chosen] if chosen else None,
                      recall=[m['tick'] for m in req.get('memories',[])],
                      usage=raw.get('usage') if isinstance(raw,dict) else None,
                      resolution=trace.get('outcome','unclassified') if r['effect'] is not None else None,
                      trace=trace,effect=r['effect'],links=archive.unpack(r['links']) if r['links'] else [])
            fp.write((json.dumps(data,ensure_ascii=False)+'\n').encode())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='action',required=True)
    for name in ('fork','export','run','evidence'):
        sub = commands.add_parser(name)
        sub.add_argument('source',type=Path)
        sub.add_argument('output',type=Path)
        if name=='evidence':
            sub.add_argument('--start',type=int,default=1)
        if name=='fork':
            sub.add_argument('--tick',type=int)
    summary = commands.add_parser('report')
    summary.add_argument('source',type=Path)
    summary.add_argument('--start',type=int)
    summary.add_argument('--end',type=int)
    args = parser.parse_args()
    if args.action=='report':
        with closing(read(args.source)) as db:
            end = args.end if args.end is not None else archive.latest(db)['tick']
            start = args.start if args.start is not None else max(1,end-47)
            print(json.dumps(diagnostics.report(db,start,end),indent=2))
        return
    if args.action=='fork':
        fork(args.source,args.output,args.tick)
    elif args.action=='evidence':
        evidence(args.source,args.output,args.start)
    elif args.action=='export':
        export(args.source,args.output)
    else:
        matrix(args.source,args.output)


if __name__=='__main__':
    main()
