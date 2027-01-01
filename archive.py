"""Append-only stateframes, decision attempts and world history."""
import os
import json
import sqlite3
import time
import zlib
from pathlib import Path
import gifts
import survival

DB = Path(os.environ.get('EW_DB',Path(__file__).with_name('alder.sqlite3'))).resolve()
MODEL = 'Qwen3-4B-Instruct-2507-Q4_K_M'


def pack(value):
    return zlib.compress(json.dumps(value, ensure_ascii=False, separators=(',', ':')).encode(), 4)


def unpack(blob):
    return json.loads(zlib.decompress(blob))


def connect(readonly=False):
    db = sqlite3.connect(f'{DB.as_uri()}?mode=ro' if readonly else DB, uri=readonly, timeout=30)
    db.row_factory = sqlite3.Row
    return db


SPEEDS = {'full': 1, 'half': 0.5, 'quarter': 0.25, 'pause': 0}


def speed(db):
    # Read-only observers can open archives from before pacing was available.
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='clock_control'").fetchone():
        return 'full'
    return db.execute("SELECT speed FROM clock_control WHERE id=1").fetchone()[0]


def population_change(db, tick):
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='population_limits' AND type='table'").fetchone():
        return None
    row = db.execute("SELECT cap FROM population_limits WHERE tick=?", (tick,)).fetchone()
    return row[0] if row else None


def apply_population_change(db, world, events):
    cap = population_change(db, world['tick'])
    if cap is not None:
        if not 1 <= cap <= survival.MAX_POPULATION:
            raise ValueError("Invalid population limit")
        world.pop('growth', None)
        world.pop('growth_limit', None)
        world['life']['target'] = cap
        events.append(f"The owner set the living population limit to {cap}.")


def initialize(db, genesis):
    db.executescript("""
    PRAGMA journal_mode=WAL;
    CREATE TABLE IF NOT EXISTS worlds(
        tick INTEGER PRIMARY KEY, created REAL, state BLOB, events TEXT);
    CREATE TABLE IF NOT EXISTS frames(
        tick INTEGER, pid INTEGER, action TEXT, effect TEXT, memory TEXT, state BLOB,
        links BLOB, attempt INTEGER, PRIMARY KEY(tick,pid));
    CREATE INDEX IF NOT EXISTS past ON frames(pid,tick);
    CREATE INDEX IF NOT EXISTS actions ON frames(action,tick,pid);
    CREATE TABLE IF NOT EXISTS attempts(
        id INTEGER PRIMARY KEY, tick INTEGER, pid INTEGER, started REAL, ended REAL,
        status TEXT, request BLOB, response BLOB, error TEXT, decision BLOB);
    CREATE INDEX IF NOT EXISTS traces ON attempts(tick,pid);
    CREATE INDEX IF NOT EXISTS personal_calls ON attempts(pid,id);
    CREATE INDEX IF NOT EXISTS call_status ON attempts(status,id);
    CREATE TABLE IF NOT EXISTS ledger(
        tick INTEGER, pid INTEGER, data BLOB, PRIMARY KEY(tick,pid));
    CREATE TABLE IF NOT EXISTS names(
        id INTEGER PRIMARY KEY, tick INTEGER, subject TEXT, pid INTEGER, data BLOB);
    CREATE INDEX IF NOT EXISTS name_history ON names(subject,id);
    CREATE UNIQUE INDEX IF NOT EXISTS chosen ON attempts(tick,pid) WHERE status='accepted';
    CREATE TABLE IF NOT EXISTS publications(
        id INTEGER PRIMARY KEY, tick INTEGER, visible INTEGER, work TEXT, data BLOB);
    CREATE INDEX IF NOT EXISTS reading_room ON publications(work,id);
    CREATE TABLE IF NOT EXISTS population_limits(
        tick INTEGER PRIMARY KEY CHECK(tick>0), cap INTEGER NOT NULL CHECK(cap>=1));
    CREATE TABLE IF NOT EXISTS clock_control(
        id INTEGER PRIMARY KEY CHECK(id=1),
        speed TEXT NOT NULL CHECK(speed IN ('full','half','quarter','pause')),
        seconds_per_call REAL);
    INSERT OR IGNORE INTO clock_control VALUES(1,'full',NULL);
    CREATE TABLE IF NOT EXISTS health(id INTEGER PRIMARY KEY,updated REAL, note TEXT);
    CREATE TABLE IF NOT EXISTS broadcast(id INTEGER PRIMARY KEY, payload BLOB);
    """)
    gifts.initialize(db)
    import history_index
    history_index.initialize(db)
    with db:
        prior = db.execute('SELECT payload FROM broadcast WHERE id=1').fetchone()
        if prior:
            for slot in unpack(prior[0])['slots']:
                db.execute("UPDATE attempts SET response=? WHERE id=? AND status='running'",
                           (pack({'partial': slot['text']}), slot['id']))
            db.execute('DELETE FROM broadcast')
        db.execute("UPDATE attempts SET status='interrupted',ended=?,error='Worker restarted before response was recorded' WHERE status='running'", (time.time(),))
        if not db.execute('SELECT 1 FROM worlds LIMIT 1').fetchone():
            world, people = genesis()
            save(db, world, people, {}, {}, [f'{len(people)} settlers founded Alderfall.'], [])


