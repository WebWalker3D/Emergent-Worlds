"""Historical eras are gates. All research, prototypes and launches require resident actions."""
import random

ERAS = ['Agrarian','Classical','Medieval','Industrial','Electric','Information','Space']
# Each row is a choice between public welfare, production and coordination.
TREE = [
 [('canals','Canals','Protect crops against drought and improve fruit yields'),
  ('bronze','Bronze tools','Cut the energy cost of extracting materials'),
  ('script','Writing','Share discoveries and accelerate research')],
 [('rotation','Crop rotation','Protect soil and increase food production'),
  ('mill','Watermills','Produce more timber per trip'),
  ('schools','Universities','Train new researchers faster')],
 [('sanitation','Sanitation','Limit losses from crowded housing'),
  ('steam','Steam engines','Double metal output at the cost of smoke'),
  ('press','Printing press','Spread knowledge and speed up prototypes')],
 [('cold','Refrigeration','Cut overnight food spoilage when powered'),
  ('grid','Power grid','Generate more energy per load of timber'),
  ('rail','Railways','Transport more stone from the quarry')],
 [('clean','Clean power','Produce energy without consuming timber or emitting smoke'),
  ('chips','Semiconductors','Double production of precision parts'),
  ('computer','Computing','Accelerate research and forecast shortages')],
 [('habitat','Life support','Enable long missions beyond the atmosphere'),
  ('rocket','Propulsion','Enable orbital launch vehicles'),
  ('satellite','Orbital navigation','Enable guidance and weather satellites')]
]
CATALOG = {key:dict(name=name, benefit=benefit, era=i, track=j,
                    theory=32+12*i, trials=8+3*i)
           for i,row in enumerate(TREE) for j,(key,name,benefit) in enumerate(row)}
ACTIONS = {'study','explore','apply','smelt','generate','fabricate','restore','assemble','launch'}
LABS = ['Orchards','Quarry','Commons']


def begin(w, people, events):
    w['civ'] = dict(era=0, since=w['tick'], known={}, research={}, flights=0, pads=0,
                    pollution=0, power=0, metal=0, parts=0, shortage=0, missed=0,
                    soil=100, crisis='', last_flight=None, milestones=[])
    for p in people:
        p['expertise'] = [0,0,0]
    events.append("Residents opened the first workshops to tackle failing harvests and resource shortages.")


def costs(stage):
    bill = {'wood':1,'stone':1}
    if stage>=3:
        bill['metal']=1
    if stage>=4:
        bill['power']=1
    if stage>=5:
        bill['parts']=1
    return bill


def recipes(w):
    c=w['civ']
    k=c['known']
    return {
        'smelt': (3, {'stone':2,'wood':1}, 'metal', 6 if 'steam' in k else 3, 4 if 'steam' in k else 2),
        'generate': (4, {} if 'clean' in k else {'wood':1}, 'power', 14 if 'grid' in k else 9,
                     0 if 'clean' in k else 2),
        'fabricate': (5, {'metal':1,'power':2}, 'parts', 4 if 'chips' in k else 2, 1),
        'assemble': (6, {'metal':2,'parts':2,'power':3}, 'pads', 1, 1)
    }


def price(bill):
    return ' + '.join(f'{v} {k}' for k,v in bill.items()) or 'renewables'


def can(w, bill):
    return all((w if k in ('wood','stone') else w['civ'])[k]>=n for k,n in bill.items())


def pay(w,bill):
    for k,n in bill.items():
        (w if k in ('wood','stone') else w['civ'])[k]-=n


def available(c):
    return [key for key,item in CATALOG.items() if item['era']<=c['era'] and key not in c['known']]


def stage_needs(c):
    return 3 if c['era']==5 else 2


def pressure(w):
    c=w['civ']
    reasons=[]
    if c['missed'] or w['food']<100:
        reasons.append("Hunger threatens workers")
    if c['soil']<70:
        reasons.append("Depleted soil is reducing harvests")
    if c['crisis']:
        reasons.append(c['crisis'])
    if c['pollution']>=35:
        reasons.append("Pollution drains energy and harms fisheries")
    if c['shortage']:
        reasons.append("Power shortages cut recovery")
    for key in available(c):
        item=CATALOG[key]
        bill=costs(item['era'])
        if c['research'].get(key,[0])[0]>=item['theory'] and not can(w,bill):
            missing=[k for k,n in bill.items() if not can(w,{k:n})]
            reasons.append(f"To prototype {item['name']}, replenish {' and '.join(missing)}")
            break
    if 'computer' in c['known'] and c['era']>=4 and c['power'] < [0,0,0,0,5,9,14][c['era']]*3:
        reasons.append("Forecast: less than three shifts of electricity in reserve")
    if min(w['wood'],w['stone'])<12:
        reasons.append("Low building supplies stall prototypes")
    if c['era']==6:
        reasons.append("Expand the weather fleet to improve storm forecasts" if c['flights']
                       else "Launching a weather satellite could protect crops and fisheries")
    if not reasons:
        reasons.append(["Drought threatens crops. Seek more reliable food" if 'canals' not in c['known']
                        else "Canals protect the crops. Toolmaking and record keeping are still scarce",
                        "Soil fertility is fragile. Better tools or education could help",
                        "Crowding costs energy. New industries need reliable labor",
                        "Industry produces smoke. Plan for rising demand",
                        "The grid needs cleaner energy and precision components",
                        "Storms disrupt food supplies. Orbital forecasts could protect harvests",
                        "Launch weather satellites"][c['era']])
    return reasons


