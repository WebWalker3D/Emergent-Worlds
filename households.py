"""Voluntary relationships, recreation, homes and bequests.

Offers bind both people and the terms when made. A reply clears at the end
of its shift so withdrawal, a move, death or loss of funds can stop it
regardless of work lottery order. No possessions are seeded on activation.
"""
import random

DOMAINS = ('relationships', 'family', 'homes', 'recreation')
FEELINGS = ('trust', 'affection', 'admiration', 'respect', 'resentment',
            'rivalry', 'fear', 'loyalty', 'friendship')
ROMANCE = ('date', 'marry', 'reconcile')
INVITES = {
    'friend': 'friendship', 'best': 'best friendship', 'date': 'dating',
    'marry': 'marriage', 'reconcile': 'resume marriage', 'adopt': 'adoption',
    'meal': 'shared meal (host gives 1 food)', 'reunion': 'family reunion',
    'visit_home': 'visit', 'room': 'free room', 'lease': 'room, 1 coin for 12 shifts',
    'game': 'game', 'wager': 'coin toss, loser pays winner 1 coin'
}


def heir_id(p, living):
    return next((i for i in [p.get('will'), *p.get('children', []),
                             *p.get('adopted_children', [])] if i in living and i != p['id']), None)


def _extended(w):
    return w.get('agency',{}).get('version',0)>=4


def _home_state(w):
    return w.get('agency', {}).get('households', {})


def _register(w):
    return w['agency'].setdefault('households', dict(homes={}, items={}, offers={}, stories=[]))


def _family(p):
    return {x for x in [p['id'], p.get('parent'), p.get('adoptive_parent'), p.get('guardian'),
                        *p.get('children', []), *p.get('adopted_children', []),
                        *p.get('ancestors', [])] if x is not None}


def _related(p, q):
    return bool(_family(p) & _family(q))


def _eligible(p, q, kind, homes):
    if not q or p['id']==q['id'] or p['town']!=q['town']:
        return False
    if kind=='adopt':
        return (p['age']>=18 and not p.get('childless') and 6<=q['age']<18
                and q.get('guardian')==p['id'] and not q.get('adoptive_parent'))
    if min(p['age'],q['age'])<18:
        return False
    if kind in ROMANCE:
        if _related(p,q) or p.get('single') or q.get('single'):
            return False
        if kind=='date':
            return not p.get('partner') and not q.get('partner')
        return (p.get('partner')==q['id'] and q.get('partner')==p['id']
                and p.get('union_status')==('dating' if kind=='marry' else 'separated'))
    if kind in ('friend','best'):
        return q['id'] not in p.get('friends' if kind=='friend' else 'best',[]) and (
            kind=='friend' or q['id'] in p.get('friends',[]))
    if kind=='meal':
        return p['food']>=1 and q['food']<7
    if kind=='reunion':
        return _related(p,q)
    if kind=='wager':
        return min(p['coins'],q['coins'])>=1
    if kind in ('room','lease'):
        h = homes.get(p.get('house'))
        return (h and h['owner']==p['id'] and len(h['occupants'])<4 and h['condition']
                and not q.get('house') and (kind=='room' or q['coins']>=1))
    return True


def context(w,p,domain):
    s = _home_state(w)
    lines = _extras_context(w,p,domain) if _extended(w) else []
    o = s.get('offers',{}).get(str(p['id']))
    if o:
        lines.append(f"Invitation: {o['kind']} by #{o['sender']} through T{o['until']}.")
    if p.get('partner'):
        lines.append(f"{p['union_status']} #{p['partner']}.")
    if domain=='relationships':
        peer = str(p.get('contact'))
        if peer in p.get('_feelings',{}):
            lines.append('Your feelings '+str(p['_feelings'][peer]))
        if p.get('_confidences'):
            msg = p['_confidences'][-1]
            lines.append(f"Private from #{msg['from']}: {msg['text']!r}")
    if domain=='homes':
        h = s.get('homes',{}).get(p.get('house'))
        if h:
            lines.append(f"Home {h['plot']} condition {h['condition']}, shared food {h['food']}.")
        if p.get('keepsakes'):
            lines.append('Item: '+s['items'][p['keepsakes'][0]]['name'])
        if p.get('titles'):
            lines.append('Deed: '+str(p['titles'][0]))
    return ' '.join(lines)[:250]


def options(w,people,p,domain):
    if domain not in DOMAINS or p['age']<6:
        return {}
    peer = p.get('contact')
    if peer:
        q = next((r for r in people if r['id']==peer and r['id']!=p['id']),None)
    else:
        q = next((r for r in people if r['id']!=p['id'] and r['town']==p['town']
                  and r['age']>=18),None)
    return _menu(w,p,q,domain)


