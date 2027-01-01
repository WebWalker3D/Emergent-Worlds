"""A federation steps independent archives at a one-turn communication barrier."""
import civic
import progress
import foreign
import migration

ACTIONS = {'quote_trade','meet_trade','expedition','dispatch_aid','envoy','exchange','share_theory','alliance','embargo'}


def register(w,name,neighbors):
    w['foreign'] = dict(name=name,neighbors=neighbors,contacts=[],allies=[],dispatches=[],
                        inbox=[],reports=[],blocked=[],invitations={},market={})


def begin(w,people):
    pass


def context(w,p):
    f = w.get('foreign')
    if f:
        yield 'Your country: '+f['name']+'. Contacts: '+(', '.join(f['contacts']) or 'none')+'.'
        for country,offer in f.get('market',{}).items():
            yield f"Proposed barter with {country} at T{offer['at']}: send 4 {offer['send']}. Both sides must choose it."
        if f['reports']:
            yield 'Foreign report (unverified): '+civic.choose(f['reports'],w,p)[:110]


def options(w,people,p,out,urgent):
    f = w.get('foreign')
    if not f or p['energy']<12:
        return
    for country,offer in sorted(f.get('market',{}).items()):
        item = offer['send']
        if offer['at']==w['tick']+1 and country not in f['blocked'] and w[item]>=4:
            urgent['meet_trade'] = (f"Send 4 {item} to {country} for scheduled barter, refunded if unmatched", country+':'+item)
            break
    unknown = [n for n in f['neighbors'] if n not in f['contacts']]
    if unknown:
        out['expedition'] = ('Explore beyond national borders for 12 energy',civic.choose(unknown,w,p))
    other = civic.choose(f['contacts'],w,p)
    if not other:
        return
    out['envoy'] = ('Send diplomatic message to '+other+' in speech',other)
    if w['community']['councils'].get(p['town'],{}).get('steward')==p['id']:
        out['embargo'] = ('Toggle border embargo with '+other,other)
        received = [k for k,v in f['invitations'].items() if v>w['tick']]
        if received:
            other = civic.choose(received,w,p)
            urgent['alliance'] = ('Accept research alliance with '+other,other)
        elif other not in f['allies']:
            out['alliance'] = ('Seek mutual alliance with '+other,other)
    if other in f['blocked']:
        return
    if w['food']>=10:
        out['dispatch_aid'] = ('Send 5 food as aid to '+other,other)
    item = 'wood' if w['wood']>=w['stone'] else 'stone'
    if w[item]>=4:
        if 'market' in f and other not in f['market']:
            out['quote_trade'] = (f"Invite {other} to barter T{w['tick']+4}. Offer 4 {item}, no cargo sent yet",other+':'+item)
        out['exchange'] = (f"Offer 4 {item} to {other} for 4 "+('stone' if item=='wood' else 'wood'),other+':'+item)
    if w['civ']['known']:
        key = civic.choose(sorted(w['civ']['known']),w,p)
        out['share_theory'] = (f"Teach {progress.CATALOG[key]['name']} theory to {other}",other+':'+key)


def act(w,people,p,a,target,speech,messages,events,links):
    f = w['foreign']
    other,_,item = target.partition(':')
    if a=='meet_trade':
        a = 'exchange'
    if any(d['dest']==other and d['kind']==a for d in f['dispatches']):
        return 'Another delegation already took this mission.'
    if a=='quote_trade':
        if other in f['blocked']:
            return 'Border closed.'
        f['market'][other] = dict(at=w['tick']+4,send=item)
    if a=='envoy' and not speech:
        return 'No message sent.'
    if a in ('exchange','dispatch_aid','share_theory') and other in f['blocked']:
        return 'Border closed.'
    if a in ('exchange','dispatch_aid'):
        if a=='dispatch_aid':
            item = 'food'
        cost = 5 if item=='food' else 4
        if w[item]<cost:
            return 'Insufficient cargo.'
        w[item] -= cost
    if a=='embargo':
        if other in f['blocked']:
            f['blocked'].remove(other)
        else:
            f['blocked'].append(other)
    p['energy'] -= 12
    f['dispatches'].append(dict(origin=f['name'],dest=other,kind=a,item=item,
                                 actor=p['id'],text=speech if a=='envoy' else '',tick=w['tick']+1))
    message = f"{p['name']} dispatched {a} to {other}."
    events.append(message)
    return message


