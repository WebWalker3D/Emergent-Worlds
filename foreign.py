"""Optional bilateral commitments and exchanges at the existing dispatch barrier.

Country and resident IDs always travel together. Signals route from settled
snapshots, with both parties' receipts created by a single pure matching rule.
"""
import civic
import migration

DOMAINS = ('diplomacy',)
PACT = {'mission': 'open diplomatic missions and storefront trade',
        'federation': 'federate for visa-free education',
        'union': 'form a political union with duty-free trade',
        'peace': 'settle the dispute and reopen commerce',
        'tribunal': 'submit this dispute to both peer courts'}
LEVELS = ('independent','mission','federation','union')
EXCHANGES = {'f_quote','f_ship','f_order','f_visa','f_grant','f_exhibit','f_lesson'}
GOVERNMENT = {'f_propose','f_accept','f_quit','f_grant','f_deny','f_dispute','f_judge'}


def active(w):
    return 'foreign' in w and w.get('agency',{}).get('version',0)>=3


def disputed(f,other):
    return bool(f.get('relations',{}).get(other,{}).get('dispute'))


def _peer(f,p):
    focus = p.get('foreign_target')
    return focus if focus in f['contacts'] else next(iter(f['contacts']),None)


def _knows(f,p,lang):
    return lang==f.get('language','en') or lang in p.get('languages',[])


def context(w,p,domain):
    if not active(w):
        return ''
    f = w['foreign']
    peer = _peer(f,p)
    if not peer:
        return 'No contact yet. Expeditions are in international.'
    r = f.get('relations',{}).get(peer,{})
    status = r.get('status','independent')
    text = f"{peer}, {status}. "
    if r.get('dispute'):
        text += 'Dispute suspends commerce: '+repr(r['dispute']['text'][:56])+' '
    if r.get('offer'):
        text += 'Proposed '+r['offer']['item']+' '+repr(r['offer']['text'][:48])+' '
    for b in ('lesson','exhibit'):
        item = r.get(b)
        if item and _knows(f,p,item['language']):
            text += f"{peer} #{item['actor']}: {item['text']!r} "
    if r.get('translation'):
        text += 'Unverified translation '+repr(r['translation']['text'])
    return (migration.context(w,p)+text)[:250]


def options(w,people,p,domain):
    if not active(w) or p['age']<18:
        return {}
    f = w['foreign']
    peer = _peer(f,p)
    if not peer:
        return {}
    r = f.get('relations',{}).get(peer,{})
    out = {}

    def add(action,text,item=''):
        out['f_'+action] = (text,peer+':'+str(item))

    if len(f['contacts'])>1:
        other = f['contacts'][(f['contacts'].index(peer)+1)%len(f['contacts'])]
        add('focus','Inspect contacts with '+other,other)
    if p['energy']<5:
        return out
    pid = p['id']
    g = w['community']['councils'].get(p['town'],{})
    level = LEVELS.index(r.get('status','independent'))
    blocked = peer in f['blocked'] or disputed(f,peer)
    steward = g.get('steward')==pid and p.get('citizenship',f['name'])==f['name']
    migration.options(w,people,p,peer,steward,blocked,out)
    if steward:
        if r.get('offer') and (not blocked or r['offer']['item'] in ('peace','tribunal')):
            kind = r['offer']['item']
            add('accept','Ratify: '+PACT[kind],kind)
        if level:
            add('quit','Leave political and diplomatic pacts')
        if disputed(f,peer):
            add('propose','Propose peace or tribunal, choose word in speech')
            if r.get('tribunal') and g.get('court') and f['name'] not in r.get('judgments',{}):
                add('judge','Peer court delegate: speech settle or uphold')
        else:
            add('dispute','File territorial dispute in speech, suspend trade')
            if not blocked and level<3:
                kind = LEVELS[level+1]
                add('propose','Propose to '+PACT[kind]+', terms in speech',kind)
        if r.get('applicant') and not blocked:
            actor = r['applicant']['actor']
            add('grant',f"Grant #{actor} a 24-shift foreign study visa",actor)
            add('deny',f"Decline #{actor}'s study visa",actor)
    lang = r.get('language')
    if lang and not _knows(f,p,lang):
        add('language','Study language '+lang,lang)
    if r.get('exhibit') and _knows(f,p,r['exhibit']['language']):
        add('translate','Publish your own translation in speech')
    if blocked:
        return out
    if r.get('visas',{}).get(str(pid),0)>w['tick'] or level>=2:
        lesson = r.get('lesson')
        if lesson and lesson['item'] not in p.get('techniques',[]) and _knows(f,p,lesson['language']):
            add('study','Study foreign lesson in '+lesson['item'],lesson['item'])
    else:
        add('visa','Request study visa from '+peer)
    if p.get('techniques'):
        add('lesson','Offer lesson in speech on '+p['techniques'][0],p['techniques'][0])
    books = w['agency'].get('works',{}).get('catalog',{})
    copy = next((b for b in reversed(list(books.values())) if b['owner']==pid and
                 b.get('published') and not b.get('venue') and b.get('opens',0)<=w['tick']),None)
    if copy:
        add('exhibit','Share excerpt of '+copy['title'],copy['id'])
    trade = r.get('trade')
    if level and not trade and str(pid) in w['community']['shops']:
        add('quote','Offer one ration abroad for one coin in four shifts')
    if trade and trade['at']==w['tick']+1:
        if trade['seller']==f['name'] and trade['actor']==pid and p['food']:
            add('ship','Send ration now, unmatched order refunded')
        if trade['seller']==peer and p['coins'] >= (1 if level==3 else 2):
            add('order','Buy ration, unmatched refunded. Coins '+str(1 if level==3 else 2),trade['actor'])
    return out


