"""Prospective local codes, private transactions and contestable claims.

Nothing in a jury ballot consults the secret record. Only a voluntary report,
a witness or a submitted document puts information before other people.
"""
import civic

DOMAINS = ('law','underground')
TERMS = {
    'bribe':'pay steward 1 coin for influence',
    'demand':'demand 1 coin under threat',
    'advance':'promise 1 food later for 1 coin now',
    'offbook':'sell 1 food off market for 1 coin',
    'smuggle':'ship 1 food across closed trade border for 1 coin',
    'crew':'form a private trading partnership',
}
CODE = 'Fraud, forgery, breach, bribery, diversion, threats and covert trade: 1 coin fine after appeal.'


def _state(w):
    return w.get('agency',{}).get('hearings',{})


def _new(w):
    return w['agency'].setdefault('hearings', dict(codes={},motions={},cases={},closed=[],votes=[]))


def _court(w,town):
    return w['community']['councils'].get(town,{}).get('court',False)


def _recent(p,town,start):
    return next((e for e in reversed(p.get('_evidence',[]))
                 if e['town']==town and e['tick']>start and not e.get('filed')),None)


def _case(s,p):
    town,pid = p['town'],p['id']
    cases = [c for c in s.get('cases',{}).values() if c['town']==town]
    return next((c for c in cases if c['actor']==p.get('contact')),
                next((c for c in cases if pid in (c['actor'],c['reporter'])),
                     next(iter(cases),None)))


def context(w,p,domain):
    s, town = _state(w),p['town']
    if domain=='underground':
        lines = []
        d = p.get('_deal')
        if d:
            lines.append(f"#{d['sender']} offered {TERMS[d['kind']]}. Claim: {d['note']!r}")
        if p.get('_crew'):
            lines.append(f"Partner #{p['_crew']}.")
        if p.get('_owe'):
            lines.append(f"Delivery due T{p['_owe']['until']}.")
        return ' '.join(lines)[:250]
    if not _court(w,town):
        return 'No local court. Residents can propose one in government.'
    c = _case(s,p)
    if c:
        testimony = next(iter(c['testimony'].values()),'')
        return (f"{c['id']} allegation by #{c['reporter']} vs #{c['actor']}: {c['claim'][:60]!r}. "
                f"Defense {c.get('defense','')[:28]!r}. Appeal {c.get('appeal','')[:30]!r}. Witness {testimony[:24]!r}. "
                f"Record {c.get('document','none')[:50]!r}. {c['stage']} to T{c['end']}.")[:250]
    code = s.get('codes',{}).get(town)
    return ('Effective after T'+str(code['adopted'])+'. '+CODE) if code else 'No supplementary code yet. '+CODE


def _trades(w,p,q,out):
    pid,town = p['id'],p['town']
    g = w['community']['councils'][town]
    d = p.get('_deal')
    if d:
        key = str(d['sender'])
        out['j_agree'] = (f"Agree to #{key}: "+TERMS[d['kind']],key)
        out['j_refuse'] = ('Refuse without payment',key)
    debt = p.get('_owe')
    if debt:
        if p['food']:
            out['j_deliver'] = ('Fulfill advance by delivering 1 food',str(debt['buyer']))
        out['j_breach'] = ('Repudiate obligation and keep advance',str(debt['buyer']))
    if p.get('_crew'):
        out['j_leave'] = ('Leave partnership',str(p['_crew']))
        if p['coins']:
            out['j_back'] = ('Transfer partner 1 coin',str(p['_crew']))
    if g['steward']==pid and g['funds']:
        out['j_divert'] = ('Divert 1 council coin to yourself',None)
    if p['energy']>=5 and not p.get('_false_receipt'):
        out['j_forge'] = ('Make false delivery receipt for 5 energy',None)
    if not q or q.get('_deal') or q['age']<18 or q['id']==pid:
        return
    def offer(kind):
        out['j_'+kind] = (f"Ask #{q['id']}: "+TERMS[kind],str(q['id']))
    if q['town']==town:
        if q['id']==g['steward'] and p['coins']:
            offer('bribe')
        if q['coins']:
            offer('demand')
            if not debt:
                offer('advance')
            if p['food']:
                offer('offbook')
        if not p.get('_crew') and not q.get('_crew'):
            offer('crew')
    elif (q['town'] in w['community']['councils'] and p['food'] and q['coins']
          and not civic.council.trading(w['community'],town,q['town'])):
        offer('smuggle')


