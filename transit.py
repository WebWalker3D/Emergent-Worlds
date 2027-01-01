"""Resident-authorized passenger journeys. Geography follows web/atlas.js pins.

A ticket covers one leg, never an automatic job or return journey. Residence,
housing and town citizenship remain unchanged. Only a visitor can take a job
at the destination, using the same production ledger as a local applicant.
"""
from math import isqrt

import commerce
import council
import districts
import frontier
import households
import naming

DOMAINS = ('travel',)
PINS = dict(zip(frontier.LANDS, ((48,43),(30,69),(17,31),(65,17),(86,39),(35,13),(67,68))))
WATER = {'River','Coast','Volcano'}
SEATS = {'train':8,'wagon':3,'ferry':5}
BLOCKED = 'Blocked: route, seats, supplies or price changed. Nothing spent.'


def _state(w):
    return w.get('agency',{}).get('transit',{})


def _manifest(w):
    return _state(w).get('passengers',{})


def _distance(a,b):
    x,y = PINS[a]
    u,v = PINS[b]
    return 2 + isqrt((x-u)**2+(y-v)**2)//20


def _port(s,town):
    return s.get('ports',{}).get(town,{}).get('condition',0)>0


def _service(w,s,a,b):
    """Bind the network and service owner, including shutdowns and timetable."""
    towns = w['community']['towns']
    mode,_,duration = districts.network(w,towns[a],towns[b])
    line = s.get('lines',{}).get(council.pair(a,b))
    if line and not line['condition']:
        line = None
    if mode!='train' and _port(s,a) and _port(s,b):
        mode,duration = 'ferry',2
    elif mode=='porter' and line:
        mode,duration = 'wagon',3
    if mode=='porter':
        return None
    if w['weather']=='Storm':
        if mode=='ferry':
            return None
        if mode=='wagon':
            duration += 1
    if mode=='wagon' and _distance(a,b)>=5:
        duration += 1
    # Rail and water departures every other shift. Wagons leave each shift.
    if mode!='wagon' and (w['tick']+1)%2:
        return None
    fare = line['fare'] if line else (2 if mode=='train' else 1)
    return mode,duration,fare,line['owner'] if line else None


def _walking(w,a,b):
    return 'walk',_distance(a,b)+int(w['weather'] in ('Storm','Snow')),0,None


def _ticket(dest,offer):
    mode,delay,fare,owner = offer
    return f'{dest}:{mode}:{delay}:{fare}:{owner}'


def restrict(w,p,out):
    """Apply to all pages after menu construction, including the general page."""
    manifest = _manifest(w)
    if not manifest:
        return out
    leg = manifest.get(str(p['id']))
    if not leg:
        # Physical contacts at home cannot target an absent resident.
        def present(a,target):
            if a=='seek':
                target = target[0]
            return a not in ('talk','seek','trade','share','steal','pickpocket','call','h_accept','h_give_item','h_meal','h_game','h_wager','h_visit_home','h_room','h_lease','x_treat') or str(target) not in manifest
        return {k:v for k,v in out.items() if present(k,v[1])}
    keep = {'rest'}
    if leg['status']=='visiting':
        keep.update(('forage','fish','harvest'))
    return {k:v for k,v in out.items() if k in keep or k.startswith(('t_','note_','self_','drop_','done_'))}


def context(w,p,domain):
    leg = _manifest(w).get(str(p['id']))
    if leg:
        if leg['status']=='aboard':
            return f"On {leg['mode']} to {leg['dest']} until T{leg['arrival']}. Rest or reflect en route."
        return f"Visiting {leg['dest']}, home {p['town']}. Local work competes with residents. Return voluntarily."
    return 'One-way trips. Choose local work or tourism after arrival. Rail and ferry leave even shifts. Walking costs 10 energy.'


