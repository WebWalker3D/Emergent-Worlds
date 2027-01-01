"""Town reserves supplement the common stores. Cargo leaves at dispatch."""
import civic
import frontier
import progress

ACTIONS = {'local_generate','local_smelt','stockpile','release_stock','dispatch','construct','maintain','charge','replant'}
BUILDINGS = ('Road','Depot','Clinic','Substation','Station','School')


def sync(w):
    c = w['community']
    for name, site in w['lands'].items():
        if site['founded'] is not None and name!='Orbit':
            c['towns'].setdefault(name, dict(stock=dict(food=0,wood=0,stone=0,metal=0),
                                             battery=0, forest=(min(100, w['stocks']['Woodlands'] * 100 // 250)
                                                                if c['version'] >= 2 else 80), buildings={}))


def begin(w, people):
    w['community'].update(towns={}, freight=[], deliveries=[])
    sync(w)


def working(town, kind):
    return town['buildings'].get(kind,{}).get('condition',0)>0


def context(w,p):
    town = w['community']['towns'].get(p['town'])
    if town:
        yield f"Local food {town['stock']['food']}, backup {town['battery']}, forest {town['forest']}%."


def network(w, source, dest):
    if 'rail' in w['civ']['known'] and all(working(t,'Station') for t in (source,dest)):
        return 'train', 30, 1
    if all(working(t,'Road') for t in (source,dest)):
        return 'wagon', 12, 2
    return 'porter', 4, 4


def industry(w,p):
    """Offer local fuel and ore separately so a lost race never drains public stocks."""
    town = w['community']['towns'].get(p['town'])
    if not town or p['energy'] < 12:
        return {}
    out = {}
    for action, (era,bill,item,gain,smoke) in progress.recipes(w).items():
        if action not in ('generate','smelt') or not bill or w['civ']['era'] < era:
            continue
        if w['civ'][item]<500 and all(town['stock'][k]>=n for k,n in bill.items()):
            out['local_'+action] = (f"Use local {progress.price(bill)} for up to {gain} shared {item}, +{smoke} pollution",None)
    return out


def options(w, people, p, out, urgent):
    towns = w['community']['towns']
    name = p['town']
    town = towns.get(name)
    if not town or p['energy'] < 12:
        return
    stock = town['stock']
    resource = w['lands'][name]['resource']
    if (frontier.local_room(w,name,resource) if w['community']['version']>=2 else stock[resource]<100) and (w if resource in w else w['civ'])[resource]:
        out['stockpile'] = (f"Reserve up to 8 public {resource} for {name}",resource)
    cargo = civic.choose([r for r,n in stock.items() if n],w,p)
    if cargo:
        out['release_stock'] = (f"Release up to 8 local {cargo} to common stores",cargo)
        dest = civic.choose([k for k in towns if k!=name and civic.council.trading(w['community'],name,k) and towns[k]['stock'][cargo]<100],w,p)
        if dest:
            mode,size,duration = network(w,town,towns[dest])
            out['dispatch'] = (f"Ship up to {size} {cargo} to {dest} by {mode}, {duration} shifts",dest+':'+cargo)
    missing = [b for b in BUILDINGS if b not in town['buildings']
               and (b!='Station' or 'rail' in w['civ']['known'])
               and (b!='Substation' or w['civ']['era']>=4)]
    if missing and min(w['wood']+stock['wood'],w['stone']+stock['stone'])>=4:
        kind = civic.choose(missing,w,p)
        out['construct'] = (f"Build {kind} for 4 timber and 4 stone",kind)
    repairs = [b for b,x in town['buildings'].items() if x['condition']<=50]
    if repairs and w['wood']:
        kind = civic.choose(repairs,w,p)
        out['maintain'] = (f"Repair {kind} for 1 timber",kind)
    if working(town,'Substation') and town['battery']<8 and w['civ']['power']>civic.demand(w):
        out['charge'] = ('Store surplus power for local blackouts',None)
    if town['forest']<90:
        out['replant'] = ('Restore local forest and timber source',None)


def act(w, people, p, a, target, speech, messages, events, links):
    c, tick, name = w['community'], w['tick']+1, p['town']
    t = c['towns'][name]
    stock = t['stock']
    failed = 'Local capacity or supplies changed. Nothing spent.'
    if a in ('local_generate','local_smelt'):
        return progress.act(w,p,a.removeprefix('local_'),None,events,local=True)
    if a in ('stockpile','release_stock'):
        r = target
        pool = w if r in w else w['civ']
        cap = dict(food=w['pantry_capacity'], wood=1000, stone=1000, metal=500)[r]
        room = frontier.local_room(w,name,r) if c['version']>=2 else 100-stock[r]
        delta = (min(8,pool[r],room) if a=='stockpile'
                 else -max(0,min(8,stock[r],cap-pool[r])))
        if not delta:
            return failed
        pool[r] -= delta
        stock[r] += delta
        result = f"{name} reserve {r} {delta:+d}."
    elif a=='dispatch':
        dest, r = target.split(':')
        if not civic.council.trading(c,name,dest):
            return failed
        other = c['towns'][dest]
        mode, amount, delay = network(w,t,other)
        incoming = sum(s['amount'] for s in c['freight'] if s['dest']==dest and s['item']==r)
        amount = min(amount,stock[r],100-other['stock'][r]-incoming)
        if amount<=0:
            return failed
        stock[r] -= amount
        if w['weather']=='Storm' and mode!='train':
            delay += 1
        c['freight'].append(dict(origin=name,dest=dest,item=r,amount=amount,mode=mode,
                                 carrier=p['id'],start=tick,arrival=tick+delay))
        result = f"Dispatched {amount} {r} by {mode} to {dest}. Arrival T{tick+delay}."
    elif a=='construct':
        if target in t['buildings'] or any(stock[k]+w[k]<4 for k in ('wood','stone')):
            return failed
        for k in ('wood','stone'):
            local = min(4,stock[k])
            stock[k] -= local
            w[k] -= 4-local
        t['buildings'][target] = dict(builder=p['id'], built=tick, condition=100)
        result = f"{p['name']} built a {target} in {name}."
        events.append(result)
    elif a=='maintain':
        b = t['buildings'][target]
        if b['condition']>50 or not w['wood']:
            return failed
        w['wood'] -= 1
        b.update(condition=100, repaired=tick)
        result = f"Repaired {target}."
    elif a=='charge':
        n = min(8-t['battery'],w['civ']['power']-civic.demand(w))
        if n<=0:
            return failed
        t['battery'] += n
        w['civ']['power'] -= n
        result = f"Stored {n} backup power."
    else:
        if t['forest']>=100:
            return failed
        t['forest'] = min(100,t['forest']+12)
        w['stocks']['Woodlands'] = min(250,w['stocks']['Woodlands']+4)
        result = 'Planted trees.'
    p['energy'] -= 12
    return result


def before_grid(w, people):
    towns = w['community']['towns']
    protected = set()
    for name,t in towns.items():
        occupants = [p for p in people if p['town']==name]
        # Grid demand has already been debited. Remaining power is next shift's reserve.
        outage = (w['civ']['shortage'] if w['community']['version'] >= 2
                  else w['civ']['power'] < civic.demand(w))
        if occupants and outage and working(t,'Substation') and t['battery']:
            t['battery'] -= 1
            protected.add(name)
        if working(t,'Clinic'):
            for p in occupants:
                if 0<p['health']<100 and p['nutrition']>=56:
                    p['health'] += 1
    return protected


def finish(w, people, messages, events):
    sync(w)
    c = w['community']
    for s in c['freight'][:]:
        if s['arrival']>w['tick']:
            continue
        stock = c['towns'][s['dest']]['stock']
        # Wait for unloading space rather than losing or duplicating cargo.
        if stock[s['item']]+s['amount']>100:
            continue
        stock[s['item']] += s['amount']
        c['deliveries'].append(dict(s, delivered=w['tick']))
        c['freight'].remove(s)
        events.append(f"{s['mode'].capitalize()} from {s['origin']} delivered {s['amount']} {s['item']} to {s['dest']}.")
    del c['deliveries'][:-20]
    for town in c['towns'].values():
        if w['tick']%4==0:
            town['forest'] = min(100,town['forest']+1)
            if not working(town,'Depot'):
                town['stock']['food'] -= town['stock']['food']//10
        for kind,b in town['buildings'].items():
            if b['condition'] and w['tick']>b.get('repaired',b['built']):
                b['condition'] -= 1
                if not b['condition']:
                    events.append(f"{kind} built by #{b['builder']} closed for repairs.")