def options(w,people,p,domain):
    town,pid,s = p['town'],p['id'],_state(w)
    g = w['community']['councils'].get(town)
    if p['age']<18 or not g:
        return {}
    q = next((r for r in people if r['id']!=pid and r['age']>=18 and
              (r['id']==p['contact'] if p.get('contact') else r['town']==town)),None)
    out = {}
    if domain=='underground':
        _trades(w,p,q,out)
        return out
    if domain!='law' or not g.get('court'):
        return {}
    motion = s.get('motions',{}).get(town)
    code = s.get('codes',{}).get(town)
    if not motion:
        out['j_propose'] = (('Repeal' if code else 'Propose')+' supplemental code',None)
    elif str(pid) not in motion['ballots']:
        for ballot in ('yes','no'):
            out['j_'+ballot] = (f"Vote {ballot} to "+('repeal' if code else 'adopt')+' code',None)
    if not code or w['tick']<code['adopted']:
        return out
    if p['energy']>=5:
        out['j_audit'] = ('Inspect recent municipal withdrawals for 5 energy',None)
    record = _recent(p,town,code['adopted'])
    accused = {c['actor'] for c in s['cases'].values()}
    if (record and record['actor'] not in accused and any(r['id']==record['actor'] and r['town']==town for r in people)
            and not any(c['actor']==record['actor'] and c['incident']==record['tick'] for c in s['closed'])):
        out['j_report'] = (f"Report #{record['actor']}: "+record['detail'][:70],record['id'])
    if q and q['town']==town and q['id'] not in accused:
        out['j_allege'] = (f"Accuse #{q['id']} about this shift via speech, even falsely",str(q['id']))
    c = _case(s,p)
    if not c:
        return out
    k = c['id']
    party = pid in (c['actor'],c['reporter'])
    if c['stage'] in ('hearing','appeal'):
        if pid==c['actor'] and 'defense' not in c:
            out['j_answer'] = ('Contest allegation in speech',k)
        if not party and str(pid) not in c['testimony'] and len(c['testimony'])<8:
            out['j_testify'] = ('Give testimony in speech, unverified',k)
        if (record and record['actor']==c['actor'] and 'document' not in c
                and record['tick']==c['incident']):
            out['j_evidence'] = ('Submit observation '+record['detail'][:45],k)
        if not party and str(pid) not in c['ballots'] and w['tick']>=c['end']-4:
            out['j_convict'] = ('Vote to convict on case '+k,k)
            out['j_acquit'] = ('Vote to acquit on case '+k,k)
    elif c['stage']=='review' and pid==c['actor']:
        out['j_appeal'] = ('Appeal finding via speech before fine',k)
    elif c['stage']=='convicted' and pid==c['actor']:
        if p['coins']:
            out['j_repay'] = ('Pay reporter 1 coin in restitution',k)
        if p['energy']>=5 and w['community']['towns'][town]['forest']<100:
            out['j_service'] = ('Rehabilitate through planting for 5 energy',k)
    if c['stage'] in ('review','convicted') and not party and g['steward']==pid:
        out['j_pardon'] = ('Pardon. No refund of a settled fine',k)
    return out


def _observe(p,actor,town,tick,detail):
    records = p.setdefault('_evidence',[])
    records.append(dict(actor=actor,town=town,tick=tick,detail=detail,
                        id=f"{actor}-{tick}-{len(records)}"))
    del records[:-8]


def _fact(p,town,tick,kind,peer):
    history = p.setdefault('_conduct',[])
    history.append(dict(town=town,tick=tick,kind=kind,peer=peer))
    del history[:-16]