def options(w,people,p,domain):
    if domain!='travel' or p['age']<18 or p['town'] not in PINS:
        return {}
    s = _state(w)
    leg = _manifest(w).get(str(p['id']))
    if leg and leg['status']=='aboard':
        return {'t_view':('Observe the route, describe it in speech',None)}
    a = leg['dest'] if leg else p['town']
    towns = w['community']['towns']
    out = {}
    for i,b in enumerate(PINS):
        if b==a or b not in towns or (leg and b!=p['town']):
            continue
        if p['energy']>=10:
            walk = _walking(w,a,b)
            out[f't_walk_{i}'] = (f"Walk to {b}, {walk[1]} shifts",_ticket(b,walk))
        ticket = _service(w,s,a,b)
        if ticket and ticket[2]<=p['coins']:
            mode,delay,fare,_ = ticket
            out[f't_ride_{i}'] = (f"{mode} to {b}, {delay} shifts, {fare} coins",_ticket(b,ticket))
    if leg:
        site = w['lands'][a]
        if p['energy']>=15 and not frontier.production_block(w,a)[0]:
            out['t_work'] = (f"Try local job: public {site['resource']}, 15 energy",a)
        out['t_tour'] = ('Visit local landmarks; impressions in speech',a)
        if council.trading(w['community'],a,p['town']):
            for oid,o in w['community']['orders'].items():
                if o['town']!=a or o['owner']==p['id']:
                    continue
                if o['kind']=='ask' and p['coins']>=o['price'] and p['food']<=5:
                    out['t_market'] = (f"Buy 2 food for {o['price']} from #{o['owner']}",oid)
                    break
                if o['kind']=='bid' and p['food']>=3:
                    out['t_market'] = (f"Sell 2 food for {o['price']} to #{o['owner']}",oid)
                    break
        return out
    if w['lands'][a]['biome'] in WATER:
        if a not in s.get('ports',{}) and min(w['wood'],w['stone'])>=4 and p['energy']>=12:
            out['t_port'] = ('Build public landing for 4 wood, 4 stone, 12 energy',a)
        elif a in s.get('ports',{}) and s['ports'][a]['condition']<75 and w['wood']:
            out['t_dock'] = ('Repair port for 1 timber',a)
        if _port(s,a) and w['weather']!='Storm' and p['energy']>=12:
            for b in towns:
                if b==a or not _port(s,b) or not council.trading(w['community'],a,b):
                    continue
                for item,n in towns[a]['stock'].items():
                    if n and frontier.local_room(w,b,item):
                        out['t_ship'] = (f"Ship up to 20 local {item} to {b}, 12 energy",b+':'+item)
                        break
                if 't_ship' in out:
                    break
    own = next(((k,v) for k,v in s.get('lines',{}).items() if v['owner']==p['id']),None)
    if own:
        k,line = own
        out['t_close'] = ('Close passenger line',k)
        if line['condition']<75 and w['wood']:
            out['t_repair'] = ('Maintain line for 1 timber',k)
        else:
            out['t_price'] = ('Set future ticket fare, speech: 1–5',k)
    elif p['coins']>=2 and w['wood']>=2 and len(towns)>1:
        out['t_open'] = ('Open passenger line for 2 coins and 2 timber. Speech: destination town',a)
    return out


def _book(w,s,by_id,p,target,messages,links):
    key = str(p['id'])
    legs = s['passengers']
    prior = legs.get(key)
    a = prior['dest'] if prior else p['town']
    b,mode = target.split(':')[:2]
    if (b not in w['community']['towns'] or b==a or
            (prior and (prior['status']!='visiting' or b!=p['town']))):
        return BLOCKED
    offer = _walking(w,a,b) if mode=='walk' else _service(w,s,a,b)
    if not offer or _ticket(b,offer)!=target:
        return BLOCKED
    mode,delay,fare,owner = offer
    tick = w['tick']+1
    energy = 10 if mode=='walk' else 0
    if p['energy']<energy or p['coins']<fare:
        return BLOCKED
    route = council.pair(a,b)
    if fare:
        key_seats = f'{route}:{mode}:{a}'
        counts = s.setdefault('seats',{})
        if counts.get(key_seats,0)>=SEATS[mode]:
            return BLOCKED
        counts[key_seats] = counts.get(key_seats,0)+1
        p['coins'] -= fare
        if owner:
            by_id[owner]['coins'] += fare
            line = s['lines'][route]
            line['rides'] += 1
            line['condition'] -= 1
            if owner!=p['id']:
                detail = f"#{p['id']} paid #{owner} {fare} coins for {a} to {b}."
                messages[owner].append(detail)
                links.append(dict(actor=p['id'],target=owner,detail=detail))
        else:
            w['community']['councils'][a]['funds'] += fare
    p['energy'] -= energy
    legs[key] = dict(pid=p['id'],home=p['town'],origin=a,dest=b,start=tick,arrival=tick+delay,
                     mode=mode,fare=fare,owner=owner,status='aboard')
    return f"Departed {a} for {b} by {mode}. Spent {energy} energy and {fare} coins. Arrival T{tick+delay}."