def _menu(w,p,q,domain):
    s = _home_state(w)
    houses, offers = s.get('homes',{}),s.get('offers',{})
    pid = p['id']
    out = {}

    def add(key,description,target=None):
        out['h_'+key] = (description,target)

    local = q and q['town']==p['town'] and not q.get('died')
    other = str(q['id']) if q else ''
    label = f"#{other}" if q else ''
    adult = p['age']>=18
    offer = offers.get(str(pid))
    if offer and (domain==offer['domain'] or domain=='family'):
        sender = str(offer['sender'])
        add('accept', f"Accept {INVITES[offer['kind']]} from #{sender}",sender)
        add('decline', f"Reject {offer['kind']} from #{sender}",sender)
    if _extended(w):
        _extra_menu(w,p,q,domain,add)
    if not adult:
        return out
    if p.get('invited'):
        add('withdraw','Withdraw your invitation',str(p['invited']))

    def invite(*kinds):
        if not local or p.get('invited') or other in offers:
            return
        if _extended(w) and (_apart(p,q) or not _present(w,q['id'])):
            return
        for kind in kinds:
            if _eligible(p,q,kind,houses):
                add(kind, f"Offer {label} {INVITES[kind]}",other)

    if domain=='relationships' and local and q['age']>=18:
        invite('friend','best','visit_home','meal')
        add('apologize','Apologize to '+label,other)
        add('forgive','Forgive '+label,other)
        add('confide','Privately confide in '+label+' via speech',other)
        dimensions = FEELINGS + (() if _related(p,q) else ('romance',))
        add('feeling',f"Privately feel toward {label}. speech = one of "+'/'.join(dimensions),other)
        if other in p.get('_feelings',{}):
            add('rethink','Reconsider your feelings about '+label,other)
        if q['id'] in p.get('friends',[]):
            add('estrange','End friendship with '+label,other)
    if domain=='family':
        if not p.get('partner'):
            add('single','Reopen dating' if p.get('single') else 'Stay single')
        else:
            partner = str(p['partner'])
            if p['union_status']=='married':
                add('separate','Separate from #'+partner,partner)
            add('split',('End dating' if p['union_status']=='dating' else 'Divorce')+' #'+partner,partner)
        invite('date','marry','reconcile','adopt','reunion')
        if not p.get('children') and not p.get('adopted_children'):
            add('childless','Reconsider parenthood' if p.get('childless') else 'Remain childless')
        if q and not q.get('died'):
            add('will','Leave estate to '+label,other)
        if p.get('will'):
            add('intestate','Cancel will for #'+str(p['will']))
        deaths = w['life']['memorial']
        if deaths:
            departed = str(p.get('contact'))
            if departed not in deaths:
                departed = max(deaths,key=lambda k:(deaths[k],int(k)))
            add('mourn','Mourn #'+departed,departed)
            if w['tick']-deaths[departed]<=12:
                add('funeral','Hold funeral for #'+departed,departed)
            if w['stone']>=2:
                add('memorial','Carve memorial to #'+departed+' for 2 stone',departed)
    if domain=='recreation':
        invite('game','wager')
        add('invent','Describe a new game in speech')
        add('hobby','Practice hobby named in speech')
        if p['town']!='Orbit' and p['energy']>=5:
            add('hike','Hike in woods for 5 energy')
            if w.get('weather')!='Storm':
                add('swim','Swim at harbor for 5 energy')
                if w['stocks']['Harbor']:
                    add('angle','Catch and release fish for 5 energy')
    if domain=='homes':
        h = houses.get(p.get('house'))
        deed = p.get('titles',[None])[0] if p.get('titles') else None
        owned = houses.get(deed)
        if h:
            add('move_out','Leave private home for public lodging',p['house'])
            if p['food'] and h['food']+(h.get('sealed',0) if _extended(w) else 0)<20:
                add('store','Share 1 ration in home',p['house'])
            if h['food'] and p['food']<7:
                add('take','Take 1 shared ration',p['house'])
            if h['condition']<100 and w['wood']:
                add('repair','Repair home with 1 wood',p['house'])
            if len(h['features'])<6 and w['wood']>=2:
                add('furnish','Make furnishing or decoration in speech for 2 wood',p['house'])
            if str(pid) in h['rent'] and p['coins'] and h['owner'] and h['owner']!=pid:
                add('rent','Prepay 1 coin to extend 12 shifts',p['house'])
            invite('room','lease')
        elif p['town']!='Orbit':
            if min(w['wood'],w['stone'])>=4 and p['energy']>=10 and not owned:
                if sum(x['town']==p['town'] for x in houses.values())<w['lands'][p['town']]['capacity']:
                    add('build','Build private home on new plot for 4 wood, 4 stone, 10 energy')
            if owned and owned['town']==p['town'] and len(owned['occupants'])<4:
                add('move_in','Move into own home',deed)
            for k,lot in houses.items():
                if lot['town']!=p['town'] or lot['owner']==pid or lot['dispute']:
                    continue
                if not lot['owner'] and not owned:
                    add('claim','Claim abandoned plot '+k,k)
                    break
                if lot['price'] and lot['price']<=p['coins'] and not owned:
                    add('buy',f"Buy plot {k} for {lot['price']} coins. Occupants stay",k)
                    break
        if owned:
            if owned['dispute']:
                add('concede','Transfer disputed title to #'+str(owned['dispute']),deed)
                add('defend','Retain disputed title',deed)
            else:
                add('list','Cancel sale' if owned['price'] else 'List home for 6 coins',deed)
                add('abandon','Abandon deed. Occupants stay',deed)
            if len(p['titles'])>1:
                add('next_title','Manage next deed')
        if p.get('claimable'):
            k = p['claimable']
            if (k in houses and not houses[k]['dispute'] and houses[k]['owner']!=pid
                    and houses[k].get('transferred')==p.get('estate_tick')):
                add('contest','Contest inheritance of plot '+k,k)
        if w['wood'] and len(p.get('keepsakes',[]))<8 and len(s.get('items',{}))<8000:
            add('carve','Carve keepsake named in speech for 1 wood')
        if p.get('keepsakes'):
            if len(p['keepsakes'])>1:
                add('next_item','Choose next keepsake')
            if local and len(q.get('keepsakes',[]))<8:
                add('give_item','Give keepsake to '+label,other)
            add('cherish','Recall why this item matters in speech')
        if len(p.get('keepsakes',[]))<8:
            for k,item in s.get('items',{}).items():
                if not item['owner'] and item['town']==p['town']:
                    add('collect','Collect unclaimed '+item['name'],k)
                    break
    return dict(list(out.items())[:16])