def _trade(w,db,p,a,target,text):
    town,tick,pid = p['town'],w['tick']+1,p['id']
    q = db.get(int(target)) if target else None
    g = w['community']['councils'][town]
    out = {}
    _trades(w,p,q,out)
    blocked = 'Blocked: terms or balances changed.'
    if out.get('j_'+a,())[1:]!=(target,):
        return blocked
    if a in TERMS:
        note = text
        forged = a=='advance' and p.pop('_false_receipt',False)
        if forged:
            note = 'Delivery certified. '+note
        q['_deal'] = dict(sender=pid,kind=a,town=town,note=note[:85],until=tick+6)
        _fact(p,town,tick,'fraud' if forged else a,q['id'])
        if a!='crew':
            _observe(q,pid,town,tick,'Request: '+TERMS[a]+'. '+note[:40])
        return 'Sent private request.'
    if a=='refuse':
        del p['_deal']
        return 'Refused private request.'
    if a=='agree':
        d = p['_deal']
        if not q or q['town']!=d['town']:
            return blocked
        other = dict(p)
        del other['_deal']
        available = {}
        kind = d['kind']
        _trades(w,q,other,available)
        if 'j_'+kind not in available:
            return blocked
        if kind=='crew':
            p['_crew'],q['_crew'] = q['id'],pid
        else:
            if kind=='bribe':
                q['coins'] -= 1
                p['coins'] += 1
            else:
                p['coins'] -= 1
                q['coins'] += 1
            if kind=='advance':
                q['_owe'] = dict(buyer=pid,town=d['town'],until=tick+6)
            if kind in ('offbook','smuggle'):
                q['food'] -= 1
                p['food'] += 1
            _observe(q,pid,d['town'],tick,'Accepted '+kind+' transaction')
            _observe(p,q['id'],d['town'],tick,'Completed '+kind+' transaction')
        _fact(p,d['town'],tick,'accepted '+kind,q['id'])
        del p['_deal']
        return 'Private agreement reached.'
    if a=='forge':
        p['energy'] -= 5
        p['_false_receipt'] = True
    elif a=='divert':
        g['funds'] -= 1
        p['coins'] += 1
        rows = _new(w).setdefault('_withdrawals',[])
        rows.append(dict(actor=pid,town=town,tick=tick))
        del rows[:-40]
    elif a in ('deliver','breach'):
        if not q or (a=='deliver' and q['food']>=7):
            return blocked
        if a=='deliver':
            p['food'] -= 1
            q['food'] += 1
        _observe(q,pid,p['_owe']['town'],tick,'Food delivered' if a=='deliver' else 'Delivery refused')
        del p['_owe']
    elif a=='leave':
        if q:
            q.pop('_crew',None)
        del p['_crew']
    elif a=='back':
        if not q:
            return blocked
        p['coins'] -= 1
        q['coins'] += 1
    _fact(p,town,tick,a,q['id'] if q else None)
    return 'Private action recorded.'


def _archive(s,c,tick,outcome,events):
    s['cases'].pop(c['id'])
    s['closed'].append(dict(c,closed=tick,outcome=outcome))
    del s['closed'][:-32]
    events.append(f"{c['town']} case {c['id']}: {outcome}.")


def act(w,by_id,p,action,target,decision,messages,events,links):
    s = _new(w)
    pid,town,tick = p['id'],p['town'],w['tick']+1
    key = str(pid)
    a = action[2:]
    text = decision.get('speech','').strip()[:85]
    blocked = 'Blocked: proceeding no longer available.'
    if a in TERMS or a in ('agree','refuse','divert','forge','deliver','breach','leave','back'):
        return _trade(w,by_id,p,a,target,text)
    if not _court(w,town):
        return blocked
    code = s['codes'].get(town)
    motion = s['motions'].get(town)
    if a=='propose':
        if motion:
            return blocked
        s['motions'][town] = dict(author=pid,end=tick+6,ballots={},repeal=bool(code))
        events.append(f"{town} opened a code ballot on conduct and fines.")
        return events[-1]
    if a in ('yes','no'):
        if not motion or key in motion['ballots']:
            return blocked
        motion['ballots'][key] = a
        return 'Voted '+a+' on supplemental code.'
    if not code:
        return blocked
    record = _recent(p,town,code['adopted'])
    if a=='audit':
        if p['energy']<5:
            return blocked
        p['energy'] -= 5
        for row in reversed(s.get('_withdrawals',[])):
            if row['town']==town and row['tick']>code['adopted'] and row['actor']!=pid:
                _observe(p,row['actor'],town,row['tick'],'Ledger shows personal withdrawal of 1 coin')
                break
        return 'Audited local disbursements privately.'
    if a in ('allege','answer','testify','appeal') and not text:
        return 'Blocked: no statement.'
    if a in ('allege','report'):
        if a=='report':
            if not record or record['id']!=target:
                return blocked
            actor = record['actor']
        else:
            actor = int(target)
        if (actor not in by_id or actor==pid or by_id[actor]['town']!=town or
                any(c['actor']==actor for c in s['cases'].values())):
            return blocked
        k = f"J{tick}-{pid}"
        charge = 'observed conduct' if a=='report' else 'unverified allegation'
        c = dict(id=k,town=town,actor=actor,reporter=pid,charge=charge,filed=tick,
                 incident=record['tick'] if a=='report' else tick,claim=text or record['detail'],
                 adopted=code['adopted'],testimony={},stage='hearing',end=tick+7,ballots={})
        if a=='report':
            c['document'] = record['detail']
            record['filed'] = k
        s['cases'][k] = c
        detail = f"{town} case {k}: #{pid} accused #{actor}. Allegation only."
        events.append(detail)
        messages[actor].append(detail)
        return detail
    c = s['cases'].get(target)
    if not c or c['town']!=town:
        return blocked
    if a=='answer':
        c['defense'] = text
    elif a=='testify':
        if len(c['testimony'])>=8:
            return blocked
        c['testimony'][key] = text
    elif a=='evidence':
        if 'document' in c or not record or record['actor']!=c['actor'] or record['tick']!=c['incident']:
            return blocked
        c['document'] = record['detail']
    elif a in ('convict','acquit'):
        if pid in (c['actor'],c['reporter']) or key in c['ballots']:
            return blocked
        c['ballots'][key] = a
    elif a=='appeal':
        c.update(stage='appeal',end=tick+7,initial=c['ballots'],ballots={},appeal=text)
    elif a=='pardon':
        if c['stage']=='convicted':
            civic.reputation(by_id[c['actor']],'accountability',1)
        _archive(s,c,tick,'pardoned',events)
    elif a in ('repay','service'):
        if a=='repay':
            recipient = by_id.get(c['reporter'])
            if not p['coins'] or not recipient:
                return blocked
            p['coins'] -= 1
            recipient['coins'] += 1
            messages[recipient['id']].append('Received one coin restitution for '+target+'.')
        else:
            site = w['community']['towns'][town]
            if site['forest']>=100 or p['energy']<5:
                return blocked
            site['forest'] += 1
            p['energy'] -= 5
        civic.reputation(p,'accountability',1)
        _archive(s,c,tick,'restitution' if a=='repay' else 'community service',events)
    else:
        raise ValueError(action)
    return f"Case {target}: {a}."


