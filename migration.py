"""Resident-authorized passage between independently replayable linked saves.

The sending turn retains a final frame plus sealed dispatch. One transfer
is in custody at a time. The next barrier either admits the traveler or
sends the exact manifest back. The original bed stays reserved until receipt.
"""
from copy import deepcopy
import re

import survival

ACTIONS = {'f_residency','f_refuge','f_permit','f_refuse','f_emigrate','f_naturalize','f_citizen'}


def active(w):
    f = w.get('foreign',{})
    names = [f.get('name',''),*f.get('neighbors',[])]
    return (w.get('agency',{}).get('version',0)>=4 and len(names)>=2
            and all(re.fullmatch('[A-Za-z][A-Za-z0-9_-]{0,31}',n) for n in names)
            and len({n.lower() for n in names})==len(names))


def settle(db,w,people,effects,events,audit):
    if active(w):
        _settle(db,w,people,effects,events,audit)


def _at_border(f):
    return f.get('travel',{})


def _local_issue(w,p,people):
    """No transfer of jurisdiction-bound claims, offices or obligations."""
    c, a = w['community'],w['agency']
    pid = p['id']
    key = str(pid)
    if p.get('passport') or p['age']<18 or p['town']=='Orbit':
        return 'requires an adult first departure from a ground town'
    if p.get('partner') or p.get('guardian') or p.get('will'):
        return 'resolve partnership, guardianship or will first'
    if any(not q.get('died') and (q.get('guardian')==pid or q.get('will')==pid or
           (q['age']<18 and pid in (q.get('parent'),q.get('adoptive_parent'))) or
           q.get('_owe',{}).get('buyer')==pid or q.get('_deal',{}).get('sender')==pid)
           for q in people):
        return 'dependent, estate or personal obligation'
    if any(p.get(k) for k in ('house','titles','keepsakes','_vault','garden','savings','_owe','housing_request',
                              '_deal','kin_host','kin_circle','guild','claimable','invited')):
        return 'resolve local assets, commitments, invitations or garden'
    if any(p.get('arrears',{}).values()) or key in c['shops'] or key in c['loans']:
        return 'close business, repay debt or resolve local tax arrears'
    if any(b['owner']==pid for field in ('loans','orders') for b in c[field].values()):
        return 'recover credit or close standing orders'
    if key in c['agreements'] or any(b['issuer']==pid for b in c['agreements'].values()):
        return 'finish agreement first'
    if any(pid in (b['steward'],*b['candidates']) for b in c['councils'].values()):
        return 'finish local term or candidacy first'
    if any(pid in (b.get('actor'),b.get('reporter'),b.get('victim'))
           for table in (c,a.get('hearings',{})) for b in table.get('cases',{}).values()):
        return 'unresolved legal proceedings'
    if any(v.get('adult')==pid for v in c.get('guardians',{}).values()):
        return 'resolve pending guardian offer'
    h = a.get('households',{})
    if any(m['host']==pid or key in m['teams'] for m in h.get('meets',{}).values()):
        return 'finish competition'
    if key in h.get('offers',{}) or any(o['sender']==pid for o in h.get('offers',{}).values()):
        return 'resolve pending household offer'
    u = a.get('unions',{})
    if any(pid in g['members'] or any(g.get(k,{}).get(key)
           for k in ('debts','shares','notes','cover','pensions'))
           for g in u.get('groups',{}).values()) or any(m['host']==pid or pid in m['attendees'] for m in u.get('meetings',{}).values()):
        return 'settle memberships, investments or hosting'
    t = a.get('transit',{})
    if key in t.get('passengers',{}) or any(b.get('owner')==pid for b in t.get('lines',{}).values()):
        return 'complete travel or withdraw line'
    library = a.get('works',{})
    if any(b['owner']==pid for b in library.get('catalog',{}).values()) or any(
            b['recipient']==pid for b in library.get('mail',[])):
        return 'resolve local works and pending post'
    if any(r.get('trade',{}).get('actor')==pid and r['trade']['seller']==w['foreign']['name']
           for r in w['foreign'].get('relations',{}).values()):
        return 'unsettled foreign sale'
    return ''


def options(w,people,p,peer,steward,blocked,out):
    if not active(w):
        return
    f = w['foreign']
    m = _at_border(f)
    key = str(p['id'])
    if p.get('passport') and p.get('citizenship')!=f['name'] and key not in m.get('petitions',{}):
        out['f_naturalize'] = ('Apply for citizenship and diplomatic eligibility',key)
    if steward and m.get('petitions'):
        applicant = next(iter(m['petitions']))
        out['f_citizen'] = ('Grant citizenship to #'+applicant,applicant)
    if blocked:
        return
    app = m.get('requests',{}).get(peer)
    if steward and app:
        who = peer+':'+str(app['actor'])
        aid = ' and up to one pantry ration on arrival' if app['item']=='refuge' else ''
        out['f_permit'] = ('Grant residence visa to '+who+' '+app['item']+aid,who)
        out['f_refuse'] = ('Decline residence visa for '+who,who)
    if p.get('passport') or p['town']=='Orbit':
        return
    visa = m.get('visas',{}).get(key)
    if visa and visa['peer']==peer:
        if p['energy']>=15:
            out['f_emigrate'] = ('Move permanently to '+peer+', 15 energy. Admission subject to capacity',peer)
    else:
        out['f_residency'] = ('Request immigration visa for '+peer,peer)
        if p['hunger'] or p['health']<50 or p.get('unsheltered'):
            out['f_refuge'] = ('Request refuge in '+peer,peer)