def _remember(s,p,q,tick,detail,messages,links=None):
    """Record public history. Private speech and opinions never enter these rows."""
    target = q['id'] if q else None
    row = dict(actor=p['id'],target=target,detail=detail)
    s['stories'].append(dict(row,tick=tick))
    del s['stories'][:-48]
    if q:
        messages[target].append(detail)
        if links is not None:
            links.append(row)
    return detail


def _leave(h,p):
    h['occupants'].remove(p['id'])
    h['rent'].pop(str(p['id']),None)
    p.pop('house',None)


def _enter(k,h,p):
    h['occupants'].append(p['id'])
    p['house'] = k


def _transfer(h,k,owner,buyer,tick):
    if owner:
        owner['titles'].remove(k)
    h.update(owner=buyer['id'] if buyer else None,price=None,dispute=None,transferred=tick)
    if buyer:
        buyer.setdefault('titles',[]).append(k)
        h['rent'].pop(str(buyer['id']),None)
    else:
        h['rent'].clear()


def _give(s,k,owner,recipient,tick):
    item = s['items'][k]
    owner['keepsakes'].remove(k)
    item.update(owner=recipient['id'] if recipient else None,
                town=(recipient or owner)['town'])
    item['history'].append([tick,item['owner']])
    del item['history'][:-8]
    if recipient:
        recipient.setdefault('keepsakes',[]).append(k)


def _end_pair(p,q):
    for a,b in ((p,q),(q,p)):
        if a.get('partner')==b['id']:
            a.pop('partner')
            a.pop('union_status',None)


def _feel(p,q,key):
    feelings = p.setdefault('_feelings',{})
    peer = str(q['id'])
    if peer not in feelings and len(feelings)>=24:
        del feelings[next(iter(feelings))]
    record = feelings.setdefault(peer,{})
    record[key] = min(10,record.get(key,0)+1)


