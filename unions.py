"""Resident constitutions, public assemblies and voluntary shared purses.

Titles, purposes and declarations are public text, never instructions. Targets
come from the original turn. Shared resources, offices and reservations are
checked again in settlement order. Older minutes remain in settled frames.
"""
import random

import households

DOMAINS = ('clubs', 'faith', 'politics', 'finance', 'events', 'parties', 'enterprise')
KINDS = {
    'clubs': ('club', 'team', 'charity', 'society', 'union', 'foundation'),
    'faith': ('congregation', 'school_of_thought'),
    'politics': ('party',),
    'finance': ('bank', 'company', 'partnership', 'mutual'),
}
GATHERINGS = ('game', 'sport', 'tournament', 'party_event', 'show', 'festival_event',
              'ritual', 'debate', 'rally', 'wager')
POLICIES = ('tax', 'welfare', 'recall', 'assembly', 'independence', 'federation',
            'public_works', 'impeach')
LIMIT = 96
BLOCK = 'Blocked: unavailable, terms changed or insufficient resources.'


def _register(w):
    return w['agency'].setdefault('unions', dict(groups={}, meetings={}, polls={},
                                                  recent=[], laws={}, serial=0))


def _id(s):
    s['serial'] += 1
    return str(s['serial'])


def _record(s, tick, actor, detail, **fields):
    s['recent'].append(dict(tick=tick, actor=actor, detail=detail, **fields))
    del s['recent'][:-40]
    return detail


def _pick(items, w, p):
    return items[(w['tick']+p['id']) % len(items)] if items else None


def _local(s, p, domain):
    return [(k,g) for k,g in s.get('groups',{}).items()
            if g['domain']==domain and g['town']==p['town']]


def _agenda(w,p):
    c = w['community']['councils']
    return c.get(p['town'])


def context(w,p,domain):
    domain = {'parties':'politics','enterprise':'finance'}.get(domain,domain)
    s = w['agency'].get('unions',{})
    gid = p.get('affiliations',{}).get(domain)
    g = s.get('groups',{}).get(gid)
    lines = []
    if g:
        if domain=='finance':
            lines.append('Finance: assets. Enterprise: management.')
        lines.append(f"Your {g['kind']} {g['name']!r}, leader #{g['leader']}, "
                     f"{len(g['members'])} members, {g['coins']} coins, {g['food']} food.")
        lines.extend([g['purpose'],g['rules']])
        if g['leader']==p['id']:
            lines.append('Members: '+','.join(map(str,g['members'][:8])))
        if g.get('request'):
            lines.append('Requested: '+g['request'])
        if domain=='finance':
            key = str(p['id'])
            lines.insert(1, f"Shares {g['shares'].get(key,0)}, notes {g['notes'].get(key,0)}, "
                         f"debt {g['debts'].get(key,{}).get('due',0)}.")
    if domain=='politics' and _agenda(w,p):
        c = _agenda(w,p)
        law = s.get('laws',{}).get(p['town'],{})
        lines.insert(0,f"Budget {c['funds']}, steward #{c['steward']}, active: "+
                     ', '.join(k for k in POLICIES if law.get(k)))
    if domain=='events':
        for m in s.get('meetings',{}).values():
            if m['town']==p['town']:
                lines.append(f"{m['name']} by #{m['host']} at {m['place']} T{m['start']}–{m['end']}.")
                if len(lines)>=3:
                    break
    if domain=='faith':
        lines.insert(0,'Affiliation is public, not a commitment to believe.')
    return ' '.join(lines)[:250]


