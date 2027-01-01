"""Exercise settlement and replay in memory with synthetic choices and no model."""
import argparse
from collections import Counter
import json
import random
import sqlite3

import archive
import agency
import lab
import society
import verify


def run(turns, seed):
    db = sqlite3.connect(':memory:')
    db.row_factory = sqlite3.Row
    archive.initialize(db, lambda: lab.scenario(dict(information='local', growth=True), seed))
    counts = Counter()
    for shift in range(turns):
        world = archive.latest(db)
        people = archive.residents(db, shift)
        decisions, calls, audit = {}, {}, {}
        for person in people:
            pid = person['id']
            rng=random.Random(seed ^ (pid + shift*10007))
            page=rng.choice(agency.domains(world,person) or [None]) if "agency" in world else None
            available = society.options(world, people, agency.view(person,page))
            action = random.Random((1000 * shift + pid) ^ seed).choice(sorted(available))
            # Keep the scenario running long enough to reach later technologies.
            if person['food'] < 2 and world['food'] < 200:
                action = next((k for k in ('harvest', 'fish', 'forage', 'rest')
                               if k in available), 'rest')
            if person['energy'] < 15:
                action = 'rest'
            counts[action] += 1
            decision = dict(action=action, speech='2', reason='testing')
            if page:
                decision['page']=page
            decisions[pid] = decision
            response = dict(choices=[dict(message=dict(content=json.dumps(decision)))])
            attempt = db.execute(
                "INSERT INTO attempts(tick,pid,status,request,response,decision) "
                "VALUES(?,?,'accepted',?,?,?)",
                (shift+1, pid, archive.pack({}), archive.pack(response), archive.pack(decision))
            ).lastrowid
            calls[pid] = (attempt, decision)
        effects, events, links = society.resolve(
            world, people, decisions, audit, enable=True, registry=True, expansion=True,
            survival=not shift, employment=True, community=True, justice=True, version=agency.VERSION)
        agency.inquiry.settle(db,world,people,effects)
        archive.save(db, world, people, calls, effects, events, links, audit)
        db.commit()
        if any(min(p['food'], p['coins'], p['energy']) < 0 for p in people):
            raise ValueError(f'Negative resident balance on turn {shift+1}')
        if min(world[k] for k in ('treasury', 'wood', 'stone', 'food')) < 0:
            raise ValueError(f'Negative common balance on turn {shift+1}')
    verify.verify(db)
    print(f'{sum(counts.values())} synthetic decisions across {len(counts)} actions')
    db.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--turns', type=int, default=120)
    parser.add_argument('--seed', type=int, default=0, help='Choice seed')
    args = parser.parse_args()
    if args.turns < 1:
        parser.error('--turns must be positive')
    run(args.turns, args.seed)