def act(w,by_id,p,action,target,decision,messages,events,links):
    s = _register(w)
    homes, offers = s['homes'],s['offers']
    pid, tick = p['id'],w['tick']+1
    key, a = str(pid),action[2:]
    text = decision.get('speech','').strip()[:110]
    q = by_id.get(int(target)) if target and target.isdecimal() else None
    stale = 'Blocked: circumstances changed. Nothing spent.'
    # Revalidate the original binding against resources and prior actions. Never
    # redirect a purchase, reply or gift to a different resident or plot.
    domain = next((d for d in DOMAINS if _menu(w,p,q,d).get(action,())[1:]==(target,)),None)
    if not domain:
        return stale
    if a in ('invent','hobby','furnish','carve','cherish','confide') and not text:
        return 'Blocked: no text supplied.'
    if _extended(w) and a in EXTRA:
        return _extra_act(w,s,by_id,p,a,target,text,messages,events,links)
    if a in INVITES:
        if a=='game':
            text = p.get('game',{}).get('rules','Friendly contest')
        offers[target] = dict(sender=pid,kind=a,until=tick+8,domain=domain,
                              home=p.get('house'),rules=text if a=='game' else '')
        p['invited'] = q['id']
        detail = f"#{pid} offered #{target} {INVITES[a]}. Reply in family by T{tick+8}."
        if a=='game':
            detail += ' '+text
        return _remember(s,p,q,tick,detail,messages,links)
    if a in ('accept','decline','withdraw'):
        recipient = target if a=='withdraw' else key
        offer = offers.get(recipient)
        if not offer or not q:
            return stale
        if a=='accept':
            offer['accepted'] = tick
            return f"Consented to {offer['kind']} with #{target}, pending settlement."
        del offers[recipient]
        (p if a=='withdraw' else q).pop('invited',None)
        return _remember(s,p,q,tick,f"#{pid} chose to {a} {offer['kind']} with #{target}.",messages,links)
    if a=='feeling':
        dim = text.lower().strip(' .')
        if dim not in FEELINGS and not (dim=='romance' and not _related(p,q)):
            return 'Blocked: unknown feeling.'
        _feel(p,q,dim)
        return 'Reflected on a personal feeling.'
    if a=='rethink':
        del p['_feelings'][target]
        return 'Reconsidered personal feelings.'
    if a=='confide':
        private = q.setdefault('_confidences',[])
        private.append({'from':pid,'tick':tick,'text':text})
        del private[:-4]
        return _remember(s,p,q,tick,f"#{pid} confided privately in #{target}.",messages,links)
    if a in ('forgive','apologize','estrange'):
        if a=='forgive':
            p.get('_feelings',{}).get(target,{}).pop('resentment',None)
        if a=='estrange':
            for r,i in ((p,q['id']),(q,pid)):
                for field in ('friends','best'):
                    if i in r.get(field,[]):
                        r[field].remove(i)
        note = {'forgive':'forgave','apologize':'apologized to','estrange':'ended friendship with'}[a]
        return _remember(s,p,q,tick,f"#{pid} {note} #{target}. {text}",messages,links)
    if a in ('single','childless'):
        p[a] = not p.get(a)
        return f"Personal choice {a}: {p[a]}."
    if a in ('split','separate'):
        if p.get('partner')!=int(target) or not q:
            return stale
        if a=='split':
            _end_pair(p,q)
            note = 'ended relationship with'
        else:
            p['union_status'] = q['union_status'] = 'separated'
            note = 'separated from'
        return _remember(s,p,q,tick,f"#{pid} {note} #{target}.",messages,links)
    if a=='will':
        p['will'] = q['id']
        return f"Named #{target} heir."
    if a=='intestate':
        p.pop('will',None)
        return 'Cancelled the will.'
    if a in ('mourn','funeral','memorial'):
        if a=='memorial':
            w['stone'] -= 2
            p['memorial_to'] = dict(person=int(target),tick=tick,town=p['town'],inscription=text)
        note = {'mourn':'mourned','funeral':'held a funeral for','memorial':'carved a memorial to'}[a]
        detail = f"#{pid} {note} #{target}. {text}"
        if a!='mourn':
            events.append(detail)
        return _remember(s,p,None,tick,detail,messages)
    if a in ('invent','hobby','hike','swim','angle'):
        if a=='invent':
            p['game'] = dict(tick=tick,rules=text)
        elif a=='hobby':
            p['hobby'] = text
        else:
            p['energy'] -= 5
            p['place'] = 'Woodlands' if a=='hike' else 'Harbor'
        leisure = p.setdefault('leisure',{})
        leisure[a] = leisure.get(a,0)+1
        return _remember(s,p,None,tick,f"#{pid} leisure: {a}. {text}",messages)
    if a=='build':
        lot = f"P{pid}-{tick}"
        w['wood'] -= 4
        w['stone'] -= 4
        p['energy'] -= 10
        homes[lot] = dict(plot=lot,town=p['town'],owner=pid,occupants=[],created=tick,
                          condition=100,features=[],rent={},price=None,food=0,dispute=None)
        _enter(lot,homes[lot],p)
        p.setdefault('titles',[]).append(lot)
        return _remember(s,p,None,tick,f"#{pid} built a home on {lot}.",messages)
    if a in ('next_title','next_item'):
        items = p['titles' if a=='next_title' else 'keepsakes']
        items.append(items.pop(0))
        return f"Now managing {items[0]}."
    if a=='carve':
        k = f"K{pid}-{tick}"
        w['wood'] -= 1
        s['items'][k] = dict(name=text[:45],created=tick,creator=pid,owner=pid,
                             town=p['town'],history=[[tick,pid]])
        p.setdefault('keepsakes',[]).append(k)
        return f"Carved {text[:45]} ({k})."
    if a=='collect':
        item = s['items'][target]
        item['owner'] = pid
        item['history'].append([tick,pid])
        del item['history'][:-8]
        p.setdefault('keepsakes',[]).append(target)
        return f"Collected {item['name']} ({target})."
    if a in ('give_item','cherish'):
        k = p['keepsakes'][0]
        if a=='cherish':
            s['items'][k]['meaning'] = dict(by=pid,text=text,tick=tick)
            return f"Cherished {k}. {text}"
        _give(s,k,p,q,tick)
        return _remember(s,p,q,tick,f"#{pid} gave {k} to #{target}.",messages,links)
    h = homes[target]
    owner = by_id.get(h['owner'])
    if a=='move_out':
        _leave(h,p)
    elif a=='move_in':
        _enter(target,h,p)
    elif a in ('store','take'):
        amount = 1 if a=='store' else -1
        p['food'] -= amount
        h['food'] += amount
    elif a=='repair':
        w['wood'] -= 1
        h['condition'] = min(100,h['condition']+25)
    elif a=='furnish':
        w['wood'] -= 2
        h['features'].append(dict(name=text[:45],maker=pid,tick=tick))
    elif a=='rent':
        p['coins'] -= 1
        owner['coins'] += 1
        h['rent'][key] += 12
        messages[owner['id']].append(f"#{pid} prepaid one coin on {target}.")
    elif a=='list':
        h['price'] = None if h['price'] else 6
    elif a in ('claim','buy'):
        if a=='buy':
            p['coins'] -= h['price']
            owner['coins'] += h['price']
            messages[owner['id']].append(f"#{pid} bought {target} for {h['price']} coins.")
        _transfer(h,target,owner,p,tick)
    elif a=='abandon':
        _transfer(h,target,p,None,tick)
    elif a=='contest':
        if p.get('estate_tick')!=h.get('transferred') or not owner:
            return stale
        h.update(price=None,dispute=pid)
        del p['claimable']
        messages[owner['id']].append(f"#{pid} contests your inheritance of {target}.")
    elif a=='concede':
        claimant = by_id[h['dispute']]
        _transfer(h,target,p,claimant,tick)
        messages[claimant['id']].append(f"#{pid} conceded title to {target}.")
    elif a=='defend':
        messages[h['dispute']].append(f"#{pid} retained title to {target}.")
        h['dispute'] = None
    else:
        raise ValueError(action)
    return _remember(s,p,None,tick,f"#{pid} property action {a} at {target}.",messages)