def context(w,p):
    if not active(w):
        return ''
    if p.get('passport'):
        text = f"Identity {p['passport']}. Citizenship {p['citizenship']}. "
        memory = p.get('_cross_memory',[])
        if memory:
            row = memory[w['tick']%len(memory)]
            text += f"Origin T{row['tick']} {row['memory'][:70]} "
        return text
    v = _at_border(w['foreign']).get('visas',{}).get(str(p['id']))
    return f" Visa for {v['peer']} until T{v['until']}." if v else ''


def _send(w,peer,kind,actor,item='',**extra):
    f = w['foreign']
    f['dispatches'].append(dict(origin=f['name'],dest=peer,kind=kind,actor=actor,item=item,
                                text='',tick=w['tick'],**extra))


def act(w,by_id,p,action,target):
    f = w['foreign']
    pid = p['id']
    peer,_,applicant = target.partition(':')
    cost = 15 if action=='f_emigrate' else 5
    if p['energy']<cost:
        return 'Blocked: insufficient energy.'
    m = f.setdefault('travel',{})
    if action=='f_naturalize':
        m.setdefault('petitions',{})[target] = w['tick']+25
        detail = 'Applied for citizenship.'
    elif action=='f_citizen':
        if int(target) not in by_id or not m['petitions'].pop(target,None):
            return 'Blocked: petition already decided.'
        by_id[int(target)]['citizenship'] = f['name']
        detail = 'Granted citizenship to #'+target+'.'
    elif action=='f_emigrate':
        # Revalidate at settlement, after consent, contracts, mortality and gifts.
        p['_passage'] = peer
        return 'Requested departure for '+peer+'.'
    else:
        incoming = action in ('f_permit','f_refuse')
        kind = 'm_visa' if incoming else 'm_request'
        if any(d['dest']==peer and d['kind']==kind for d in f['dispatches']):
            return 'Blocked: another application pending.'
        if incoming:
            request = m['requests'].pop(peer,None)
            if not request or request['actor']!=int(applicant):
                return 'Blocked: application changed.'
            _send(w,peer,kind,pid,applicant,permit=action=='f_permit',refuge=request['item']=='refuge')
        else:
            _send(w,peer,kind,pid,'refuge' if action=='f_refuge' else 'residence',name=p['name'])
        # These initial requests precede the calendar advance in society.resolve.
        f['dispatches'][-1]['tick'] += 1
        detail = action[2:]+' sent to '+peer+'.'
    p['energy'] -= cost
    return detail


def route(states,d,result,closed):
    sender,peer = d['origin'],d['dest']
    if d['kind']=='m_move' and (
            d['item']!=f"{sender}:{d['actor']}" or d['actor']!=d['_person']['id']
            or d['item'] not in _at_border(states[sender]['foreign']).get('held',{})):
        raise ValueError('Unreserved passenger manifest')
    terminal = any(_at_border(w['foreign']).get('empty') for w in states.values())
    if d['kind']=='m_move' and (closed or not active(states[peer]) or terminal):
        result[sender].append(dict(d,kind='m_return',dest=sender,reason='border closed',terminal=terminal))
    elif d['kind']=='m_return' and terminal:
        result[peer].append(dict(d,terminal=True))
    elif d['kind'] in ('m_return','m_arrived') or (not closed and active(states[peer])):
        result[peer].append(d)


def _admission(w,living,p):
    import naming
    if not living:
        return 'no receiving community'
    if not survival._vacancy(w,living,dict(town='Alderfall')):
        return 'population or housing limit'
    if naming._invalid(w['names'],living,p['name'],-1) or any(
            naming._fold(old).split()[0]==naming._fold(p['name']).split()[0]
            for old in w['life']['retired_names']):
        return 'name already reserved'
    return ''