def save(db, world, people, choices, effects, events, links, audit=None):
    tick = world['tick']
    for entry in world.get('agency',{}).get('entries',[]):
        if entry.get('published'):
            db.execute('INSERT INTO publications(tick,visible,work,data) VALUES(?,?,?,?)',
                       (tick,max(tick,entry.get('opens',0)),entry['id'],pack(entry)))
    for record in world.get('names',{}).get('records',[]):
        db.execute('INSERT INTO names(tick,subject,pid,data) VALUES(?,?,?,?)',
                   (tick,record['key'],record['pid'],pack(record)))
    db.execute("INSERT INTO worlds VALUES(?,?,?,?)", (tick, time.time(), pack(world), json.dumps(events)))
    for p in people:
        pid = p['id']
        related = [x for x in links if pid in (x['actor'], x['target'])]
        if not tick:
            aid, action = None, 'arrival'
            memory = effect = f"I settled in {p['place']} as a {p['role'].lower()}. {p['motivation']}"
        elif p.get('arrived') == tick:
            aid, action, memory, effect = None, 'immigration', effects[pid], effects[pid]
        elif p.get('born') == tick:
            # A newborn starts with a memory and first state, before any model call.
            aid, action = None, 'birth'
            memory = effect = effects[pid]
        else:
            if audit is not None:
                db.execute("INSERT INTO ledger VALUES(?,?,?)", (tick, pid, pack(audit[pid])))
            aid, d = choices[pid]
            action, effect = d['action'], effects[pid]
            memory = (f"{action}: {effect}" if d.get('page') else
                      f"{action}: {effect} Goal at the time: {d['reason']}")
        db.execute("INSERT INTO frames VALUES(?,?,?,?,?,?,?,?)",
                   (tick, pid, action, effect, memory, pack(p), pack(related), aid))
    import history_index
    history_index.append(db,world)


def latest(db):
    return unpack(db.execute("SELECT state FROM worlds ORDER BY tick DESC LIMIT 1").fetchone()[0])


def residents(db, tick, *, include_dead=False):
    """Return the next turn's actors, or all frames saved at this boundary."""
    rows = db.execute("SELECT state FROM frames WHERE tick=? ORDER BY pid", (tick,))
    people = (unpack(row[0]) for row in rows)
    return [p for p in people if include_dead or not (p.get('died') or p.get('departed'))]


def recall(db, tick, pid):
    past = db.execute('SELECT tick,memory,action,links FROM frames WHERE pid=? AND tick<? ORDER BY tick DESC LIMIT 48',
                      (pid, tick)).fetchall()
    selected = list(past[:3])
    older = past[3:]
    if older:
        # Resurface a rotating social memory or a different experience.
        social = [r for r in older if unpack(r['links'])]
        varied = [r for r in older if r['action'] not in {s['action'] for s in selected}]
        pool = social or varied or older
        selected.append(pool[(tick + pid) % len(pool)])
    if len(past) == 48:
        # This range starts at the person's own first frame, which can be
        # thousands of turns after the founding. Preserve the founder rotation.
        first = db.execute('SELECT MIN(tick) FROM frames WHERE pid=?', (pid,)).fetchone()[0]
        span = past[-1]['tick'] - first
        if span > 0:
            remote = first + (pid * 631 + tick * 103) % span
            selected.append(db.execute('''SELECT tick,memory FROM frames WHERE pid=? AND tick<=?
                                          ORDER BY tick DESC LIMIT 1''', (pid, remote)).fetchone())
    return [{'tick': r['tick'], 'memory': r['memory'][:300]} for r in selected]


def honor_roll(db,w,decisions=None):
    """Bound prompt retrieval separately from exact lookup of nominations."""
    if w.get('agency',{}).get('version',0)<4:
        return
    memorial=w['life']['memorial']
    if decisions is None:
        ids=list(memorial)
        offset=(w['tick']//4)*6%max(1,len(ids))
        ids=(ids[offset:]+ids[:offset])[:6]
    else:
        ids={d.get('speech','').strip().lstrip('#').replace(':',' ').replace(',',' ').split(' ')[0]
             for d in decisions.values() if d['action']=='dedicate'}
    index=w.setdefault('_honorees',{})
    for key in ids:
        if key in memorial and key not in index:
            r=db.execute('SELECT state FROM frames WHERE tick=? AND pid=?',(memorial[key],int(key))).fetchone()
            if r:
                index[key]=unpack(r[0])['name']
