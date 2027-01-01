"""Care requests authorize a specific service and fee. No automatic staffing."""
import random
import districts
import survival

DOMAINS=('health','environment','animals')
FACILITIES={'hospital':(10,8),'pharmacy':(6,3),'shelter':(6,4),'reservoir':(6,6),
            'sanctuary':(3,3),'firebreak':(2,4),'access':(2,2)}
CARE={'nursing':'nurse','treatment':'physician','counseling':'counselor','vet':'veterinarian'}


def context(w,p,domain):
    site=w['agency'].get('services',{}).get(p['town'],{})
    if domain=='health':
        return (f"Care training {p.get('training',0)}/3. Role {p.get('practice','none')}. "
                f"Distress {p.get('stress',0)}/10. Injury {p.get('injury',0)}. "
                f"Care request {p.get('care',{}).get('kind','none')}. Facilities {','.join(site.get('built',{}))}.")
    if domain=='animals':
        a=p.get('animal')
        return f"{a['species']} health {a.get('health',100)}, bond {a.get('bond',0)}, since T{a['since']}." if a else ''
    return f"Town water {site.get('water',0)}, waste {site.get('waste',0)}, fire {site.get('fire',0)}."


def options(w,people,p,domain):
    name=p['town']
    if name not in w['community']['towns']:
        return {}
    site=w['agency'].get('services',{}).get(name,{})
    built=site.get('built',{})
    town=w['community']['towns'][name]
    out={}
    for k,(wood,stone) in FACILITIES.items():
        page='health' if k in ('hospital','pharmacy','access') else 'animals' if k in ('shelter','sanctuary') else 'environment'
        if domain==page and k not in built and w['wood']>=wood and w['stone']>=stone:
            out['x_build_'+k]=(f'Build for {wood} timber, {stone} stone',k)
    if domain=='animals':
        a=p.get('animal')
        if a:
            out['x_name']=('Name animal in speech',None)
            out['x_groom']=('Groom animal, improve bond',None)
            if 'shelter' in built and not site.get('rescue'):
                out['x_surrender']=('Give animal to shelter',None)
            if a['species']=='goat' and w['tick']-a.get('milk',a['since'])>=4 and a.get('health',100)>=60:
                out['x_milk']=('Milk goat for two food',None)
        elif site.get('rescue'):
            out['x_rescue']=('Adopt shelter animal',site['rescue']['id'])
        elif p['food'] and w['community']['wildlife'][name].get('goat'):
            out['x_goat']=('Domesticate dairy goat with 1 personal food',None)
        return out
    if domain=='environment':
        if site.get('fire'):
            out['x_fire']=('Fight local forest fire',None)
        if 'reservoir' in built and site.get('water',0)<20:
            out['x_collect']=('Collect water for irrigation or fires',None)
        if site.get('water',0)>=2 and w['civ']['soil']<100:
            out['x_irrigate']=('Spend two water to restore soil',None)
        if site.get('waste',0)>=4:
            out['x_recycle']=('Compost four discarded rations to improve soil',None)
        if w['civ']['pollution'] and p['energy']>=8:
            out['x_clean']=('Clean up pollution for 8 energy',None)
        return out
    if p.get('training',0)<3:
        out['x_study']=('Study care, 3 sessions qualify for practice',None)
    else:
        for job in CARE.values():
            if job!=p.get('practice'):
                out['x_train_'+job]=('Choose this care career',job)
    if p.get('practice'):
        out['x_retire']=('Leave care work',None)
        patients=[q for q in people if q['town']==name and q.get('care',{}).get('kind') in CARE
                  and CARE[q['care']['kind']]==p['practice'] and q!=p]
        if patients:
            q=next((q for q in patients if q['id']==p.get('contact')),patients[0])
            out['x_treat']=(f"Provide requested care to #{q['id']} for {q['care']['fee']} coin",str(q['id']))
        if 'hospital' in built:
            out['x_research']=('Study treatment outcomes to improve local care',None)
    if 'pharmacy' in built and p['food']:
        out['x_prepare']=('Spend one ration to prepare clinic supplies',None)
    if p.get('care'):
        out['x_cancel']=('Withdraw consent for care',None)
    else:
        for k in CARE:
            if k=='vet' and not p.get('animal'):
                continue
            out['x_request_'+k]=('Seek care free, or put 1 in speech to offer one coin',k)
    if p['energy']>=5:
        out['x_prevent']=('Spend 5 energy for 8 shifts of injury prevention',None)
    return out