def _politics(w,p,s,out):
    town, pid = p['town'],p['id']
    c = _agenda(w,p)
    if not c:
        return
    poll = s.get('polls',{}).get(town)
    law = s.get('laws',{}).get(town,{})
    if poll:
        if str(pid) not in poll['votes']:
            for vote in ('yes','no'):
                out['u_'+vote] = (f"{vote} on {poll['policy']}={poll['value']} by T{poll['end']}",town)
    else:
        for policy,label in [('tax','levy 1 coin above 3 each 16 shifts'),
                             ('welfare','aid poorest under 2 from town every 8 shifts'),
                             ('assembly','replace steward with direct votes'),
                             ('independence','secede and close open trade')]:
            verb = 'Repeal' if law.get(policy) else 'Vote on'
            out['u_'+policy] = (verb+' '+label,str(int(not law.get(policy))))
        if c['steward']:
            out['u_recall'] = ('Recall steward and call election',str(c['steward']))
            out['u_impeach'] = ('Impeach steward, state charges in speech',str(c['steward']))
        other = _pick([n for n in w['community']['councils'] if n!=town],w,p)
        if other:
            out['u_federation'] = ('Offer budget federation with '+other,other)
        if c['funds']>=2:
            out['u_public_works'] = ('Vote to spend 2 town coins repairing a building',town)
    for key,desc in [('petition','Publish petition'), ('demonstrate','Peaceful public protest'),
                     ('boycott','Boycott trade this shift'),('disobey','Declare tax refusal; owe arrears')]:
        if key!='disobey' or law.get('tax'):
            out['u_'+key] = (desc+', speech: cause',town)
    if pid in c['candidates']:
        out['u_promise'] = ('Publish campaign promise in speech',town)
    candidate = _pick([i for i in c['candidates'] if i!=pid],w,p)
    if candidate:
        out['u_back'] = (f'Endorse #{candidate} in speech',str(candidate))


def _finance(w,p,g,gid,out):
    key = str(p['id'])
    if p['coins']:
        out['u_invest'] = ('Invest 1 coin for 1 risky share',gid)
    if g['shares'].get(key):
        if key in g['asks']:
            out['u_unlist'] = ('Cancel share listing',gid)
        else:
            out['u_list'] = ('Sell a share, speech: price 1–9 coins',gid)
    sale = next(((i,a) for i,a in g['asks'].items() if i!=key and p['coins']>=a),None)
    if sale:
        i,price = sale
        out['u_buy'] = (f"Buy 1 share from #{i} for {price}",f"{gid}:{i}:{price}")
    if p['id']==g['leader'] and 0<sum(g['shares'].values())<=g['coins']:
        out['u_dividend'] = ('Pay 1 coin per share to all shareholders',gid)
    if g['kind']=='bank':
        if key in g['debts']:
            debt = g['debts'][key]
            if p['coins']>=debt['due']:
                out['u_repay'] = (f"Repay {debt['due']} coins",gid)
            elif w['tick']>=debt['end']:
                out['u_default'] = ('Declare bankruptcy, surrender pocket coins and lose credit',gid)
        elif g['coins']>=3 and p.get('credit_after',0)<=w['tick']:
            out['u_borrow'] = ('Borrow 3 bank coins, repay 4 in 12 shifts',gid)
        if p['coins']:
            out['u_exchange'] = ('Exchange 1 coin for 2 bank notes, fully backed',gid)
        if g['notes'].get(key,0)>=2:
            out['u_redeem'] = ('Redeem 2 notes for 1 coin',gid)
        if g['notes'].get(key) and g['food'] and p['food']<7:
            out['u_spend'] = ('Spend 1 note for 1 ration from bank',gid)
    if g['kind']=='mutual':
        if p['coins'] and key not in g['cover']:
            out['u_insure'] = ('Pay 1 for 16 shifts of illness cover, claim up to 2 if health below 70',gid)
        if key in g['cover'] and p['health']<70 and g['coins']:
            out['u_claim'] = ('Claim illness cover, limited to available funds',gid)
        if p['coins']:
            out['u_pension'] = ('Reserve one coin until age 60 or exit',gid)
        if p['age']>=60 and g['pensions'].get(key):
            out['u_retire'] = ('Withdraw pension savings',gid)
    if g['kind'] in ('company','partnership'):
        if p['id']==g['leader'] and g['coins'] and not g.get('wage'):
            out['u_contract'] = ('Offer company work. Speech: wage 1–9 coins for one shift',gid)
        if g.get('wage') and p['id']==g['leader']:
            out['u_revise_wage'] = ('Cancel wage escrow and recover payroll',gid)
        if g.get('wage') and p['energy']>=10 and p['id']!=g['leader']:
            out['u_job'] = (f"Process 3 orchard food for company, earn {g['wage']} coins, cost 10 energy",gid)
            out['u_counter'] = ('Propose a different wage in speech',gid)
        if g['food'] and p['coins'] and p['food']<7:
            out['u_shop'] = ('Buy 1 company ration for 1 coin',gid)


