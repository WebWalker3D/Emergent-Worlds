"""Municipal ballots, autonomous budgets, intercity agreements and restitution."""
import civic
import justice

ACTIONS = justice.ACTIONS | {'stand','elect','motion','aye','nay','subsidize','treaty','ratify','terminate',
           'complain','mediate','compensate','pardon'}
POLICIES = ('autonomy','grid_pay','conservation','open_trade')


def begin(w,people):
    w['community'].update(councils={},cases={},treaties={},votes=[])
    sync(w)


def sync(w):
    c = w['community']
    for town in c['towns']:
        c['councils'].setdefault(town,dict(autonomy=False, grid_pay=False, conservation=False,
                                         open_trade=True, funds=0, steward=None, candidates=[],
                                         ballots={}, motion=None, next=w['tick']+16))


def pair(a,b):
    return '|'.join(sorted((a,b)))


def trading(c,a,b):
    treaty = c['treaties'].get(pair(a,b))
    return (all(c['councils'][t]['open_trade'] for t in (a,b)) or bool(treaty and treaty['active']))


def context(w,p):
    g = w['community']['councils'].get(p['town'])
    if 'justice' in w['community']:
        yield from justice.context(w,p)
    if g:
        yield f"Council funds {g['funds']}. Grid wage {int(g['grid_pay'])}. Steward #{g['steward'] or 'vacant'}."


def options(w,people,p,out,urgent):
    c, pid, name = w['community'], p['id'], p['town']
    g = c['councils'].get(name)
    if not g:
        return
    if 'justice' in c:
        justice.options(w,people,p,out,urgent)
    if pid not in g['candidates']:
        out['stand'] = ('Stand for town steward for 16 shifts',None)
    if g['candidates'] and str(pid) not in g['ballots']:
        candidate = civic.choose(g['candidates'],w,p)
        out['elect'] = (f"Vote for #{candidate} as steward",candidate)
    if not g['motion']:
        policy = civic.choose(POLICIES,w,p)
        out['motion'] = (f"Propose turning {policy} {'off' if g[policy] else 'on'}",policy)
    elif str(pid) not in g['motion']['ballots']:
        m = g['motion']
        ballot = urgent if "justice" in c else out
        for a in ('aye','nay'):
            ballot[a] = (f"Vote {a}: {m['policy']} = {m['value']}",None)
    if p['coins']:
        out['subsidize'] = ('Donate 1 coin to town budget',None)
    if g['steward']==pid:
        other = civic.choose([k for k in c['councils'] if k!=name],w,p)
        if other:
            deal = c['treaties'].get(pair(name,other))
            if not deal:
                out['treaty'] = (f"Offer open freight treaty to {other}",other)
            elif deal['active']:
                out['terminate'] = (f"End trade treaty with {other}",other)
            elif deal['origin']!=name:
                urgent['ratify'] = (f"Accept trade treaty with {other}",other)
    for k,case in c['cases'].items():
        if case['town']!=name:
            continue
        if pid==case['victim']:
            if case['stage']=='incident':
                urgent['complain'] = (f"Report {justice.describe(case)} theft by #{case['actor']}. Optional statement in speech",k)
            urgent['pardon'] = ('Forgive theft claim',k)
        elif pid==case['actor'] and p['coins']:
            urgent['compensate'] = (f"Pay #{case['victim']} one coin in restitution",k)
        elif case['stage']=='reported' and pid==g['steward']:
            urgent['mediate'] = (f"Review recorded theft by #{case['actor']} and request restitution",k)


def incident(w,victim,actor,loss="2 food"):
    c = w['community']
    key = civic.uid(c)
    c['cases'][key] = dict(actor=actor['id'],victim=victim['id'],town=actor['town'],
                                     tick=w['tick']+1,stage='incident')
    if 'justice' in c:
        c['cases'][key]['loss'] = loss
    civic.reputation(actor,'trust',-2)