def act(w,by_id,p,a,target,d,messages,events,links):
    tick=w['tick']+1
    town=p['town']
    site=w['agency'].setdefault('services',{}).setdefault(town,{})
    built=site.setdefault('built',{})
    text=d.get('speech','').strip()
    if a.startswith('x_build_'):
        wood,stone=FACILITIES[target]
        if target in built or w['wood']<wood or w['stone']<stone:
            return 'Blocked: already built or missing supplies.'
        w['wood']-=wood
        w['stone']-=stone
        built[target]=dict(tick=tick,builder=p['id'])
        events.append(f"{p['name']} built a {target} in {town}.")
        return f'Built {target}.'
    if a=='x_study':
        p['training']=p.get('training',0)+1
    elif a.startswith('x_train_'):
        p['practice']=target
    elif a=='x_retire':
        del p['practice']
    elif a.startswith('x_request_'):
        p['care']=dict(kind=target,fee=int(text=='1'),tick=tick)
    elif a=='x_cancel':
        p.pop('care',None)
    elif a=='x_prevent':
        p['energy']-=5
        p['protected_until']=tick+8
    elif a=='x_research':
        site['research']=min(10,site.get('research',0)+1)
    elif a=='x_prepare':
        if not p['food']:
            return 'Blocked: no food.'
        p['food']-=1
        site['supplies']=site.get('supplies',0)+1
    elif a=='x_treat':
        q=by_id[int(target)]
        if 'care' not in q or q['town']!=town:
            return 'Blocked: no request here.'
        # Wait until both parties have acted, so cancellation always wins.
        site.setdefault('visits',[]).append([p['id'],q['id']])
        return f'Offered care to #{target}.'
    elif a=='x_collect':
        site['water']=min(20,site.get('water',0)+4)
    elif a in ('x_irrigate','x_recycle'):
        key,n=('water',2) if a=='x_irrigate' else ('waste',4)
        if site.get(key,0)<n:
            return 'Blocked: depleted.'
        site[key]-=n
        w['civ']['soil']=min(100,w['civ']['soil']+4)
    elif a=='x_fire':
        if not site.get('fire'):
            return 'Blocked: already extinguished.'
        water=min(2,site.get('water',0))
        site['water']=site.get('water',0)-water
        site['fire']=max(0,site['fire']-2-water)
    elif a=='x_clean':
        if p['energy']<8 or not w['civ']['pollution']:
            return 'Blocked: needs energy and pollution.'
        p['energy']-=8
        w['civ']['pollution']=max(0,w['civ']['pollution']-3)
    elif a=='x_goat':
        stock=w['community']['wildlife'][town]
        if not stock['goat'] or not p['food']:
            return 'Blocked: no food or goat.'
        stock['goat']-=1
        p['food']-=1
        p['animal']=dict(species='goat',since=tick,until=tick+12)
    elif a=='x_rescue':
        if site.get('rescue',{}).get('id')!=target:
            return 'Blocked: already adopted.'
        p['animal']=site.pop('rescue')
        p['animal']['bond']=0
    elif a=='x_surrender':
        if site.get('rescue'):
            return 'Blocked: shelter full.'
        site['rescue']=p.pop('animal')
    elif a=='x_name':
        if not text:
            return 'Blocked: no name.'
        p['animal']['name']=text[:32]
    elif a=='x_groom':
        p['animal']['bond']=min(100,p['animal'].get('bond',0)+5)
    elif a=='x_milk':
        p['animal']['milk']=tick
        p['food']+=2
    else:
        raise ValueError(a)
    return 'Completed '+a[2:].replace('_',' ')+'.'