def finish(w,people,messages,events):
    s,tick = _new(w),w['tick']
    living = {p['id']:p for p in people if not p.get('died')}
    for p in people:
        pid = p['id']
        deal = p.get('_deal')
        if deal and (tick>=deal['until'] or deal['sender'] not in living):
            del p['_deal']
        if p.get('_crew') not in living:
            p.pop('_crew',None)
        debt = p.get('_owe')
        if debt and (tick>=debt['until'] or pid not in living or debt['buyer'] not in living):
            if debt['buyer'] in living and pid in living:
                _observe(living[debt['buyer']],pid,debt['town'],tick,'Advance expired without delivery')
                _fact(p,debt['town'],tick,'unfulfilled',debt['buyer'])
            del p['_owe']
    for town,m in list(s['motions'].items()):
        if not _court(w,town):
            del s['motions'][town]
        elif m['end']<=tick:
            votes = list(m['ballots'].values())
            passed = len(votes)>=2 and votes.count('yes')>len(votes)/2
            if passed:
                if m['repeal']:
                    s['codes'].pop(town,None)
                else:
                    s['codes'][town] = dict(author=m['author'],adopted=tick,text=CODE)
            s['votes'].append(dict(m,town=town,passed=passed))
            del s['votes'][:-24]
            del s['motions'][town]
            events.append(f"{town} code motion "+('passed.' if passed else 'failed.'))
    for town in list(s['codes']):
        if not _court(w,town):
            del s['codes'][town]
            events.append(f"{town} supplemental code ended with its court.")
    for c in list(s['cases'].values()):
        town,actor = c['town'],c['actor']
        if town not in s['codes'] or actor not in living:
            _archive(s,c,tick,'jurisdiction ended' if town not in s['codes'] else 'accused deceased',events)
            continue
        if tick<c['end']:
            continue
        if c['stage'] in ('hearing','appeal'):
            votes = list(c['ballots'].values())
            if len(votes)<2 or votes.count('convict')<=len(votes)/2:
                outcome = ('reversed' if c['stage']=='appeal' else
                           'acquitted' if len(votes)>=2 and votes.count('acquit')>len(votes)/2 else 'no ruling')
                _archive(s,c,tick,outcome,events)
                continue
            if c['stage']=='hearing':
                c.update(stage='review',end=tick+3)
                messages[actor].append(f"Case {c['id']}: appeal by T{c['end']} before fine.")
                continue
        if c['stage']=='convicted':
            _archive(s,c,tick,'conviction stands',events)
            continue
        p = living[actor]
        fine = min(1,p['coins'])
        p['coins'] -= fine
        w['community']['councils'][town]['funds'] += fine
        c.update(stage='convicted',end=tick+12,fine=fine)
        civic.reputation(p,'accountability',-1)
        detail = f"{town} case {c['id']}: convicted by peers. Fine collected: {fine}."
        messages[actor].append(detail)
        events.append(detail)