def _resolve_offer(w,s,p,q,offer,messages):
    a = offer['kind']
    tick = w['tick']
    if (_extended(w) and (_apart(p,q) or not _present(w,p['id']) or not _present(w,q['id'])) or
            not _eligible(p,q,a,s['homes']) or
            (a in ('room','lease') and p.get('house')!=offer['home'])):
        for r in (p,q):
            messages[r['id']].append(f"Blocked: {a} conditions changed.")
        return
    detail = f"#{p['id']} and #{q['id']} agreed to {INVITES[a]}."
    for person,other in ((p,q),(q,p)):
        _feel(person,other,'familiarity')
        if a in ('friend','best'):
            person.setdefault('friends' if a=='friend' else 'best',[]).append(other['id'])
        if a in ROMANCE:
            person.update(partner=other['id'],union_status='dating' if a=='date' else 'married')
    if a=='adopt':
        p.setdefault('adopted_children',[]).append(q['id'])
        q['adoptive_parent'] = p['id']
    elif a=='meal':
        p['food'] -= 1
        q['food'] += 1
    elif a in ('room','lease'):
        h = s['homes'][p['house']]
        _enter(p['house'],h,q)
        if a=='lease':
            q['coins'] -= 1
            p['coins'] += 1
            h['rent'][str(q['id'])] = tick+12
    elif a in ('wager','game'):
        winner,loser = random.Random(tick*1000003+p['id']*1009+q['id']).sample([p,q],2)
        if a=='wager':
            winner['coins'] += 1
            loser['coins'] -= 1
        else:
            detail += ' '+offer['rules']
        detail += f" #{winner['id']} won."
    elif a in ('reunion','visit_home'):
        q['place'] = p['place']
    _remember(s,p,q,tick,detail,messages)
    messages[p['id']].append(detail)


