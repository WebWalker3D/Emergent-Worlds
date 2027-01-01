"""Town courts require a vote. Only settled losses can become claims."""
import random

ACTIONS = {'pickpocket', 'court_motion', 'defend', 'uphold', 'dismiss'}
HEARING = ('reported', 'mediated')


def begin(w):
    c = w['community']
    if 'justice' not in c:
        c['justice'] = dict(since=w['tick'], closed=[])


def describe(case):
    return case.get('loss', '2 food')


def options(w, people, p, out, urgent):
    c, town, pid = w['community'], p['town'], p['id']
    g = c['councils'][town]
    if not g['motion']:
        verb = 'Repeal' if g.get('court') else 'Establish'
        out['court_motion'] = (verb+' a peer court for theft by town vote',None)
    nearby = [q for q in people if q['town']==town and q['place']==p['place']
              and q['id']!=pid and q['coins'] and q['age']>=18]
    if nearby:
        q = nearby[(w['tick']+pid)%len(nearby)]
        out['pickpocket'] = (f"Risk stealing 1 coin from {q['name']} (50% chance, damages trust)",q['id'])
    hearings(c,g,w['tick'],town,pid,urgent)


def hearings(c,g,tick,town,pid,urgent):
    if not g.get('court'):
        return
    # Bind a single hearing before the lottery, so both ballot choices refer to it.
    eligible = [(k,r) for k,r in c['cases'].items() if r['town']==town
                and r['stage'] in HEARING and 'filed' in r and pid!=r['victim']]
    for k,r in eligible:
        if pid==r['actor'] and tick<r['filed']+2 and 'defense' not in r:
            urgent['defend'] = (f"Case {k}: answer the {describe(r)} claim by #{r['victim']} in speech",k)
            return
    for k,r in eligible:
        if pid==r['actor'] or str(pid) in r['votes'] or tick<r['filed']+2:
            continue
        urgent['uphold'] = (f"Uphold case {k} and request one coin in restitution",k)
        urgent['dismiss'] = (f"Dismiss case {k} without restitution",k)
        break


def context(w,p):
    c = w['community']
    g = c['councils'].get(p['town'])
    if not g or not g.get('court'):
        return
    yield "Peer court open. Participation voluntary."
    # Use the same binding rule as the offered actions, including multiple open cases.
    urgent = {}
    hearings(c,g,w['tick'],p['town'],p['id'],urgent)
    if urgent:
        k = next(iter(urgent.values()))[1]
        yield evidence(k,c['cases'][k])
    else:
        for k,r in c['cases'].items():
            if p['id'] in (r['actor'],r['victim']) and 'filed' in r:
                yield evidence(k,r)
                break


def evidence(k,r):
    return (f"Case {k} ({r['stage']}): T{r['tick']} #{r['actor']} took {describe(r)} "
            f"from #{r['victim']}. Claim: {r.get('claim','')!r}. Reply: {r.get('defense','')!r}.")


def close(w,k,outcome,tick,events):
    c = w['community']
    case = c['cases'].pop(k)
    closed = c['justice']['closed']
    closed.append(dict(case,id=k,outcome=outcome,closed=tick))
    del closed[:-40]
    events.append(f"{case['town']} case {k} closed: {outcome}.")


def act(w,people,p,a,target,speech,messages,events,links):
    import civic
    c,pid,tick = w['community'],p['id'],w['tick']+1
    g = c['councils'][p['town']]
    if a=='court_motion':
        if g['motion']:
            return 'Another motion reached the floor first.'
        g['motion'] = dict(author=pid,policy='court',value=not g.get('court',False),ballots={},end=tick+8)
        events.append(f"{p['name']} proposed a vote on the peer court in {p['town']}.")
        return events[-1]
    if a=='pickpocket':
        q = people[target]
        success = q['coins']>0 and random.Random(f"coin:{tick}:{pid}").random()<.5
        if success:
            q['coins'] -= 1
            p['coins'] += 1
            civic.council.incident(w,q,p,'1 coin')
        else:
            civic.reputation(p,'trust',-1)
        verb = 'stole' if success else 'failed to steal'
        detail = f"{p['name']} {verb} one coin from {q['name']}."
        links.append(dict(actor=pid,target=target,detail=detail))
        messages[target].append(detail)
        return detail
    r = c['cases'].get(target)
    if not r or r['stage'] not in HEARING:
        return 'Claim already resolved.'
    if a=='defend':
        if not speech:
            return 'No statement submitted.'
        r['defense'] = speech[:80]
        messages[r['victim']].append(f"Case {target} response: {r['defense']}")
        return f"Answered case {target}: {r['defense']}"
    r['votes'][str(pid)] = a
    return f"Case {target}: voted to {a}."


def finish(w,people,messages,events):
    import civic
    alive = {p['id']:p for p in people if not p.get('died')}
    c,tick = w['community'],w['tick']
    for k,r in list(c['cases'].items()):
        parties = (r['actor'],r['victim'])
        if any(i not in alive for i in parties):
            close(w,k,'party deceased',tick,events)
            continue
        if r['stage'] in HEARING and 'filed' in r and tick>=r['filed']+7:
            votes = list(r['votes'].values())
            count = votes.count('uphold')
            if not c['councils'][r['town']].get('court') or len(votes)<2 or 2*count==len(votes):
                close(w,k,'no ruling',tick,events)
                continue
            if 2*count<len(votes):
                close(w,k,'dismissed',tick,events)
                continue
            r.update(stage='upheld',verdict=tick)
            civic.reputation(alive[r['actor']],'accountability',-1)
            detail = f"Case {k} upheld. One coin requested. Payment remains voluntary."
            events.append(detail)
            for pid in parties:
                messages[pid].append(detail)
        if tick-r.get('filed',r['tick'])>=20:
            close(w,k,'unpaid' if r['stage']=='upheld' else 'expired',tick,events)