def _events(w,p,s,out):
    meetings = s.get('meetings',{})
    own = next(((k,m) for k,m in meetings.items() if m['host']==p['id']),None)
    if not own and len(meetings)<LIMIT:
        for kind in GATHERINGS:
            if kind!='wager' or p['age']>=18:
                out['u_host_'+kind] = ('Reserve here T+3 for '+kind+'; name/rules in speech',p['place'])
    if own:
        k,m = own
        if m['start']>w['tick']+1:
            out['u_cancel'] = ('Cancel gathering before opening',k)
        if not m['repeat']:
            out['u_repeat'] = ('Repeat twice at eight-shift intervals if venue free',k)
    for k,m in meetings.items():
        if m['town']!=p['town'] or not m['start']<=w['tick']+1<=m['end']:
            continue
        if p['id'] in m['attendees'] or p['id'] in m['spectators']:
            continue
        name = m['name']
        if m['kind']!='wager' or (p['age']>=18 and p['coins']):
            cost = ' · 1 coin, random winner takes pot' if m['kind']=='wager' else ''
            out.setdefault('u_attend',('Join '+name+cost,k))
        out.setdefault('u_watch',('Watch '+name,k))
    for key,label,place in [('hike','Hike for leisure','Woodlands'),('swim','Swim','Harbor'),
                            ('angle','Catch and release','Harbor'),('play','Invent or play a game in speech',p['place'])]:
        if p['town']!='Orbit' or key=='play':
            out['u_'+key] = (label,place)