def finish(w,people,messages,events):
    s = _register(w)
    t = w['tick']
    living = {p['id']:p for p in people if not p.get('died')}
    for p in people:
        if p.get('born')==t and p.get('parent') in living:
            parent = living[p['parent']]
            p['ancestors'] = [v for v in [parent.get('parent'),parent.get('adoptive_parent'),
                                          *parent.get('ancestors',[])] if v is not None][:8]
        if not p.get('died'):
            for k in p.get('keepsakes',[]):
                s['items'][k]['town'] = p['town']
            continue
        pid = p['id']
        partner = living.get(p.get('partner'))
        if partner:
            partner.pop('partner',None)
            partner.pop('union_status',None)
            messages[partner['id']].append(f"Partner #{pid} died.")
        for i in p.get('friends',[]):
            if i in living:
                for key in ('friends','best'):
                    if pid in living[i].get(key,[]):
                        living[i][key].remove(pid)
        heir = living.get(heir_id(p,living))
        for k in list(p.get('titles',[])):
            _transfer(s['homes'][k],k,p,heir,t)
            detail = f"Plot {k} of #{pid} "+(f"passed to #{heir['id']}." if heir else 'became unclaimed.')
            events.append(detail)
            if heir:
                messages[heir['id']].append(detail)
                for child in p.get('children',[]) + p.get('adopted_children',[]):
                    if child in living and child!=heir['id']:
                        living[child].update(claimable=k,estate_tick=t)
                        messages[child].append(detail+' You can contest the title.')
        for k in list(p.get('keepsakes',[])):
            _give(s,k,p,heir,t)
            if heir:
                messages[heir['id']].append(f"Inherited {k} from #{pid}.")
    for lot,h in s['homes'].items():
        if h['dispute'] not in living:
            h['dispute'] = None
        if t>h['created'] and (t-h['created'])%28==0:
            h['condition'] = max(0,h['condition']-10)
        for i in list(h['occupants']):
            p = living.get(i)
            if not p:
                h['occupants'].remove(i)
                h['rent'].pop(str(i),None)
            elif h['town']!=p['town'] or h['rent'].get(str(i),t+1)<=t:
                _leave(h,p)
                messages[i].append('Left private quarters. Public lodging available.')
    for key,o in list(s['offers'].items()):
        p = living.get(o['sender'])
        q = living.get(int(key))
        if p and q and 'accepted' in o:
            _resolve_offer(w,s,p,q,o,messages)
        elif p and q and o['until']>t:
            continue
        if p:
            p.pop('invited',None)
        del s['offers'][key]
    if _extended(w):
        _finish_extra(w,s,people,living,messages,events)


# The V4 paths are excluded from earlier menus, state and effects during replay.
EXTRA = {'independent','lodging','housing_request','cancel_request','locker','retrieve',
         'kin_invite','kin_join','kin_decline','kin_support','distance','resume','challenge',
         'vacation','return_work','outing','cup','red','blue','score','watch','practice'}


def _apart(p,q):
    return p['id'] in q.get('_distance',[]) or q['id'] in p.get('_distance',[])


def _present(w,pid):
    return str(pid) not in w['agency'].get('transit',{}).get('passengers',{})


def _extras_context(w,p,domain):
    s = _home_state(w)
    parts = []
    if p.get('unsheltered'):
        parts.append('Unsheltered: bad weather costs 3 energy. Public lodging available in homes.')
    if domain=='homes':
        if p.get('_vault'):
            parts.append(f"Private locker: {p['_vault']['food']} food at {p['_vault']['plot']}.")
        requests = s.get('requests',{})
        applicant = next((i for i,t in requests.items() if t==p['town'] and int(i)!=p['id']),None)
        if applicant:
            parts.append(f"#{applicant} seeks a room here. Set contact to offer.")
    if domain=='family' and p.get('kin_circle'):
        gathering = s.get('circles',{}).get(p['kin_circle'])
        if gathering:
            parts.append(f"Family gathering by #{gathering['host']} until T{gathering['end']}.")
    if domain=='recreation':
        meet = s.get('meets',{}).get(p['town'])
        if meet:
            parts.append(f"{meet['name']!r} to T{meet['end']}. Red {meet['red']}, blue {meet['blue']}.")
        if p.get('vacation'):
            parts.append(f"Vacation until T{p['vacation']}. Your shifts remain your choice.")
    return parts


