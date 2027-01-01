"""Public facts projected from settled state. Never project raw memories or decisions.

The writer owns the transaction. Historical backfill streams adjacent worlds.
Ordinal IDs are stable across restart, backfill and branches retaining a prefix.
"""
import re
import unicodedata

import archive
import progress


def _plain(value):
    clean = ''.join(' ' if unicodedata.category(c).startswith('C') else c for c in str(value))
    return ' '.join(clean.split())[:160]


def _schema(db):
    db.execute('''CREATE TABLE IF NOT EXISTS public_records(
        id INTEGER PRIMARY KEY,tick INTEGER,kind TEXT,pid INTEGER,subject TEXT,text TEXT)''')
    for name,columns in [('kind','kind,id'),('person','pid,id'),
                         ('topic','kind,subject,tick,id'),('when','tick,id')]:
        db.execute(f'CREATE INDEX IF NOT EXISTS records_{name} ON public_records({columns})')
    db.execute('''CREATE TABLE IF NOT EXISTS public_record_state(
        id INTEGER PRIMARY KEY CHECK(id=1), through_tick INTEGER NOT NULL)''')
    db.execute('CREATE INDEX IF NOT EXISTS opening_day ON publications(visible,id)')


def _prior(db,tick):
    row = db.execute('SELECT state FROM worlds WHERE tick=?',(tick-1,)).fetchone()
    return archive.unpack(row[0]) if row else {}


def initialize(db):
    _schema(db)
    row = db.execute('SELECT through_tick FROM public_record_state WHERE id=1').fetchone()
    start = row[0]+1 if row else 0
    previous = None
    for tick,blob in db.execute('SELECT tick,state FROM worlds WHERE tick>=? ORDER BY tick',(start,)):
        if previous is None:
            previous = _prior(db,tick)
        w = archive.unpack(blob)
        _write(db,w,previous)
        previous = w


def append(db,w):
    _write(db,w,_prior(db,w['tick']))


def _people(db,w,emit):
    tick = w['tick']
    for pid,action,blob in db.execute("""SELECT pid,action,state FROM frames
          WHERE tick=? AND action IN ('arrival','birth','immigration','accept_guardian') ORDER BY pid""",(tick,)):
        p = archive.unpack(blob)
        if action=='accept_guardian':
            if p.get('guardian'):
                emit('family',pid,p['guardian'],f"#{pid} accepted guardianship by #{p['guardian']}.")
            continue
        name = p['name']
        event = {'arrival':'Founder','birth':'Birth','immigration':'Arrival'}[action]
        emit('person',pid,name,f"{event} #{pid} {name}.")
        if action=='birth' and p.get('parent'):
            emit('family',pid,p['parent'],f"#{pid} born to #{p['parent']}.")
    for key,died in w.get('life',{}).get('memorial',{}).items():
        if died==tick:
            row = db.execute('SELECT state FROM frames WHERE tick=? AND pid=?',(tick,int(key))).fetchone()
            if row:
                p = archive.unpack(row[0])
                emit('death',int(key),p['name'],f"#{key} {p['name']} died at age {p['age']}.")
    for rec in w.get('names',{}).get('records',[]):
        if (rec.get('tick')==tick and rec.get('status')=='accepted'
                and rec.get('key')==f"person:{rec['pid']}"):
            emit('person',rec['pid'],rec['new'],f"{rec['old']} adopted the name {rec['new']}.")
        elif rec.get('tick')==tick and rec.get('status')=='accepted':
            note = f"{rec['old']} renamed {rec['new']}."
            if rec.get('honoree'):
                note += f" Dedicated to #{rec['honoree']}."
            emit('government',rec.get('proposer',rec['pid']),rec['key'],note)
    # The relationship register also holds public chat. Only structured
    # settlement phrases about actual bonds are eligible. Discard all suffixes.
    phrases = ('agreed to friendship','agreed to best friendship','agreed to dating',
               'agreed to marriage','agreed to adoption','agreed to resume marriage',
               'ended friendship with','ended relationship with','separated from')
    for r in w.get('agency',{}).get('households',{}).get('stories',[]):
        if r['tick']!=tick or not r.get('target'):
            continue
        a,b = r['actor'],r['target']
        for phrase in phrases:
            fact = (f"#{a} and #{b} {phrase}." if phrase.startswith('agreed') else
                    f"#{a} {phrase} #{b}.")
            if r['detail'].startswith(fact):
                emit('family',a,b,fact)
                break