def act(w,people,p,a,target,speech,messages,events,links):
    c,pid,name,tick = w['community'],p['id'],p['town'],w['tick']+1
    g = c['councils'][name]
    if a in justice.ACTIONS:
        return justice.act(w,people,p,a,target,speech,messages,events,links)
    if a=='stand':
        g['candidates'].append(pid)
        return 'Registered as a candidate.'
    if a=='elect':
        g['ballots'][str(pid)] = target
        return f"Supported candidate #{target}."
    if a=='motion':
        if g['motion']:
            return 'Another motion reached the floor first.'
        g['motion'] = dict(author=pid,policy=target,value=not g[target],ballots={},end=tick+8)
        events.append(f"{p['name']} proposed changing {target} in {name}.")
        return events[-1]
    if a in ('aye','nay'):
        g['motion']['ballots'][str(pid)] = a
        return f"Voted {a} on {g['motion']['policy']}."
    if a=='subsidize':
        if not p['coins']:
            return 'No funds remaining.'
        g['funds'] += 1
        p['coins'] -= 1
        return 'Donated one coin to the town.'
    if a in ('treaty','ratify','terminate'):
        key = pair(name,target)
        deal = c['treaties'].get(key)
        if a=='treaty' and not deal:
            c['treaties'][key] = dict(origin=name,partner=target,active=False,tick=tick)
        elif a=='ratify' and deal and deal['origin']!=name:
            deal.update(active=True,tick=tick)
        elif a=='terminate' and deal:
            del c['treaties'][key]
        else:
            return 'Treaty status already changed.'
        events.append(f"{name} and {target}: {a} by {p['name']}.")
        return events[-1]
    case = c['cases'].get(target)
    if not case:
        return 'Claim already resolved.'
    if a=='complain':
        case['stage'] = 'reported'
        if 'justice' in c:
            case['claim'] = speech[:80]
            if g.get('court'):
                case.update(filed=tick,votes={})
            messages[case['actor']].append(f"Case {target} reported: {justice.describe(case)}.")
            events.append(f"{name} case {target} reported.")
    elif a=='mediate':
        case['stage'] = 'mediated'
        messages[case['actor']].append('Steward requested restitution.')
    else:
        if a=='compensate':
            if not p['coins']:
                return 'No funds left.'
            p['coins'] -= 1
            people[case['victim']]['coins'] += 1
            civic.reputation(p,'trust',1)
            if case['stage']=='upheld':
                civic.reputation(p,'accountability',1)
            if 'justice' in c:
                messages[case['victim']].append(f"Received one coin for case {target}.")
        if 'justice' in c:
            justice.close(w,target,'paid' if a=='compensate' else 'pardoned',tick,events)
        else:
            del c['cases'][target]
    return f"Case {target}: {a}."


def finish(w,people,messages,events):
    sync(w)
    c,tick = w['community'],w['tick']
    alive = {p['id']:p['town'] for p in people if not p.get('died')}
    for town,g in c['councils'].items():
        if alive.get(g['steward'])!=town:
            g['steward'] = None
        g['candidates'] = [i for i in g['candidates'] if alive.get(i)==town]
        if tick>=g['next']:
            ballots = list(g['ballots'].values())
            totals = {i:ballots.count(i) for i in g['candidates'] if i in ballots}
            winners = [i for i,v in totals.items() if v==max(totals.values())]
            if len(winners)==1:
                g['steward'] = winners[0]
                events.append(f"{town} elected #{winners[0]} as steward.")
            else:
                g['steward'] = None
            if c['version'] >= 2 and g['candidates']:
                history = c.setdefault('elections', [])
                history.append(dict(town=town, tick=tick, winner=g['steward'],
                                    candidates=g['candidates'], ballots=g['ballots']))
                del history[:-32]
            g.update(candidates=[],ballots={},next=tick+16)
        m = g['motion']
        if m and m['end']<=tick:
            votes = list(m['ballots'].values())
            passed = votes.count('aye')>len(votes)/2
            if passed:
                g[m['policy']] = m['value']
            c['votes'].append(dict(m,town=town,passed=passed))
            events.append(f"{town} {'passed' if passed else 'rejected'} {m['policy']} = {m['value']}.")
            g['motion'] = None
    del c['votes'][:-20]
    if 'justice' in c:
        justice.finish(w,people,messages,events)
    else:
        for k,r in list(c['cases'].items()):
            if tick-r['tick']>=20 or r['victim'] not in alive or r['actor'] not in alive:
                del c['cases'][k]
    for k,d in list(c['treaties'].items()):
        if not d['active'] and tick-d['tick']>=16:
            del c['treaties'][k]