def context(w,p):
    c=w['civ']
    # Conditions, not objectives. Residents choose whether to develop at all.
    return (f" {ERAS[c['era']]} era. Last turn: {c['missed']} missed meals, {c['shortage']} power deficit. "
            f"{c['crisis']} Soil {c['soil']}/100, pollution {c['pollution']}/100, metal {c['metal']}, "
            f"power {c['power']}, parts {c['parts']}. Welfare/industry/knowledge skills: {p['expertise']}.")


def options(w,p):
    if p['energy']<12:
        return {}
    c=w['civ']
    stage=c['era']
    rng=random.Random(w['tick']*149+p['id'])
    choices={}
    pending=available(c)
    rng.shuffle(pending)
    pending.sort(key=lambda x: CATALOG[x]['era']!=stage and rng_value(w,p,x)>1)
    theory, trials=[],[]
    for key in pending:
        item=CATALOG[key]
        points,work=c['research'].get(key,[0,0])
        if points<item['theory']:
            theory.append((f"Research {item['name']} {points}/{item['theory']}: {item['benefit']}",key))
        elif can(w,costs(item['era'])):
            trials.append((f"Build {item['name']} prototype {work}/{item['trials']} for "
                           f"{price(costs(item['era']))}: {item['benefit']}",key))
    for name,entry in zip(('study','explore'),theory):
        choices[name]=entry
    if trials:
        choices['apply']=trials[0]
    for action,(era,bill,output,gain,smoke) in recipes(w).items():
        cap=16 if output=='pads' else 500
        if stage>=era and can(w,bill) and c[output]<cap:
            extra = f", +{smoke} pollution" if smoke else ""
            choices[action]=(f"Use {price(bill)} for {gain} {output if output!='pads' else 'spacecraft section'}{extra}",None)
    if c['soil']<90 or c['pollution']>=5:
        choices['restore']=("Reclaim soil +8, reduce pollution by 8",None)
    if stage==6 and c['pads']>=16 and c['power']>=8:
        choices['launch']=("Launch weather satellite using completed ship + 8 power",None)
    return choices


def rng_value(w,p,key):
    return (w['tick']+p['id']+list(CATALOG).index(key))%6


def act(w,p,action,target,events,*,local=False):
    c=w['civ']
    known=c['known']
    tick=w['tick']+1
    xp=p['expertise']
    field=1
    if action in ('study','explore','apply'):
        item=CATALOG[target]
        name=item['name']
        field=item['track']
        if target in known:
            return f"{name} was already adopted by an earlier team. Kept supplies and energy."
        record=c['research'].setdefault(target,[0,0])
        if action=='apply':
            bill=costs(item['era'])
            if not can(w,bill):
                return f"Could not prototype {name}. Other teams used up {price(bill)}."
            pay(w,bill)
            gain=min(item['trials']-record[1],1+int('press' in known)+int(xp[field]>=18))
            record[1]+=gain
            result=f"Added {gain} prototype work to {name} using {price(bill)}."
            if record[1]==item['trials']:
                known[target]=dict(tick=tick,pid=p['id'])
                result+=f" Adopted {name}. {item['benefit']}."
                events.append(f"{p['name']} completed {name}. {item['benefit']}.")
        else:
            gain=min(item['theory']-record[0],2+int('script' in known)+int('computer' in known)
                     + int(xp[field]>=8)+int(p['role']=='Teacher'))
            if not gain:
                return f"Research into {name} was already complete. Ready to prototype."
            record[0]+=gain
            result=f"Contributed {gain} research to {name}."
            if record[0]==item['theory']:
                events.append(f"{p['name']} demonstrated {name}. Prototypes now require {price(costs(item['era']))}.")
                result+=" Theory complete. A prototype is needed."
        p['place']=LABS[field]
    elif action=='restore':
        field=0
        soil,smoke=min(8,100-c['soil']),min(8,c['pollution'])
        if not (soil or smoke):
            return "Restoration was already complete. Kept energy."
        c['soil']+=soil
        c['pollution']-=smoke
        p['place']='Orchards'
        result=f"Recovered {soil} soil fertility and removed {smoke} pollution."
    elif action=='launch':
        if not can(w,{'pads':16,'power':8}):
            return "Launch deferred. Another crew used the ship or power."
        pay(w,{'pads':16,'power':8})
        field=2
        p['place']='Harbor'
        success=random.Random(4127*tick+p['id']).random() >= (.35 if w['weather']=='Storm' else .08)
        c['last_flight']=dict(pid=p['id'],tick=tick,success=success)
        if success:
            c['flights']+=1
            result=f"Placed weather satellite {c['flights']} in orbit. Storm forecasts protect harvests."
        else:
            c['pads']=6
            result="Launch failed. Recovered six sections for the next spacecraft."
        events.append(f"{p['name']} led the launch. {result}")
    else:
        era,bill,out,gain,smoke=recipes(w)[action]
        if local:
            stock = w['community']['towns'][p['town']]['stock']
            available = all(stock.get(k,0)>=n for k,n in bill.items())
        else:
            available = can(w,bill)
        if not available or c[out]>=(16 if out=='pads' else 500):
            return f"{action.capitalize()} halted. Stores filled or supplies claimed by another worker."
        if local:
            for k,n in bill.items():
                stock[k] -= n
        else:
            pay(w,bill)
        gain=min(gain,(16 if out=='pads' else 500)-c[out])
        c[out]+=gain
        c['pollution']=min(100,c['pollution']+smoke)
        p['place']={'smelt':'Quarry','generate':'Woodlands','fabricate':'Market','assemble':'Harbor'}[action]
        result=f"Converted {price(bill)} to {gain} {out if out!='pads' else 'spacecraft section'}."
        if local:
            result += f" Inputs from {p['town']} reserves."
        if smoke:
            result+=f" Emitted {smoke} pollution."
    xp[field]+=2 if 'schools' in known else 1
    p['energy']-=12
    return result+" Spent 12 energy."