def act(w,by_id,p,action,target,decision,messages,events,links):
    s = w['agency'].setdefault('transit',dict(passengers={},lines={},ports={},recent=[]))
    leg = s['passengers'].get(str(p['id']))
    tick,home = w['tick']+1,p['town']
    text = ' '.join(decision.get('speech','').split())[:90]
    if action.startswith(('t_walk_','t_ride_')):
        return _book(w,s,by_id,p,target,messages,links)
    if action=='t_view' and leg and leg['status']=='aboard':
        return f"Observed route to {leg['dest']}. {text}"
    if leg:
        a = leg['dest']
        if leg['status']!='visiting':
            return BLOCKED
        if action=='t_tour':
            p['place'] = 'Commons'
            return f"Explored {a}, {w['lands'][a]['biome']}. {text}"
        if action=='t_work' and p['energy']>=15:
            job = w['employment'].setdefault(a,frontier.job_counts())
            job['applications'] += 1
            blocked,detail = frontier.production_block(w,a)
            job[blocked or 'filled'] += 1
            if blocked:
                return 'Blocked: '+detail
            return frontier.act(w,by_id.values(),p,'tend',a,events)
        if action=='t_market' and council.trading(w['community'],a,home):
            order = w['community']['orders'].get(target)
            if not order or order['town']!=a or order['kind'] not in ('ask','bid'):
                return BLOCKED
            detail = commerce.act(w,by_id,p,'take_order',target,'',messages,events,links)
            return detail if target not in w['community']['orders'] else 'Blocked: '+detail
        return BLOCKED
    if action=='t_open':
        dest = next((b for b in w['community']['towns'] if naming.display(w,b).casefold()==text.casefold() and b!=home),None)
        if not dest or p['coins']<2 or w['wood']<2 or council.pair(home,dest) in s['lines']:
            return BLOCKED
        p['coins'] -= 2
        w['community']['councils'][home]['funds'] += 2
        w['wood'] -= 2
        s['lines'][council.pair(home,dest)] = dict(origin=home,dest=dest,owner=p['id'],fare=1,
                                                   condition=100,since=tick,rides=0)
        return f'Opened passenger line {home} to {dest}.'
    if action in ('t_close','t_repair','t_price'):
        line = s['lines'].get(target)
        if not line or line['owner']!=p['id']:
            return BLOCKED
        if action=='t_close':
            del s['lines'][target]
            return f'Closed {target}.'
        if action=='t_price' and text in ('1','2','3','4','5'):
            line['fare'] = int(text)
            return f'Set ticket fare to {text} coins.'
        if action=='t_repair' and w['wood']:
            w['wood'] -= 1
            line['condition'] = 100
            return f'Maintained {target}.'
        return BLOCKED
    if action=='t_ship':
        b,item = target.split(':')
        c = w['community']
        stock = c['towns'][home]['stock']
        n = min(20,stock[item],frontier.local_room(w,b,item))
        if (n<=0 or p['energy']<12 or not council.trading(c,home,b)
                or not _port(s,home) or not _port(s,b) or w['weather']=='Storm'):
            return BLOCKED
        stock[item] -= n
        p['energy'] -= 12
        c['freight'].append(dict(origin=home,dest=b,item=item,amount=n,mode='ferry',
                                 carrier=p['id'],start=tick,arrival=tick+2))
        return f'Shipped {n} {item} to {b}. Arrival T{tick+2}.'
    if action=='t_port' and home not in s['ports'] and min(w['wood'],w['stone'])>=4 and p['energy']>=12:
        w['wood'] -= 4
        w['stone'] -= 4
        p['energy'] -= 12
        s['ports'][home] = dict(owner=None,builder=p['id'],since=tick,condition=100)
        return f'Built a public port in {home}.'
    if action=='t_dock' and w['wood'] and home in s['ports']:
        if s['ports'][home]['condition']>=75:
            return BLOCKED
        w['wood'] -= 1
        s['ports'][home]['condition'] = 100
        return f'Repaired port in {home}.'
    return BLOCKED


def finish(w,people,messages,events):
    s = _state(w)
    if not s:
        return
    s.pop('seats',None)
    living = {p['id']:p for p in people if not p.get('died')}
    dead = {p['id']:p for p in people if p.get('died')}
    for k,line in list(s['lines'].items()):
        if line['owner'] in dead:
            heir = households.heir_id(dead[line['owner']],living)
            if heir and living[heir]['age']>=18 and not any(l['owner']==heir for l in s['lines'].values()):
                line['owner'] = heir
                messages[heir].append('Inherited passenger line '+k+'.')
            else:
                del s['lines'][k]
                events.append('Closed ownerless passenger line '+k+'.')
    for t in s['ports'].values():
        if t['since']<w['tick'] and t['condition']:
            t['condition'] -= 1
    for k,leg in list(s['passengers'].items()):
        if leg['pid'] not in living:
            del s['passengers'][k]
        elif leg['status']=='aboard' and leg['arrival']<=w['tick']:
            p = living[leg['pid']]
            p['place'] = 'Commons'
            s['recent'].append(dict(leg,status='arrived'))
            if leg['dest']==p['town']:
                del s['passengers'][k]
            else:
                leg['status'] = 'visiting'
            messages[p['id']].append(f"Arrived at {leg['dest']} by {leg['mode']}.")
    del s['recent'][:-32]