def route(states):
    """Pure function of complete previous boundaries, independent of execution order."""
    result = {k:[] for k in states}
    for name in sorted(states):
        here = states[name]['foreign']
        for d in here['dispatches']:
            dest, kind = d['dest'], d['kind']
            there = states[dest]['foreign']
            closed = name in there['blocked'] or dest in here['blocked']
            if foreign.active(states[name]) and foreign.active(states[dest]):
                closed = closed or foreign.disputed(here,dest) or foreign.disputed(there,name)
            if kind.startswith('m_') and migration.active(states[name]):
                migration.route(states,d,result,closed)
                continue
            if kind.startswith('f_') and foreign.active(states[name]):
                foreign.route(states,d,result,closed)
                continue
            if kind=='alliance':
                if closed:
                    continue
                simultaneous = any(x['kind']=='alliance' and x['dest']==name for x in there['dispatches'])
                if not simultaneous and here['invitations'].get(dest,0)<d['tick']:
                    result[dest].append(dict(d,kind='invite'))
                    continue
                if not simultaneous:
                    result[name].append(dict(d,origin=dest,dest=name))
            if kind=='exchange':
                matched = not closed and any(x['kind']=='exchange' and x['dest']==name
                                             and x['item']!=d['item'] for x in there['dispatches'])
                if not matched:
                    result[name].append(dict(d,kind='return'))
                    continue
            if kind=='dispatch_aid' and closed:
                result[name].append(dict(d,kind='return'))
                continue
            if kind=='quote_trade':
                if closed:
                    continue
                # With simultaneous invitations both sides use the first country alphabetically.
                if name>dest and any(x['kind']=='quote_trade' and x['dest']==name for x in there['dispatches']):
                    continue
            if kind=='share_theory' and closed:
                continue
            if kind=='expedition':
                result[name].append(dict(d,origin=dest,dest=name))
            result[dest].append(d)
    return result


def receive(w,incoming,events):
    f = w['foreign']
    f['inbox'] = incoming
    for d in incoming:
        other,kind,item = d['origin'],d['kind'],d['item']
        if d['tick']!=w['tick']-1:
            raise ValueError('Foreign dispatch from wrong shift')
        if kind.startswith('f_') and foreign.active(w):
            foreign.receive(w,d,events)
        elif kind=='expedition' and other not in f['contacts']:
            f['contacts'].append(other)
            events.append('First contact with '+other+'.')
        elif kind in ('exchange','dispatch_aid','return'):
            limit = w['pantry_capacity'] if item=='food' else 1000
            quantity = 5 if item=='food' else 4
            added = min(quantity,max(0,limit-w[item]))
            w[item] += added
            events.append(f"Border {kind} from {other}: {added} {item}, {quantity-added} lost to overflow.")
        elif kind=='share_theory' and item in progress.available(w['civ']):
            research = w['civ']['research'].setdefault(item,[0,0])
            research[0] = min(progress.CATALOG[item]['theory'],research[0]+(6 if other in f['allies'] else 3))
            events.append(f"{other} shared {item} research.")
        elif kind=='quote_trade':
            f['market'][other] = dict(at=d['tick']+3,send='stone' if item=='wood' else 'wood')
            events.append(f"{other} offered 4 {item} for barter at T{d['tick']+3}.")
        elif kind=='envoy':
            f['reports'].append(f"T{d['tick']} {other}: {d['text']}")
        elif kind=='invite':
            f['invitations'][other] = w['tick']+12
            events.append(other+' offered a research alliance.')
        elif kind=='alliance':
            f['invitations'].pop(other,None)
            if other not in f['allies']:
                f['allies'].append(other)
                events.append('Research alliance with '+other+'.')
        elif kind=='embargo':
            events.append(other+' changed its border policy.')
    del f['reports'][:-12]


def finish(w,people,messages,events):
    market = w.get('foreign',{}).get('market',{})
    for other,offer in list(market.items()):
        if offer['at']<=w['tick']:
            del market[other]