def _projects(db,w,emit):
    tick = w['tick']
    labels = w.get('names',{}).get('labels',{})
    projects,lands = w.get('projects',{}),w.get('lands',{})
    sql = """SELECT f.pid,f.action,f.effect,l.data FROM frames f LEFT JOIN ledger l
        ON l.tick=f.tick AND l.pid=f.pid
        WHERE f.tick=? AND f.action IN ('build','develop','housing','tend','maintain','study','explore','apply')
        ORDER BY f.pid"""
    for pid,a,effect,blob in db.execute(sql,(tick,)):
        log = archive.unpack(blob) if blob else {}
        delta = log.get('changes',{})
        target = log.get('target')
        if a=='tend':
            if not log.get('fallback_used'):
                continue
            a,target = log.get('fallback'),log.get('fallback_target')
        if a in ('study','explore','apply') and target in progress.CATALOG:
            name = progress.CATALOG[target]['name']
            for task in ('research','prototype'):
                old,new = delta.get(name+' '+task,(0,0))
                if new>old:
                    emit('technology',pid,target,f"#{pid} contributed {new-old} {task} to {name}.")
        elif a in ('build','develop'):
            pool = projects if a=='build' else lands
            suffixes = (' progress',' level') if a=='build' else (' · work',' · level')
            if (isinstance(target,str) and target in pool and
                    any(target+suffix in delta and delta[target+suffix][0]!=delta[target+suffix][1]
                        for suffix in suffixes)):
                emit('project',pid,target,f"#{pid} contributed construction work to {target}.")
                continue
            # Pre-ledger frames only. A failed choice or a quote later in the
            # effect never counts, even if it names a real project.
            if blob:
                continue
            for k in pool:
                label = re.escape(labels.get(k,k))
                pattern = (rf'Added [1-9][0-9]* work to {label} using 2 wood and 2 stone\.'
                           if a=='build' else rf'Contributed [1-9][0-9]* building work in {label}\.')
                if re.match(pattern,effect):
                    emit('project',pid,k,f"#{pid} contributed construction work to {k}.")
                    break
        elif a=='housing' and target in lands and target+' · capacity' in delta:
            old,new = delta[target+' · capacity']
            if new>old:
                emit('project',pid,target,f"#{pid} added {new-old} beds in {target}.")
        elif a=='maintain' and isinstance(target,str) and effect.startswith('Repaired '+target+'.'):
            row = db.execute('SELECT state FROM frames WHERE tick=? AND pid=?',(tick,pid)).fetchone()
            town = archive.unpack(row[0])['town']
            emit('project',pid,f'facility:{town}:{target}',f"#{pid} repaired {target} in {town}.")
    for name,site in lands.items():
        if site.get('founded')==tick and site.get('founder'):
            emit('project',site['founder'],name,f"#{site['founder']} founded {name}.")
    for town,site in w.get('community',{}).get('towns',{}).items():
        for kind,b in site.get('buildings',{}).items():
            if b.get('built')==tick:
                emit('project',b['builder'],f'facility:{town}:{kind}',f"#{b['builder']} built {kind} in {town}.")
    for town,site in w.get('agency',{}).get('services',{}).items():
        for kind,b in site.get('built',{}).items():
            if b.get('tick')==tick:
                emit('project',b['builder'],f'facility:{town}:{kind}',f"#{b['builder']} built {kind} in {town}.")

    for town,port in w.get('agency',{}).get('transit',{}).get('ports',{}).items():
        if port.get('since')==tick:
            emit('project',port['builder'],f'facility:{town}:Port',f"#{port['builder']} built the port in {town}.")


def _crises(w):
    c = w.get('civ',{})
    flags = {'power':c.get('shortage',0)>0,'meals':w.get('life',{}).get('missed',c.get('missed',0))>0,
             'drought':bool(c.get('crisis')), 'pollution':c.get('pollution',0)>=35,
             'weather':w.get('weather')=='Storm'}
    for town,site in w.get('agency',{}).get('services',{}).items():
        flags['fire '+town] = bool(site.get('fire'))
    return flags


