"""Personal care and finite wildlife. No transfer of public food into private care."""
ACTIONS = {'garden','pot','water','cultivate','reap','hunt','adopt','tame','feed_animal',
           'play','haul','release_animal'}
SPECIES = ('hare','dog','horse')


def capacity(town):
    forest = town['forest']
    return dict(hare=forest//4, dog=forest//15, horse=forest//20)


def finish(w, people, messages):
    c = w['community']
    wild = c.setdefault('wildlife', {})
    for name,town in c['towns'].items():
        stock = wild.setdefault(name, dict.fromkeys(SPECIES,0))
        for species,limit in capacity(town).items():
            # Migration into suitable habitat, including after local depletion.
            if w['tick'] % dict(hare=2,dog=6,horse=8)[species]==0:
                stock[species] += (stock[species]<limit) - (stock[species]>limit)
    for p in people:
        for key in ('garden','houseplant','animal'):
            item = p.get(key)
            if not item:
                continue
            away = key=='garden' and item['town']!=p['town']
            if p.get('died') or away or item['until']<=w['tick']:
                del p[key]
                if not p.get('died'):
                    messages[p['id']].append('Left the garden behind.' if away else
                        'Animal left.' if key=='animal' else f'Your {key} withered.')


def context(w,p):
    for key in ('garden','houseplant','animal'):
        item = p.get(key)
        if item:
            yield f"{item.get('species',key)}: care by T{item['until']}."


def can_haul(w,p):
    c = w['community']
    reserve = 25 if c['councils'][p['town']]['conservation'] else 0
    return (c['towns'][p['town']]['forest']>=reserve+6
            and w['stocks']['Woodlands']>=6 and w['wood']<=994)


def options(w,p,full=False):
    stock = w['community'].get('wildlife',{}).get(p['town'])
    if not stock:
        return {}
    out, new = {}, {}
    if p.get('garden'):
        if p['garden']['grown']:
            out['reap'] = ('Pick 5 rations, keep garden for replanting',None)
        else:
            out['cultivate'] = ('Tend garden for next harvest, 5 energy',None)
    elif p['food']:
        new['garden'] = ('Plant local garden for 1 personal food; tend then reap 5',None)
    if p.get('houseplant'):
        out['water'] = ('Water houseplant and relax, +30 energy',None)
    elif p['food']:
        new['pot'] = ('Grow houseplant for 1 personal food; watering restores energy',None)
    if stock['hare']:
        new['hunt'] = (f"Hunt hare ({stock['hare']} local), 15 energy for 3 food",None)
    a = p.get('animal')
    if a:
        out['release_animal'] = ('Let your '+a['species']+' go',None)
        if p['food']:
            out['feed_animal'] = ('Feed '+a['species']+' 1 personal food for 12 shifts',None)
        if a['species']=='dog':
            out['play'] = ('Play with pet dog, +35 energy',None)
        elif a['species']=='horse' and can_haul(w,p):
            out['haul'] = ('Horse haul 6 woodland timber to public stores for 5 energy',None)
    elif p['food']:
        if stock['dog']:
            new['adopt'] = ('Befriend a wild dog as a pet, 1 food now and every 12 shifts',None)
        if stock['horse']:
            new['tame'] = ('Tame a wild horse for hauling, 1 food now and every 12 shifts',None)
    if full:
        out.update(new)
    keys = list(new)
    if keys:
        i = (w['tick']+p['id'])%len(keys)
        out.update((k,new[k]) for k in (keys[i:]+keys[:i])[:2])
    return {k:v for k,v in out.items() if p['energy']>=cost(k)}


def cost(action):
    return 15 if action=='hunt' else 5 if action in ('haul','cultivate') else 0


def act(w,p,action):
    # Bind the selected action, never re-roll the rotating menu after another
    # resident changed a stock or stole food earlier in settlement.
    stock = w['community']['wildlife'][p['town']]
    tick = w['tick']+1
    species = {'hunt':'hare','adopt':'dog','tame':'horse'}.get(action)
    ration = int(action in ('garden','pot','adopt','tame','feed_animal'))
    if (p['food']<ration or p['energy']<cost(action) or (species and not stock[species])
            or (action=='haul' and not can_haul(w,p))):
        return 'Supplies, wildlife, energy or storage unavailable. Nothing spent.'
    p['food'] -= ration
    p['energy'] -= cost(action)
    if species:
        stock[species] -= 1
    if action=='hunt':
        p['food'] += 3
        return 'Hunted a hare for 3 rations.'
    if action in ('adopt','tame'):
        p['animal'] = dict(species=species,since=tick,until=tick+12)
        return f'Domesticated a {species}. Feed by T{tick+12}.'
    if action=='feed_animal':
        p['animal']['until'] = tick+12
        return f'Fed your animal until T{tick+12}.'
    if action=='release_animal':
        return 'Released your '+p.pop('animal')['species']+'.'
    if action=='haul':
        w['stocks']['Woodlands'] -= 6
        w['community']['towns'][p['town']]['forest'] -= 6
        w['wood'] += 6
        p['place'] = 'Woodlands'
        return 'Hauled 6 public timber with your horse.'
    if action=='garden':
        p['garden'] = dict(town=p['town'],since=tick,until=tick+12,grown=False)
        return 'Planted a garden. Tend before harvest.'
    if action in ('cultivate','reap'):
        p['garden'].update(until=tick+12,grown=action=='cultivate')
        if action=='reap':
            p['food'] += 5
            return 'Picked 5 garden rations.'
        return 'Tended the garden. Ready to harvest.'
    if action=='pot':
        p['houseplant'] = dict(since=tick,until=tick+12)
        return 'Potted a houseplant.'
    if action=='water':
        p['houseplant']['until'] = tick+12
    gain = min(100-p['energy'],30 if action=='water' else 35)
    p['energy'] += gain
    return ('Watered houseplant.' if action=='water' else 'Played with pet dog.')+f' Restored {gain} energy.'