def _relocate(w,d):
    """Keep origin identifiers as origin identifiers, never as local references."""
    p = deepcopy(d['_person'])
    tick = w['tick']
    delta = tick-d['departure']
    ties = ('relationships','friends','best','parent','adoptive_parent','children','adopted_children',
            'mentor','contact','foreign_target','reading','folio','outlets','custom','read','mail',
            'reports','memorial_to','interview','former_names','born')
    p['overseas'] = dict(country=d['origin'],id=p['id'],departure=d['departure'],
                         **{k:p.pop(k) for k in ties if k in p})
    private = ('_sources','_reading','_feelings','_confidences','_distance','_conduct','_evidence','_source')
    p['_origin'] = {k:p.pop(k) for k in private if k in p}
    p.update(id=w['life']['next_id'],town='Alderfall',place='Commons',passport=d['item'],
             citizenship=d['origin'],arrived=tick,relationships={},parent=None,children=[],
             former_names=[],born=0,birthday=(p['birthday']+delta)%survival.YEAR)
    w['life']['next_id'] += 1
    for k in ('next_family','protected_until','teaches_until','tax_refusal','vacation'):
        if k in p:
            p[k] += delta
    for k in ('animal','houseplant'):
        if p.get(k):
            p[k]['since'] += delta
            p[k]['until'] += delta
    if p.get('animal'):
        p['animal']['id'] = d['origin']+':'+p['animal']['id']
    return p


def _receive(w,d,people,living,effects,events,m):
    kind,peer,item = d['kind'],d['origin'],d['item']
    tick = w['tick']
    if kind=='m_request':
        m.setdefault('requests',{})[peer] = dict(d,until=tick+12)
        events.append(f"{peer} #{d['actor']} requested {item}.")
    elif kind=='m_visa':
        if d['permit']:
            m.setdefault('visas',{})[item] = dict(peer=peer,until=tick+12,refuge=d['refuge'])
        events.append(f"{peer} {'granted' if d['permit'] else 'declined'} a visa for #{item}.")
    elif kind=='m_move':
        issue = _admission(w,living,d['_person'])
        if issue:
            _send(w,peer,'m_return',d['actor'],item,reason=issue,_person=d['_person'])
            events.append(f"Admission of {item} declined for {issue}.")
            return
        p = _relocate(w,d)
        _send(w,peer,'m_arrived',d['actor'],item,local_id=p['id'])
        people.append(p)
        living.append(p)
        effects[p['id']] = f"{p['name']} ({item}) arrived as #{p['id']}."
        if d.get('refuge') and w['food'] and p['food']<7:
            w['food'] -= 1
            p['food'] += 1
            effects[p['id']] += ' Received one approved relief ration from the pantry.'
        events.append(effects[p['id']])
    elif kind in ('m_arrived','m_return'):
        if item not in m.get('held',{}):
            raise ValueError('Travel receipt without reserved identity')
        del m['held'][item]
        if kind=='m_return':
            p = deepcopy(d['_person'])
            if p['id']!=d['actor'] or any(q['id']==p['id'] for q in people):
                raise ValueError('Invalid returning identity')
            p['arrived'] = tick
            w['life']['retired_names'].remove(p['name'])
            people.append(p)
            living.append(p)
            effects[p['id']] = f"{p['name']} returned after refusal: {d['reason']}."
            events.append(effects[p['id']])
        else:
            events.append(f"{item} admitted by {peer} as #{d['local_id']}.")


def _settle(db,w,people,effects,events,audit):
    import archive
    f = w['foreign']
    m = f.setdefault('travel',{})
    tick = w['tick']
    living = [p for p in people if not p.get('died')]
    seen = set()
    for d in f['inbox']:
        if d['kind'] in ('m_move','m_return','m_arrived'):
            if d['item'] in seen:
                raise ValueError('Duplicate transfer receipt')
            seen.add(d['item'])
        if d['kind'].startswith('m_'):
            _receive(w,d,people,living,effects,events,m)
    if not living:
        m['empty'] = True
    else:
        m.pop('empty',None)
    for p in people:
        dest = p.pop('_passage',None)
        if not dest:
            continue
        pid = p['id']
        key = str(pid)
        visa = m.get('visas',{}).get(key)
        problem = _local_issue(w,p,living)
        if any(d.get('terminal') for d in f['inbox']):
            problem = 'transfer barrier closing'
        elif not visa or visa['peer']!=dest or visa['until']<tick:
            problem = 'visa invalid'
        elif len(living)<2 or p.get('died') or p['energy']<15:
            problem = 'last resident, deceased or insufficient energy'
        if problem:
            effects[pid] += ' Blocked: '+problem+'.'
            if audit is not None:
                audit[pid]['outcome']='blocked'
            continue
        del m['visas'][key]
        p['energy'] -= 15
        passport = f['name']+':'+key
        cargo = deepcopy(p)
        cargo['_cross_memory'] = archive.recall(db,tick,pid)
        _send(w,dest,'m_move',pid,passport,_person=cargo,departure=tick,refuge=visa['refuge'])
        m.setdefault('held',{})[passport] = p['town']
        w['life']['retired_names'].append(p['name'])
        p['departed'] = tick
        p['destination'] = dest
        living.remove(p)
        detail = f"{p['name']} ({passport}) departed for {dest}."
        events.append(detail)
        effects[pid] += ' '+detail
    for field in ('visas','requests','petitions'):
        for k,v in list(m.get(field,{}).items()):
            if ((v if field=='petitions' else v['until'])<=tick or
                    field=='petitions' and not any(str(p['id'])==k for p in living)):
                del m[field][k]
