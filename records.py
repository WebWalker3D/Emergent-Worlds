"""Bounded archive queries shared by observer and experiment exports."""
from collections import Counter
import json
import archive


def summary(db, tick, world, events):
    civ, life = world.get('civ',{}), world.get('life',{})
    metrics = world.get('community',{}).get('metrics',{})
    actions = Counter(r[0] for r in db.execute('SELECT action FROM frames WHERE tick=?',(tick,)))
    attempts, failures = db.execute("""SELECT COUNT(*), COUNT(CASE WHEN status='failed' THEN 1 END)
                                       FROM attempts WHERE tick=?""",(tick,)).fetchone()
    overflow = next((s.split()[2] for s in events if s.startswith('Storage full. ')), '0')
    population = sum(actions.values()) - sum(t==tick for t in life.get('memorial',{}).values())
    population -= sum(d['kind']=='m_move' for d in world.get('foreign',{}).get('dispatches',[]))
    return dict(tick=tick, population=population, food=world['food'], wood=world['wood'],
                stone=world['stone'], treasury=world['treasury'], power=civ.get('power',0),
                shortage=civ.get('shortage',0), generated=metrics.get('generated'),
                waste=metrics.get('wasted',int(overflow) if overflow.isdecimal() else 0),
                missed=life.get('missed',0), pollution=civ.get('pollution',0), era=civ.get('era',0),
                births=life.get('births',0), deaths=life.get('deaths',0), actions=dict(actions),
                attempts=attempts, failures=failures)


def series(db, end, count=48):
    for r in db.execute('SELECT * FROM worlds WHERE tick BETWEEN ? AND ? ORDER BY tick',
                        (max(0,end-count+1),end)):
        yield summary(db,r['tick'],archive.unpack(r['state']),json.loads(r['events']))


def snapshot(db,tick):
    row = db.execute('SELECT * FROM worlds WHERE tick=?',(tick,)).fetchone()
    if not row:
        return None
    w = archive.unpack(row['state'])
    people = []
    for r in db.execute('SELECT state,action,effect FROM frames WHERE tick=? ORDER BY pid',(tick,)):
        p = archive.unpack(r['state'])
        if not (p.get('died') or p.get('departed')):
            people.append(dict(p,action=r['action'],effect=r['effect']))
    return dict(world=w,people=people,events=json.loads(row['events']))
