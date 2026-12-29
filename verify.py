"""Replay actual recorded choices and compare every resulting stateframe."""
import argparse
import json
import archive as store
import society


def verify(db, start=1, backfill=False):
    last = store.latest(db)['tick']
    for tick in range(start, last+1):
        people = store.residents(db, tick-1)
        result = store.residents(db, tick)
        prior, expected = [store.unpack(row[0]) for row in db.execute(
            "SELECT state FROM worlds WHERE tick IN (?,?) ORDER BY tick", (tick-1, tick))]
        calls = db.execute("""SELECT a.pid,a.decision,a.response FROM attempts a JOIN frames f
                  ON f.attempt=a.id AND f.pid=a.pid AND f.tick=a.tick
                  WHERE a.status='accepted' AND a.tick=?""", (tick,))
        decisions = {}
        for row in calls:
            d = store.unpack(row['decision'])
            raw = store.unpack(row['response'])['choices'][0]['message']['content']
            if {k:v.strip() for k,v in json.loads(raw).items()} != d:
                raise ValueError('Decision differs from model response')
            decisions[row['pid']] = d
        audit = {}
        society.resolve(prior, people, decisions, audit, enable="civ" in expected, registry="names" in expected, expansion="lands" in expected)
        if len(decisions)!=100 or prior!=expected or people!=result:
            raise ValueError(f'Turn {tick} does not reproduce saved states')
        existing = {r[0]:store.unpack(r[1]) for r in db.execute(
            'SELECT pid,data FROM ledger WHERE tick=?', (tick,))}
        if existing and existing != audit:
            raise ValueError(f'Turn {tick} ledger mismatch')
        if backfill and not existing:
            with db:
                db.executemany('INSERT INTO ledger VALUES(?,?,?)',
                               [(tick,pid,store.pack(entry)) for pid,entry in audit.items()])
        print(f'Turn {tick}: 100 decisions, 100 personal stateframes and world verified')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--backfill',action='store_true')
    parser.add_argument('--start',type=int,default=1)
    args=parser.parse_args()
    verify(store.connect(not args.backfill),args.start,args.backfill)