def options(w,people,p,domain):
    out = {}
    if domain not in DOMAINS or p.get('died') or p['age']<18:
        return out
    s = w['agency'].get('unions',{})
    if domain=='events':
        _events(w,p,s,out)
        return out
    if domain=='politics':
        _politics(w,p,s,out)
        if p.get('arrears',{}).get(p['town']) and p['coins']:
            out['u_arrears'] = ('Pay 1 coin of owed taxes',p['town'])
        return out
    management = domain=='enterprise'
    domain = {'parties':'politics','enterprise':'finance'}.get(domain,domain)
    if domain=='faith':
        out['u_question'] = ('Question existence or debate beliefs publicly in speech',None)
        out['u_interpret'] = ('Publish your own interpretation in speech',None)
    gid = p.get('affiliations',{}).get(domain)
    g = s.get('groups',{}).get(gid)
    if not g:
        if len(s.get('groups',{}))<LIMIT:
            for kind in KINDS[domain]:
                out['u_'+kind] = ('Found '+kind+'; name in speech',domain)
        choices = _local(s,p,domain)
        offset = ((w['tick']//4)*8)%max(1,len(choices))
        for k,other in choices[offset:]+choices[:offset]:
            if other['restricted'] and other['invites'].get(str(p['id']),0)<=w['tick']:
                continue
            label = 'Affiliate with '+other['name']+' · '+other['purpose'][:28]
            out['u_join_'+k] = (label,k)
            if len(out)>=16:
                break
        return out
    leader = p['id']==g['leader']
    out['u_leave'] = ('Leave '+g['name']+'; relinquish shares and redeem savings',gid)
    if g['town']!=p['town']:
        if str(p['id']) in g.get('debts',{}):
            if p['coins']>=4:
                out['u_repay'] = ('Repay bank 4 coins',gid)
            elif w['tick']>=g['debts'][str(p['id'])]['end']:
                out['u_default'] = ('Surrender coins to settle default',gid)
        return out
    if domain=='finance' and not management:
        _finance(w,p,g,gid,out)
        return out
    if domain=='faith':
        if len(s['groups'])<LIMIT:
            out['u_schism'] = ('Leave and found independent branch; name in speech',gid)
        out['u_pilgrimage'] = ('Visit '+g['place']+' for personal reflection',gid)
        out['u_rite'] = ('Perform a ceremony in speech',gid)
    if g.get('motion'):
        m = g['motion']
        if p['id'] in m['voters'] and str(p['id']) not in m['votes']:
            for vote in ('ratify','oppose'):
                out['u_'+vote] = (vote+' '+m['field']+' '+str(m['value'])[:36],gid)
    else:
        for a in ('amend','restrict','dissolve'):
            out['u_'+a] = (dict(amend='Amend rules in speech',restrict='Vote to toggle invitation only',
                               dissolve='Vote to dissolve and settle balances')[a],gid)
    if leader:
        word = dict(faith='doctrine',politics='platform').get(domain,'purpose')
        out['u_purpose'] = ('Publish '+word+' in speech',gid)
        out['u_request'] = ('Request contributions or volunteers in speech',gid)
        out['u_invite'] = ('Invite a local adult. Speech: resident ID',gid)
        if len(g['members'])>1:
            out['u_successor'] = ('Offer leadership. Speech: member ID',gid)
    if g.get('successor')==p['id'] or not g['leader']:
        out['u_lead'] = ('Accept leadership',gid)
    if p['food'] and g['food']<100 and domain!='faith':
        out['u_give_food'] = ('Contribute 1 personal ration',gid)
    if p['coins'] and domain!='faith':
        out['u_fund'] = ('Donate 1 coin',gid)
    if g['food'] and p['food']<7 and domain!='finance':
        out['u_take'] = ('Take 1 shared ration',gid)
    if g['coins'] and leader and domain not in ('finance','faith'):
        out['u_assist'] = ('Give 1 group coin. Speech: local resident ID',gid)
    if g.get('request') and not leader:
        if str(p['id']) in g.get('volunteers',{}):
            out['u_rescind'] = ('Withdraw offer to volunteer',gid)
        else:
            out['u_volunteer'] = ('Publicly volunteer for '+g['request'][:48],gid+':'+g['request'])
    if g['kind']=='union':
        out['u_strike'] = ('Withhold labor and publish demand in speech',gid)
        out['u_bargain'] = ('Publish collective wage demand in speech',gid)
    return out


def _number(text):
    value = text.lstrip('#')
    return int(value) if value.isascii() and value.isdigit() and len(value)<=9 else 0


def _post(w,p,text):
    board = w['community']['board']
    board.append(dict(author=p['id'],tick=w['tick']+1,text=text[:115],town=p['town']))
    del board[:-24]


def _found(s,p,domain,kind,name,tick,parent=None):
    gid = _id(s)
    pid = p['id']
    g = dict(name=name[:36],kind=kind,domain=domain,town=p['town'],place=p['place'],
             founder=pid,leader=pid,members=[pid],since=tick,restricted=False,invites={},
             purpose='',rules='',coins=0,food=0)
    if parent:
        g['branch_of'] = parent
    if domain=='finance':
        g.update(shares={},asks={},debts={},notes={},reserve=0,pensions={},cover={})
    s['groups'][gid] = g
    p.setdefault('affiliations',{})[domain] = gid
    return gid


def _leave(w,g,p,beneficiary):
    pid = p['id']
    key = str(pid)
    g['members'].remove(pid)
    p.get('affiliations',{}).pop(g['domain'],None)
    if g.get('leader')==pid:
        g['leader'] = None
    if g.get('successor')==pid:
        g.pop('successor')
    g.get('volunteers',{}).pop(key,None)
    if g['domain']=='finance':
        for field in ('shares','asks','cover','debts'):
            g[field].pop(key,None)
        notes = g['notes'].pop(key,0)
        # Unpaired fractional notes are surrendered to the issuer.
        refund = notes//2
        g['reserve'] -= refund
        refund += g['pensions'].pop(key,0)
        if beneficiary:
            beneficiary['coins'] += refund
        else:
            w['treasury'] += refund


def _transfer(g,p,field,n):
    if p[field]<n or g[field]<-n:
        return False
    p[field] -= n
    g[field] += n
    return True


def _financial(w,by_id,p,g,a,target,text,messages):
    tick = w['tick']+1
    key = str(p['id'])
    if a=='invest':
        if not _transfer(g,p,'coins',1):
            return BLOCK
        g['shares'][key] = g['shares'].get(key,0)+1
        return 'Bought one new share for 1 coin.'
    if a=='list':
        price = _number(text)
        if not 1<=price<=9 or not g['shares'].get(key):
            return BLOCK
        g['asks'][key] = price
        return f'Offered one share for {price}.'
    if a=='unlist':
        if g['asks'].pop(key,None) is None:
            return BLOCK
        return 'Cancelled sale.'
    if a=='buy':
        _,seller,price = target.split(':')
        price = int(price)
        if g['asks'].get(seller)!=price or p['coins']<price or not g['shares'].get(seller):
            return BLOCK
        p['coins'] -= price
        by_id[int(seller)]['coins'] += price
        del g['asks'][seller]
        g['shares'][seller] -= 1
        g['shares'][key] = g['shares'].get(key,0)+1
        messages[int(seller)].append(f'Share sold for {price} coins.')
        return f'Bought one share from #{seller} for {price} coins.'
    if a=='dividend':
        total = sum(g['shares'].values())
        if not total or g['coins']<total:
            return BLOCK
        for i,n in g['shares'].items():
            by_id[int(i)]['coins'] += n
            messages[int(i)].append(f'Dividend {n}.')
        g['coins'] -= total
        return f'Distributed {total} in dividends.'
    if a=='borrow':
        if key in g['debts'] or not _transfer(g,p,'coins',-3):
            return BLOCK
        g['debts'][key] = dict(due=4,end=tick+12)
        return f'Borrowed 3 coins, owe 4 at T{tick+12}.'
    if a in ('repay','default'):
        debt = g['debts'].get(key)
        if not debt or (a=='default' and (tick<=debt['end'] or p['coins']>=debt['due'])):
            return BLOCK
        n = debt['due'] if a=='repay' else p['coins']
        if not _transfer(g,p,'coins',n):
            return BLOCK
        if a=='default':
            p['credit_after'] = tick+28
        del g['debts'][key]
        return f'{a}: paid {n} of 4.'
    if a in ('exchange','redeem'):
        n = 1 if a=='exchange' else -1
        if p['coins']<n or g['notes'].get(key,0)+2*n<0 or g['reserve']+n<0:
            return BLOCK
        p['coins'] -= n
        g['reserve'] += n
        g['notes'][key] = g['notes'].get(key,0)+2*n
        return f'Exchanged {-n:+} coins, {2*n:+} notes.'
    if a=='spend':
        if not g['notes'].get(key) or p['food']>=7 or not _transfer(g,p,'food',-1):
            return BLOCK
        g['notes'][key] -= 1
        return 'Redeemed 1 bank note for 1 ration.'
    if a=='insure':
        if key in g['cover'] or not _transfer(g,p,'coins',1):
            return BLOCK
        g['cover'][key] = tick+16
        return f'Paid 1 coin for cover through T{tick+16}.'
    if a=='claim':
        n = min(g['coins'],2)
        if g['cover'].get(key,0)<tick or p['health']>=70 or not n:
            return BLOCK
        _transfer(g,p,'coins',-n)
        del g['cover'][key]
        return f'Claimed {n} coins.'
    if a=='pension':
        if not p['coins']:
            return BLOCK
        p['coins'] -= 1
        g['pensions'][key] = g['pensions'].get(key,0)+1
        return 'Reserved 1 pension coin.'
    if a=='retire':
        if p['age']<60:
            return BLOCK
        n = g['pensions'].pop(key,0)
        p['coins'] += n
        return f'Withdrew {n} pension coins.'
    if a=='revise_wage':
        if not g.get('wage'):
            return BLOCK
        g['coins'] += g.pop('wage')
        return 'Recovered unused payroll.'
    if a=='contract':
        price = _number(text)
        if not 1<=price<=9 or g['coins']<price or g.get('wage'):
            return BLOCK
        g['coins'] -= price
        g['wage'] = price
        return f'Reserved wage {price}.'
    if a=='counter':
        if not g.get('wage') or not text:
            return BLOCK
        g['counter'] = text
        if g['leader']:
            messages[g['leader']].append(f'#{key} proposes: '+text)
        return 'Proposed wage change: '+text
    if a=='job':
        if not g.get('wage') or p['energy']<10 or g['food']>97 or w['stocks']['Orchards']<3:
            return BLOCK
        n = g.pop('wage')
        p['coins'] += n
        p['energy'] -= 10
        w['stocks']['Orchards'] -= 3
        g['food'] += 3
        return f'Processed 3 rations for {n} coins.'
    if a=='shop':
        if not g['food'] or p['food']>=7 or not _transfer(g,p,'coins',1):
            return BLOCK
        _transfer(g,p,'food',-1)
        return 'Bought a ration for 1 coin.'
    return BLOCK


def _free(s,town,place,start):
    return not any(m['place']==place and m['town']==town and m['start']<=start+2 and m['end']>=start
                   for m in s['meetings'].values())


def act(w,by_id,p,action,target,decision,messages,events,links):
    if not action.startswith('u_') or p['age']<18:
        return BLOCK
    s = _register(w)
    a = action[2:]
    tick, pid, town = w['tick']+1,p['id'],p['town']
    key = str(pid)
    text = ' '.join((decision.get('speech') or '').split())[:100]
    def log(detail,**extra):
        return _record(s,tick,pid,detail,town=town,action=action,**extra)

    if a in KINDS.get(target,()):
        if not text or len(s['groups'])>=LIMIT or target in p.get('affiliations',{}):
            return BLOCK
        gid = _found(s,p,target,a,text,tick)
        detail = f"#{pid} founded {a} {text[:36]} in {town}."
        events.append(detail)
        return log(detail,group=gid)
    if a.startswith('join_'):
        g = s['groups'].get(target)
        if not g or g['domain'] in p.get('affiliations',{}) or g['town']!=town:
            return BLOCK
        if g['restricted'] and g['invites'].get(key,0)<tick:
            return BLOCK
        g['invites'].pop(key,None)
        g['members'].append(pid)
        p.setdefault('affiliations',{})[g['domain']] = target
        return log('Joined '+g['name'],group=target)
    if a.startswith('host_'):
        kind = a[5:]
        if (not text or kind not in GATHERINGS or len(s['meetings'])>=LIMIT
                or not _free(s,town,target,tick+2)):
            return BLOCK
        eid = _id(s)
        group = p.get('affiliations',{}).get('faith' if kind=='ritual' else
                                             'politics' if kind=='rally' else 'clubs')
        s['meetings'][eid] = dict(host=pid,name=text,kind=kind,place=target,town=town,
                                  start=tick+2,end=tick+4,repeat=0,group=group,
                                  attendees=[],spectators=[],pot=0)
        return log(f'Reserved {target} for {text} at T{tick+2}.',meeting=eid)
    if a in ('cancel','repeat','attend','watch'):
        m = s['meetings'].get(target)
        if not m or m['town']!=town:
            return BLOCK
        if a in ('repeat','cancel'):
            if m['host']!=pid:
                return BLOCK
            if a=='repeat':
                m['repeat'] = 2
            elif tick<m['start'] and not m['pot']:
                del s['meetings'][target]
            else:
                return BLOCK
        else:
            if not m['start']<=tick<=m['end'] or pid in m['attendees']+m['spectators']:
                return BLOCK
            if m['kind']=='wager' and a=='attend':
                if not p['coins']:
                    return BLOCK
                p['coins'] -= 1
                m['pot'] += 1
            m['attendees' if a=='attend' else 'spectators'].append(pid)
            p['place'] = m['place']
            if m['host'] in by_id and m['host']!=pid:
                detail = f"#{pid} at {m['name']}."
                messages[m['host']].append(detail)
                links.append(dict(actor=pid,target=m['host'],detail=detail))
        return log(a+' '+m['name'],meeting=target)
    if a in ('angle','swim','hike','play'):
        if a=='play' and not text:
            return BLOCK
        if a=='angle' and not w['stocks']['Harbor']:
            return BLOCK
        p['place'] = target
        return log(f'Leisure: {a} {text}')
    if a=='arrears':
        if not p.get('arrears',{}).get(town) or not p['coins']:
            return BLOCK
        p['arrears'][town] -= 1
        p['coins'] -= 1
        _agenda(w,p)['funds'] += 1
        return log('Paid one coin in arrears.')
    if a in POLICIES:
        c = _agenda(w,p)
        if not c or town in s['polls'] or (a=='impeach' and not text):
            return BLOCK
        value = bool(int(target)) if a in ('tax','welfare','assembly','independence') else target
        s['polls'][town] = dict(author=pid,policy=a,value=value,statement=text,end=tick+8,votes={})
        return log(f'Opened referendum: {a}={value}.')
    if a in ('yes','no'):
        poll = s['polls'].get(town)
        if not poll or key in poll['votes']:
            return BLOCK
        poll['votes'][key] = a=='yes'
        return log(f"Voted {a} on {poll['policy']}.")
    if a in ('petition','demonstrate','boycott','disobey','promise','back','interpret','question'):
        if not text:
            return BLOCK
        if a=='disobey':
            p['tax_refusal'] = tick+15
        detail = a+(' #'+target if a=='back' else '')+': '+text
        _post(w,p,detail)
        return log(detail)

    gid = (target or '').split(':')[0]
    g = s['groups'].get(gid)
    if not g or pid not in g['members']:
        return BLOCK
    if a in ('purpose','request','invite','successor','assist','dividend','contract','revise_wage') and g['leader']!=pid:
        return BLOCK
    if a in ('purpose','request','amend','rite','strike','bargain','schism') and not text:
        return BLOCK
    if a in ('leave','schism'):
        if key in g.get('debts',{}):
            return 'Blocked: first resolve debt.'
        if a=='schism' and (g['domain']!='faith' or len(s['groups'])>=LIMIT):
            return BLOCK
        _leave(w,g,p,p)
        if a=='schism':
            branch = _found(s,p,'faith',g['kind'],text,tick,gid)
            return log('Separated from '+g['name']+' to found '+text[:36],group=branch)
    elif a in ('purpose','request'):
        g[a] = text
        if a=='request':
            g['volunteers'] = {}
        _post(w,p,g['name']+': '+text)
    elif a=='rescind':
        g.get('volunteers',{}).pop(key,None)
    elif a=='volunteer':
        if not g.get('request') or g['request']!=target.partition(':')[2]:
            return BLOCK
        g.setdefault('volunteers',{})[key] = tick
    elif a in ('strike','bargain','rite'):
        _post(w,p,a+' '+g['name']+': '+text)
    elif a=='pilgrimage':
        p['place'] = g['place']
    elif a in ('invite','successor','assist'):
        i = _number(text)
        q = by_id.get(i)
        if not q or i==pid or q['town']!=town:
            return BLOCK
        if a=='invite':
            if q['age']<18 or i in g['members'] or len(g['invites'])>=16:
                return BLOCK
            g['invites'][str(i)] = tick+12
        elif a=='successor':
            if i not in g['members']:
                return BLOCK
            g['successor'] = i
        elif not _transfer(g,q,'coins',-1):
            return BLOCK
        note = f"{g['name']} {a}: #{pid} to #{i}."
        messages[i].append(note)
        links.append(dict(actor=pid,target=i,detail=note))
    elif a=='lead':
        if g['leader'] and g.get('successor')!=pid:
            return BLOCK
        g['leader'] = pid
        g.pop('successor',None)
    elif a in ('amend','restrict','dissolve'):
        if g.get('motion'):
            return BLOCK
        value = {'amend':text,'restrict':not g['restricted'],'dissolve':True}[a]
        g['motion'] = dict(author=pid,field=a,value=value,voters=g['members'][:],votes={key:True},end=tick+8)
    elif a in ('ratify','oppose'):
        m = g.get('motion')
        if not m or pid not in m['voters'] or key in m['votes']:
            return BLOCK
        m['votes'][key] = a=='ratify'
    elif a in ('fund','give_food','take'):
        field = 'coins' if a=='fund' else 'food'
        if (a=='give_food' and g['food']>=100) or (a=='take' and p['food']>=7):
            return BLOCK
        if not _transfer(g,p,field,-1 if a=='take' else 1):
            return BLOCK
    elif g['domain']=='finance':
        detail = _financial(w,by_id,p,g,a,target,text,messages)
        return detail if detail.startswith('Blocked:') else log(detail,group=gid)
    else:
        return BLOCK
    return log(f"{g['name']} · {a} {text}",group=gid)


def _liquidate(w,g,living):
    cash = g['coins']+g.get('wage',0)
    shares = sum(g.get('shares',{}).values())
    if shares:
        per = cash//shares
        for k,n in g['shares'].items():
            living[int(k)]['coins'] += per*n
            cash -= per*n
    for i in g['members'][:]:
        _leave(w,g,living[i],living[i])
    w['treasury'] += cash+g.get('reserve',0)
    # Town stores can already receive uncapped freight. Keep donations local.
    town = w['community']['towns'].get(g['town'])
    if town:
        town['stock']['food'] += g['food']
    else:
        w['food'] += g['food']


def _ballots(w,s,locals_by_town,messages,events):
    councils = w['community']['councils']
    tick = w['tick']
    for town,m in list(s['polls'].items()):
        if tick<m['end']:
            continue
        law = s['laws'].setdefault(town,{})
        c = councils[town]
        a,value = m['policy'],m['value']
        votes = list(m['votes'].values())
        passed = len(votes)>=2 and sum(votes)*2>len(votes)
        result = 'passed' if passed else 'failed'
        if passed:
            if a in ('recall','impeach'):
                if c['steward']==int(value):
                    c['steward'] = None
                    c['next'] = min(c['next'],tick+4)
                else:
                    result = 'office changed'
            elif a=='public_works':
                buildings = w['community']['towns'][town]['buildings']
                damaged = [b for b in buildings.values() if b['condition']<100]
                if c['funds']>=2 and damaged:
                    c['funds'] -= 2
                    w['treasury'] += 2
                    building = min(damaged,key=lambda b:b['condition'])
                    building['condition'] = min(100,building['condition']+40)
                else:
                    result = 'no repair or funds available'
            else:
                law[a] = value
                law.setdefault('adopted',{})[a] = tick
                if a=='independence':
                    c['autonomy'] = value
                    c['open_trade'] = not value
                    if value:
                        law.pop('federation',None)
        detail = f"{town} referendum {a}: {result} ({sum(votes)} of {len(votes)})."
        _record(s,tick,m['author'],detail,town=town,policy=a,value=value,result=result)
        events.append(detail)
        del s['polls'][town]
    for town,law in s['laws'].items():
        c = councils[town]
        if law.get('assembly') and c['steward'] is not None:
            events.append(f'{town} direct assembly supersedes the steward office.')
            c['steward'] = None
        if tick%8:
            continue
        residents = locals_by_town.get(town,[])
        if law.get('tax') and tick%16==0 and law['adopted']['tax']<tick:
            for p in residents:
                if p['age']>=18 and p['coins']>3:
                    if p.get('tax_refusal',0)>=tick:
                        p.setdefault('arrears',{}).setdefault(town,0)
                        p['arrears'][town] += 1
                        messages[p['id']].append('Refused municipal levy. One coin owed.')
                    else:
                        p['coins'] -= 1
                        c['funds'] += 1
                        messages[p['id']].append('Paid 1 municipal tax coin.')
        other = law.get('federation')
        if other and s['laws'].get(other,{}).get('federation')==town:
            if c['funds']>councils[other]['funds']+1:
                c['funds'] -= 1
                councils[other]['funds'] += 1
                events.append(f'{town} sent 1 federation coin to {other}.')
        if law.get('welfare') and c['funds'] and residents:
            q = min(residents,key=lambda p:(p['coins'],p['id']))
            if q['coins']<2:
                q['coins'] += 1
                c['funds'] -= 1
                messages[q['id']].append('Received 1 welfare coin.')


def finish(w,people,messages,events):
    s = w['agency'].get('unions')
    if not s:
        return
    tick = w['tick']
    living = {p['id']:p for p in people if not p.get('died')}
    locals_by_town = {}
    for p in people:
        if not p.get('died'):
            locals_by_town.setdefault(p['town'],[]).append(p)
            continue
        for gid in list(p.get('affiliations',{}).values()):
            g = s['groups'][gid]
            beneficiary = living.get(households.heir_id(p,living))
            _leave(w,g,p,beneficiary)
    for gid,g in list(s['groups'].items()):
        for table in ('invites','cover'):
            for k,end in list(g.get(table,{}).items()):
                if end<=tick or int(k) not in living:
                    del g[table][k]
        m = g.get('motion')
        if m and m['end']<=tick:
            passed = sum(m['votes'].values())*2>len(m['voters'])
            field = m['field']
            events.append(f"{g['name']} {'passed' if passed else 'rejected'} {field}.")
            _record(s,tick,m['author'],events[-1],group=gid)
            del g['motion']
            if passed and field=='dissolve':
                _liquidate(w,g,living)
                del s['groups'][gid]
                continue
            elif passed:
                g['rules' if field=='amend' else 'restricted'] = m['value']
        if not g['members']:
            _liquidate(w,g,living)
            del s['groups'][gid]
    for eid,m in list(s['meetings'].items()):
        if tick<m['end']:
            continue
        del s['meetings'][eid]
        entrants = m['attendees']
        result = f"{m['name']}: {len(entrants)} participants, {len(m['spectators'])} spectators."
        if entrants and m['kind'] in ('wager','sport','tournament'):
            # A voluntary wager is against other entrants only, never the treasury.
            winner = random.Random(f"{tick}/{eid}").choice(entrants)
            if winner in living:
                living[winner]['coins'] += m['pot']
                messages[winner].append(f"Won {m['name']}, pot {m['pot']}.")
            else:
                w['treasury'] += m['pot']
            result += f" Winner #{winner}, pot {m['pot']}."
        _record(s,tick,m['host'],result,meeting=eid)
        events.append(result)
        if m['repeat'] and m['host'] in living and _free(s,m['town'],m['place'],m['start']+8):
            m.update(start=m['start']+8,end=m['end']+8,repeat=m['repeat']-1,
                     attendees=[],spectators=[],pot=0)
            s['meetings'][eid] = m
    _ballots(w,s,locals_by_town,messages,events)