def visits(w,town,site,by_id,messages):
    for provider,patient in site.pop('visits',[]):
        p,q=by_id.get(provider),by_id.get(patient)
        if not p:
            continue
        c=q.get('care') if q else None
        if (not c or q['town']!=town or q['coins']<c['fee'] or
                (c['kind']=='vet' and not q.get('animal'))):
            messages[provider].append('Care unavailable or withdrawn. No fee paid.')
            continue
        q.pop('care')
        q['coins']-=c['fee']
        p['coins']+=c['fee']
        if c['kind']=='counseling':
            q['stress']=max(0,q.get('stress',0)-4)
        elif c['kind']=='vet':
            animal=q['animal']
            animal['health']=min(100,animal.get('health',100)+25)
        else:
            bonus=5 if 'hospital' in site['built'] or districts.working(w['community']['towns'][town],'Clinic') else 0
            if site.get('supplies'):
                site['supplies']-=1
                bonus+=5
            q['health']=min(100,q['health']+5+bonus+site.get('research',0))
            q['injury']=max(0,q.get('injury',0)-2)
            q['condition']=survival.condition(q['health'],q['nutrition'],q['hunger'])
        detail=f"#{provider} provided {c['kind']} to #{patient} for {c['fee']} coin."
        for pid in (provider,patient):
            messages[pid].append(detail)


def finish(w,people,messages,events):
    services=w['agency'].setdefault('services',{})
    tick=w['tick']
    alive={p['id']:p for p in people if not p.get('died')}
    for name,t in w['community']['towns'].items():
        site=services.setdefault(name,{})
        facilities=site.get('built',{})
        visits(w,name,site,alive,messages)
        if name=='Alderfall':
            site['waste']=min(500,site.get('waste',0)+w['community']['metrics'].get('wasted',0))
        if site.get('rescue',{}).get('until',tick+1)<=tick:
            site.pop('rescue')
        if site.get('fire'):
            t['forest']=max(0,t['forest']-3)
            site['fire']-=1
        elif w['weather']=='Storm' and t['forest']>40 and 'firebreak' not in facilities and random.Random(f'{name}-{tick}').randrange(40)==0:
            site['fire']=5
            events.append(f'Lightning ignited woodland in {name}.')
        stock=w['community']['wildlife'][name]
        if tick%9==0:
            stock['goat']=min(t['forest']//15,stock.get('goat',0)+1)
        if 'sanctuary' in facilities and tick%4==0:
            stock['hare']=min(t['forest']//4,stock['hare']+1)
    for pid,p in alive.items():
        a=p.get('animal')
        if a:
            a.setdefault('id',f"{pid}-{a['since']}")
            a['age']=tick-a['since']
            a['health']=max(0,a.get('health',100)-int(a['until']-tick<4)*4)
            if not a['health']:
                del p['animal']
                messages[pid].append('Your animal died.')
        if p.get('care',{}).get('tick',tick)+12<=tick:
            p.pop('care')
        if p.get('hunger'):
            p['stress']=min(10,p.get('stress',0)+1)
        if p.get('stress',0)>5:
            p['energy']=max(0,p['energy']-1)
        if p.get('injury') and 'access' not in services.get(p['town'],{}).get('built',{}):
            p['energy']=max(0,p['energy']-2)


def exposure(w,p,action,messages):
    if action not in ('mine','log','hunt','haul','x_fire') or p.get('protected_until',0)>w['tick']:
        return
    risk=1+int(p['age']>=65)+int(p['nutrition']<50)+int(w['civ']['pollution']>=35)
    if random.Random(41501*w['tick']+p['id']).randrange(200)<risk:
        p['injury']=min(6,p.get('injury',0)+2)
        p['health']=max(1,p['health']-8)
        messages[p['id']].append('Injured during physical work. Care and accessible facilities can help.')