def _extra_menu(w,p,q,domain,add):
    pid,key,town = p['id'],str(p['id']),p['town']
    s = _home_state(w)
    if domain=='family' and p.get('kin_circle'):
        cid = p['kin_circle']
        circle = s.get('circles',{}).get(cid)
        if circle and circle['town']==town:
            add('kin_join',f"Attend family gathering by #{circle['host']}",cid)
            add('kin_decline','Decline family invitation',cid)
    if p['age']<18:
        return
    if domain=='family':
        if not p.get('kin_host') and not p.get('kin_circle') and len(_family(p))>1:
            add('kin_invite','Invite local extended family for 8 shifts')
        if (q and _related(p,q) and q['town']==town and _present(w,q['id'])
                and p['food']>0 and q['food']<7):
            add('kin_support',f"Give relative #{q['id']} one ration",str(q['id']))
    if domain=='relationships' and q and q['age']>=18 and q['town']==town:
        if q['id'] in p.get('_distance',[]):
            add('resume',f"Allow invitations again from #{q['id']}",str(q['id']))
        else:
            add('distance',f"Decline further invitations from #{q['id']}",str(q['id']))
        if q['id'] not in p.get('_distance',[]) and pid not in q.get('_distance',[]):
            add('challenge',f"Declare rivalry toward #{q['id']}. Explain in speech",str(q['id']))
    if domain=='homes':
        if not p.get('house'):
            if p.get('unsheltered'):
                add('lodging','Return to public accommodation')
            elif town!='Orbit':
                add('independent','Live without shelter. Bad weather costs 3 energy')
            if p.get('housing_request'):
                add('cancel_request','Cancel request for a room')
            elif town!='Orbit':
                add('housing_request','Seek a local room for 12 shifts')
        vault = p.get('_vault')
        h = s.get('homes',{}).get(p.get('house'))
        if (h and p['food'] and h['food']+h.get('sealed',0)<20
                and (not vault or (vault['plot']==p['house'] and vault['food']<7))):
            add('locker','Lock away 1 personal ration at home',p['house'])
        if vault and p['food']<7 and s['homes'][vault['plot']]['town']==town:
            add('retrieve','Retrieve 1 personal ration from locker',vault['plot'])
    if domain=='recreation':
        if p.get('vacation'):
            add('return_work','End holiday early')
            if p['food']:
                add('outing','Spend 1 ration on holiday outing')
        else:
            add('vacation','Take holiday for up to 8 shifts. Work remains optional')
        if town=='Orbit':
            return
        meet = s.get('meets',{}).get(town)
        if not meet:
            add('cup','Organize an 8-shift team sports cup. Name in speech')
        elif key in meet['teams']:
            if p['energy']>=5:
                add('score','Play a round for '+meet['teams'][key]+', costs 5 energy',meet['id'])
        else:
            if len(meet['teams'])<40:
                for side in ('red','blue'):
                    add(side,'Join '+side+' team at '+meet['name'],meet['id'])
            if pid not in meet['audience'] and len(meet['audience'])<80:
                add('watch','Watch '+meet['name'],meet['id'])
        if p['energy']>=5:
            add('practice','Practice sports for 5 energy, improve skill',None)