def ledger(w,p):
    c=w['civ']
    out={k:c[k] for k in ('metal','parts','power','pollution','soil','pads','flights')}
    for i,title in enumerate(('Welfare','Industry','Knowledge')):
        out[f"{p['name']} · {title} skill"]=p['expertise'][i]
    for key,item in CATALOG.items():
        label=item['name']
        a,b=c['research'].get(key,[0,0])
        out[label+" research"]=a
        out[label+" prototype"]=b
        out[label+" adopted"]=key in c['known']
    return out


def after_shift(w, order, counts, hungry, messages, events):
    c=w['civ']
    stage=c['era']
    known=c['known']
    c['missed']=hungry
    damage=counts.get('harvest',0)//(8 if 'rotation' in known else 4)
    c['soil']=max(0,min(100,c['soil']+1-damage))
    c['pollution']=max(0,c['pollution']-1)
    demand=[0,0,0,0,5,9,14][stage]
    c['shortage']=max(0,demand-c['power'])
    c['power']=max(0,c['power']-demand)
    if c['shortage']:
        events.append(f"Blackout. Missing {c['shortage']} of {demand} power required this shift.")
    crowding=w['phase']=='Night' and stage>=2 and 'sanitation' not in known
    loss=2*int(crowding)+2*int(c['pollution']>=35)+3*int(c['shortage']>0)
    protected = set()
    if 'community' in w:
        import districts
        protected = districts.before_grid(w,order)
    if loss:
        labels=', '.join(label for label,flag in [('crowding',crowding),('smog',c['pollution']>=35),
                                                  ('blackouts',c['shortage'])] if flag)
        events.append(f"Residents lost up to {loss} energy from {labels}.")
        for p in order:
            actual=min(loss - 3*int(p.get('town') in protected),p['energy'])
            p['energy']-=actual
            messages[p['id']].append(f"Lost {actual} energy to {labels}.")
    if stage<6 and sum(CATALOG[k]['era']==stage for k in known)>=stage_needs(c):
        c['era']+=1
        c['since']=w['tick']+1
        c['milestones'].append(dict(era=c['era'],tick=c['since']))
        events.append(f"Alderfall entered the {ERAS[c['era']]} era.")
    if w['phase']=='Night':
        # Rain scarcity over a stretch of days can leave an entire harvest short.
        c['crisis']='Drought cuts fruit growth' if (w['day']%9 in (5,6) and 'canals' not in known) else ''
        if c['crisis']:
            events.append(c['crisis']+'. Canals would protect the orchards.')


def yields(w,rate):
    c=w['civ']
    k=c['known']
    rate['Orchards']=int(rate['Orchards']*(.5+c['soil']/200))
    if c['crisis']:
        rate['Orchards']//=2
    if 'canals' in k:
        rate['Orchards']+=12
    if 'rotation' in k:
        rate['Orchards']+=14
    if c['pollution']>=35:
        rate['Harbor']//=2
    if c['flights'] and w['weather'] in ('Storm','Snow'):
        for site in ('Orchards','Harbor'):
            rate[site]+=min(40,20+2*c['flights'])