def _civic(w,prior,emit):
    tick,c = w['tick'],w.get('community',{})
    for key,record in w.get('civ',{}).get('known',{}).items():
        if record.get('tick')==tick:
            title = progress.CATALOG.get(key,{}).get('name',key)
            emit('technology',record.get('pid'),key,f"Technology recorded: {title}.")
    if prior and w.get('policy') and prior.get('policy')!=w['policy']:
        emit('government',None,'Alderfall','Food policy changed to '+w['policy']+'.')
    for r in c.get('elections',[]):
        if r['tick']==tick:
            result = f"elected #{r['winner']}" if r['winner'] else 'had no election winner'
            emit('government',r['winner'],r['town'],r['town']+' '+result+'.')
    for r in c.get('votes',[]):
        if r['end']==tick:
            vote = 'adopted' if r['passed'] else 'rejected'
            emit('government',r.get('author'),r['town'],f"{r['town']} {vote} {r['policy']} = {r['value']}.")
    agency = w.get('agency',{})
    for r in agency.get('unions',{}).get('recent',[]):
        if r.get('tick')==tick and 'policy' in r and 'result' in r:
            emit('government',r['actor'],r['town'],
                 f"{r['town']} referendum {r['policy']} = {r['value']}: {r['result']}.")
    h = agency.get('hearings',{})
    for town,code in h.get('codes',{}).items():
        if code.get('adopted')==tick:
            emit('government',code['author'],town,f"{town} adopted local code. {code['text']}")
    for r in h.get('votes',[]):
        if r['end']==tick and r.get('repeal') and r.get('passed'):
            emit('government',r['author'],r['town'],r['town']+' repealed its supplemental code.')
    for post in c.get('board',[]):
        if post.get('tick')==tick:
            emit('testimony',post['author'],post['town'],f"Public statement by #{post['author']}: {post['text']}")
    past,now = _crises(prior),_crises(w)
    descriptions = dict(power='Power deficit',meals='Missed meals',drought='Drought',
                        pollution='High pollution',weather='Storm')
    for key in sorted(past.keys()|now.keys()):
        if bool(past.get(key))!=bool(now.get(key)):
            emit('crisis',None,key.split()[0],descriptions.get(key,key)+(' began.' if now.get(key) else ' ended.'))
    old = prior.get('agency',{}).get('hearings',{}).get('cases',{})
    for c in [*h.get('cases',{}).values(),*(r for r in h.get('closed',[]) if r['closed']==tick)]:
        for pid,text in c.get('testimony',{}).items():
            if pid not in old.get(c['id'],{}).get('testimony',{}):
                emit('testimony',int(pid),c['id'],f"Witness statement (unverified) by #{pid}: {text}")


def _publications(db,w,emit):
    tick = w['tick']
    for key,b in w.get('community',{}).get('library',{}).items():
        if b['tick']==tick:
            emit('publication',b['author'],key,b['kind']+' by #'+str(b['author'])+': '+b['text'])
    for blob, in db.execute('SELECT data FROM publications WHERE visible=? ORDER BY id',(tick,)):
        entry = archive.unpack(blob)
        if (entry.get('published') and entry.get('opens',0)<=tick and
                entry.get('kind') in ('publish','issue','question','answer','rumor','fact-check','review')
                and 'recipient' not in entry):
            emit('publication',entry['author'],entry['id'],
                 f"{entry['kind']} by #{entry['author']}: {entry['text']}")


def _write(db,w,prior):
    tick = w['tick']
    rows = []
    def emit(kind,pid,subject,text):
        rows.append((tick*100000+len(rows)+1,tick,kind,pid,_plain(subject),_plain(text)))
    _people(db,w,emit)
    _projects(db,w,emit)
    _civic(w,prior,emit)
    _publications(db,w,emit)
    if len(rows)>=100000:
        raise ValueError('Too many public records for one settlement')
    db.executemany('INSERT OR IGNORE INTO public_records VALUES(?,?,?,?,?,?)',rows)
    db.execute('''INSERT INTO public_record_state VALUES(1,?)
        ON CONFLICT(id) DO UPDATE SET through_tick=max(through_tick,excluded.through_tick)''',(tick,))