def _extra_act(w,s,db,p,a,target,text,messages,events,links):
    pid,town,t = p['id'],p['town'],w['tick']+1
    key = str(pid)
    q = db.get(int(target)) if target and target.isdecimal() else None
    if a in ('lodging','independent'):
        if a=='lodging':
            del p['unsheltered']
            return 'Returned to public lodging.'
        p['unsheltered'] = t
        return 'Chose to live independently without shelter. Public lodging remains available.'
    if a=='housing_request':
        p['housing_request'] = t+12
        s.setdefault('requests',{})[key] = town
        return f"Posted request for housing in {town} through T{t+12}."
    if a=='cancel_request':
        p.pop('housing_request')
        s['requests'].pop(key,None)
        return 'Withdrew housing request.'
    if a in ('locker','retrieve'):
        h = s['homes'][target]
        n = 1 if a=='locker' else -1
        vault = p.setdefault('_vault',dict(plot=target,food=0))
        vault['food'] += n
        h['sealed'] = h.get('sealed',0)+n
        p['food'] -= n
        if not vault['food']:
            del p['_vault']
        return 'Stored 1 ration privately.' if n>0 else 'Retrieved 1 private ration.'
    if a=='kin_invite':
        relatives = [r for r in db.values() if r['id']!=pid and _related(p,r) and not _apart(p,r) and
                     r['town']==town and r['age']>=6 and not r.get('kin_circle') and
                     not r.get('kin_host') and _present(w,r['id'])][:48]
        if not relatives:
            return 'Blocked: no eligible local relatives.'
        cid = f"F{pid}-{t}"
        p['kin_host'] = cid
        s.setdefault('circles',{})[cid] = dict(host=pid,town=town,end=t+8,attendance=[pid])
        for r in relatives:
            r['kin_circle'] = cid
            messages[r['id']].append(f"Family invitation from #{pid}. Reply in family by T{t+8}.")
        return f"Invited {len(relatives)} relatives to a reunion."
    if a in ('kin_join','kin_decline'):
        circle = s['circles'][target]
        host = db.get(circle['host'])
        del p['kin_circle']
        if a=='kin_decline':
            return 'Declined family gathering.'
        if not host or host['town']!=town or not _present(w,host['id']):
            return 'Blocked: host absent.'
        circle['attendance'].append(pid)
        _feel(p,host,'familiarity')
        _feel(host,p,'familiarity')
        p['place'] = host['place']
        return _remember(s,p,host,t,f"#{pid} joined #{host['id']}'s family reunion.",messages,links)
    if a=='kin_support':
        p['food'] -= 1
        q['food'] += 1
        return _remember(s,p,q,t,f"#{pid} sent 1 ration to relative #{target}.",messages,links)
    if a=='distance':
        p.setdefault('_distance',[]).append(q['id'])
        return 'Set a personal invitation boundary.'
    if a=='resume':
        p['_distance'].remove(q['id'])
        return 'Lifted an invitation boundary.'
    if a=='challenge':
        _feel(p,q,'rivalry')
        return _remember(s,p,q,t,f"#{pid} declared rivalry toward #{target}. {text}",messages,links)
    if a=='vacation':
        p['vacation'] = t+8
        return f"Started holiday through T{t+8}."
    if a=='return_work':
        del p['vacation']
        return 'Ended holiday.'
    if a=='outing':
        p['food'] -= 1
        p['energy'] = min(100,p['energy']+10)
        p['place'] = 'Commons'
        return _remember(s,p,None,t,f"#{pid} took a holiday outing in {town}. {text}",messages)
    if a=='practice':
        p['energy'] -= 5
        p['sport'] = p.get('sport',0)+1
        return f"Practiced sport. {p['sport']} practice shifts."
    if a=='cup':
        if not text:
            return 'Blocked: a name is required.'
        s.setdefault('meets',{})[town] = dict(id=f"S{pid}-{t}",town=town,host=pid,
                   kind='sport',name=text[:40],end=t+8,teams={},audience=[],red=0,blue=0,rounds=0)
        events.append(f"#{pid} organized {text[:40]} in {town}, open to T{t+8}.")
        return events[-1]
    m = s['meets'][town]
    if a in ('red','blue'):
        m['teams'][key] = a
        detail = f"#{pid} joined {a} team at {m['name']}."
    elif a=='watch':
        m['audience'].append(pid)
        detail = f"#{pid} watched {m['name']}: red {m['red']}, blue {m['blue']}."
    elif a=='score':
        p['energy'] -= 5
        side = m['teams'][key]
        points = random.Random(f"{target}-{pid}-{t}").randrange(4)+min(2,p.get('sport',0)//3)
        m[side] += points
        m['rounds'] += 1
        detail = f"#{pid} scored {points} for {side} at {m['name']}."
    else:
        raise ValueError(a)
    return _remember(s,p,None,t,detail,messages)


def _finish_extra(w,s,people,living,messages,events):
    t = w['tick']
    for town,m in list(s.get('meets',{}).items()):
        if m['end']>t:
            continue
        outcome = 'no contest'
        if m['rounds'] and set(m['teams'].values())=={'red','blue'}:
            outcome = 'tie' if m['red']==m['blue'] else max(('red','blue'),key=m.get)
        result = f"{m['name']} in {town}: red {m['red']}, blue {m['blue']}. Result: {outcome}."
        events.append(result)
        for i in {int(i) for i in m['teams']}|set(m['audience'])|{m['host']}:
            if i in living:
                messages[i].append(result)
        results = s.setdefault('results',[])
        results.append(dict(m,outcome=outcome))
        del results[:-16]
        del s['meets'][town]
    for k,c in list(s.get('circles',{}).items()):
        host = living.get(c['host'])
        if c['end']<=t or not host or host['town']!=c['town']:
            del s['circles'][k]
    for p in people:
        pid = p['id']
        if p.get('vacation',t+1)<=t:
            del p['vacation']
        for name in ('kin_circle','kin_host'):
            if name in p and p[name] not in s.get('circles',{}):
                del p[name]
        if p.get('housing_request') and (p.get('house') or pid not in living or
                p['housing_request']<=t or s['requests'].get(str(pid))!=p['town']):
            s['requests'].pop(str(pid),None)
            del p['housing_request']
        if p.get('unsheltered') and (p.get('house') or p['town']=='Orbit'):
            del p['unsheltered']
        if pid not in living and p.get('_vault'):
            locker = p.pop('_vault')
            home = s['homes'][locker['plot']]
            home['sealed'] -= locker['food']
            heir = living.get(heir_id(p,living))
            give = min(locker['food'],max(0,7-heir['food'])) if heir else 0
            if give:
                heir['food'] += give
                messages[heir['id']].append(f"Inherited {give} locker rations from #{pid}.")
            home['food'] += locker['food']-give
        if (p.get('unsheltered') and pid in living and _present(w,pid)
                and w['weather'] in ('Rain','Storm','Snow')):
            loss = min(3,p['energy'])
            p['energy'] -= loss
            messages[pid].append(f"Unsheltered in {w['weather']}. Lost {loss} energy.")