def act(w,by_id,p,action,target,decision,messages,events,links):
    f = w['foreign']
    if action in migration.ACTIONS:
        return migration.act(w,by_id,p,action,target)
    peer,_,item = target.partition(':')
    pid = p['id']
    tick = w['tick']+1
    speech = ' '.join((decision.get('speech') or '').split())[:115]
    r = f.get('relations',{}).get(peer,{})
    if action=='f_focus':
        p['foreign_target'] = item
        return 'Reviewed relations with '+item+'.'
    if p['energy']<5:
        return 'Blocked: needs five energy.'
    if action=='f_language':
        p.setdefault('languages',[]).append(item)
        p['energy'] -= 5
        return 'Studied foreign language '+item+'.'
    if action=='f_study':
        if item in p.get('techniques',[]):
            return 'Blocked: already trained.'
        p.setdefault('techniques',[]).append(item)
        p['expertise'][2] += 1
        p['energy'] -= 5
        return 'Learned '+item+' from '+peer+'.'
    if action=='f_translate':
        if not speech:
            return 'Blocked: no translation.'
        r['translation'] = dict(actor=pid,text=speech,tick=tick,source=r['exhibit']['item'])
        p['energy'] -= 5
        events.append(f"#{pid} interpreted {peer}'s exhibit: {speech}")
        return events[-1]
    if peer in f['blocked'] and action in EXCHANGES:
        return 'Blocked: border closed.'
    if any(d['dest']==peer and (d['kind']==action or
            d['kind'] in GOVERNMENT and action in GOVERNMENT) for d in f['dispatches']):
        return 'Blocked: another delegation already dispatched.'
    if action=='f_propose' and not item:
        item = speech.lower()
        if item not in ('peace','tribunal'):
            return 'Blocked: choose peace or tribunal.'
    if action=='f_judge':
        item = speech.lower()
        if item not in ('settle','uphold'):
            return 'Blocked: choose settle or uphold.'
    if action in ('f_dispute','f_lesson','f_propose') and not speech:
        return 'Blocked: needs public text.'
    if action=='f_exhibit':
        b = w['agency']['works']['catalog'].get(item)
        if not b or b['owner']!=pid:
            return 'Blocked: ownership changed.'
        speech = (b['title']+' — '+b['text'])[:115]
    charge = 0
    if action=='f_ship':
        if not p['food']:
            return 'Blocked: ration unavailable.'
        p['food'] -= 1
    if action=='f_order':
        charge = 1 if r.get('status')=='union' else 2
        if p['coins']<charge:
            return 'Blocked: no funds.'
        p['coins'] -= charge
    p['energy'] -= 5
    f['dispatches'].append(dict(origin=f['name'],dest=peer,kind=action,item=item,actor=pid,
                                text=speech,tick=tick,language=f.get('language','en'),charge=charge))
    events.append(f"{p['name']} sent {action[2:]} to {peer}.")
    return events[-1]


def route(states,d,result,closed):
    """Do not charge either side twice when a process stops at the barrier."""
    sender,peer,kind = d['origin'],d['dest'],d['kind']
    abroad = states[peer]['foreign']
    compatible = active(states[peer])
    if kind in ('f_order','f_ship'):
        partner = next((x for x in abroad['dispatches'] if x['dest']==sender and
                        ((kind=='f_order' and x['kind']=='f_ship' and d['item']==str(x['actor'])) or
                         (kind=='f_ship' and x['kind']=='f_order' and x['item']==str(d['actor'])))),None)
        if not compatible or closed or not partner:
            result[sender].append(dict(d,kind='f_refund',asset=kind,recipient=d['actor'],dest=sender))
        else:
            result[peer].append(dict(d,recipient=partner['actor']))
        return
    if not compatible or closed and (kind in EXCHANGES or
            kind in ('f_propose','f_accept') and d['item'] not in ('peace','tribunal')):
        return
    if kind=='f_accept':
        offer = abroad.get('relations',{}).get(sender,{}).get('sent')
        if not offer or offer['item']!=d['item'] or any(
                x['dest']==sender and x['kind'] in ('f_quit','f_dispute') for x in abroad['dispatches']):
            return
    if kind=='f_quote' and any(x['kind']==kind and x['dest']==sender for x in abroad['dispatches']) and sender>peer:
        return
    result[peer].append(d)
    if kind in ('f_propose','f_accept','f_quit','f_dispute','f_judge','f_quote','f_grant','f_deny'):
        result[sender].append(dict(d,dest=sender,peer=peer))


def receive(w,d,events):
    f = w['foreign']
    other = d.get('peer',d['origin'])
    if d['kind'] in ('f_order','f_ship','f_refund'):
        return  # Settle personal receipts after all deaths.
    r = f.setdefault('relations',{}).setdefault(other,{})
    if other==d['origin']:
        r['language'] = d['language']
    kind,item = d['kind'],d['item']
    if kind=='f_propose':
        r['sent' if d.get('peer') else 'offer'] = dict(d,until=w['tick']+12)
    elif kind=='f_accept':
        r.pop('offer',None)
        r.pop('sent',None)
        if item=='peace':
            for key in ('tribunal','dispute','judgments'):
                r.pop(key,None)
        elif item=='tribunal':
            r['tribunal'] = w['tick']
            r['judgments'] = {}
        else:
            r.update(status=item,since=w['tick'])
    elif kind=='f_quit':
        r.update(status='independent',since=w['tick'])
        r.pop('offer',None)
        r.pop('sent',None)
    elif kind=='f_dispute':
        r['dispute'] = d
        for key in ('offer','sent','tribunal','judgments'):
            r.pop(key,None)
    elif kind=='f_judge':
        if not r.get('tribunal'):
            return
        r['judgments'][d['origin']] = item
        if len(r['judgments'])==2:
            if all(v=='settle' for v in r['judgments'].values()):
                r.pop('dispute',None)
            r.pop('tribunal',None)
    elif kind=='f_quote':
        r['trade'] = dict(at=d['tick']+4,actor=d['actor'],seller=d['origin'])
    elif kind=='f_visa':
        r['applicant'] = dict(d,until=w['tick']+12)
    elif kind in ('f_grant','f_deny'):
        if d.get('peer'):
            r.pop('applicant',None)
        elif kind=='f_grant':
            r.setdefault('visas',{})[item] = w['tick']+24
    elif kind in ('f_exhibit','f_lesson'):
        r[kind[2:]] = d
        if kind=='f_exhibit':
            r.pop('translation',None)
    events.append(f"{other} · {kind[2:]} {item}.")


def finish(w,people,messages,events):
    if not active(w):
        return
    f = w['foreign']
    for r in f.get('relations',{}).values():
        for key in ('offer','sent','applicant'):
            if r.get(key,{}).get('until',w['tick']+1)<=w['tick']:
                del r[key]
        if r.get('trade',{}).get('at',w['tick']+1)<=w['tick']:
            del r['trade']
        for pid,end in list(r.get('visas',{}).items()):
            if end<=w['tick']:
                del r['visas'][pid]
    alive = {p['id']:p for p in people if not p.get('died')}
    for d in f['inbox']:
        if d['kind'] not in ('f_order','f_ship','f_refund'):
            continue
        recipient = alive.get(d['recipient'])
        if d.get('asset',d['kind'])=='f_order':
            coins = d['charge'] if d['kind']=='f_refund' else 1
            # The receiving country collects the importer's agreed duty.
            w['treasury'] += d['charge']-coins
            if recipient:
                recipient['coins'] += coins
            else:
                w['treasury'] += coins
            amount = f"{coins} coin(s)"
        elif recipient and recipient['food']<7:
            recipient['food'] += 1
            amount = 'one ration'
        else:
            delivered = int(w['food']<w['pantry_capacity'])
            w['food'] += delivered
            amount = 'one ration to pantry' if delivered else 'one ration lost to overflow'
        detail = f"Border {d['kind'][2:]} for #{d['recipient']}: {amount}."
        if recipient:
            messages[recipient['id']].append(detail)
        events.append(detail)
