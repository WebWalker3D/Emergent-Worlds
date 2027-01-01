"""Voluntary transmission of skills, messages, customs and authored works."""
import civic
import districts

ACTIONS = {'publish','read_work','festival','observe_custom','letter','mentor','apprentice',
           'change_career','sponsor','remember','adopt_ward','accept_guardian'}


def begin(w,people):
    w['community'].update(library={},customs={},guardians={})


def context(w,p):
    if p.get('mail'):
        m = p['mail'][-1]
        yield f"Letter T{m['tick']} from #{m['author']} (unverified): {m['text']!r}"
    if p.get('mentor'):
        yield f"Your mentor: #{p['mentor']}."
    if p.get('guardian'):
        yield f"Guardian: #{p['guardian']}."
    if p.get('custom'):
        yield f"Your tradition: {p['custom']!r}."


def options(w,people,p,out,urgent):
    pid, town, c = p['id'], p['town'], w['community']
    known = w['civ']['known']
    local = [q for q in people if q['town']==town and q['id']!=pid]
    if p['age']<18:
        offer = c['guardians'].get(str(pid))
        if offer:
            urgent['accept_guardian'] = (f"Accept care from #{offer['adult']}",offer['adult'])
        return
    if 'script' in known:
        if len(c['library'])<60:
            kind = civic.choose(['poem','chronicle','manual','editorial'],w,p)
            out['publish'] = (f"Write a {kind} in speech",kind)
        contacts = [q for q in people if q['id']!=pid and str(q['id']) in p['relationships']]
        if contacts:
            q = civic.choose(contacts,w,p)
            out['letter'] = (f"Letter to {q['name']}, text in speech",q['id'])
    readable = [k for k,b in c['library'].items() if ('press' in known or b['town']==town)
                and k not in p.get('read',[]) and b['author']!=pid]
    if readable:
        k = civic.choose(readable,w,p)
        out['read_work'] = (f"Read {c['library'][k]['kind']} by #{c['library'][k]['author']}",k)
    if len(c['customs'])<16:
        out['festival'] = ('Found an annual tradition named in speech',None)
    if c['customs']:
        k = civic.choose(list(c['customs']),w,p)
        out['observe_custom'] = ('Practice '+c['customs'][k]['name'],k)
    orphans = [q for q in local if 6<=q['age']<18 and not q.get('guardian')
               and str(q['parent']) in w['life']['memorial'] and str(q['id']) not in c['guardians']]
    if orphans:
        q = civic.choose(orphans,w,p)
        out['adopt_ward'] = (f"Offer guardianship to {q['name']}",q['id'])
    dependents = [q for q in local if q.get('guardian')==pid or q.get('parent')==pid]
    if dependents and p['food']>=2:
        q = min(dependents,key=lambda q:q['food'])
        out['sponsor'] = (f"Send one ration to {q['name']}",q['id'])
    if p.get('teaches_until',0)<=w['tick']:
        out['mentor'] = ('Offer an apprenticeship for 12 shifts',None)
    teachers = [q for q in local if q.get('teaches_until',0)>w['tick']]
    if teachers:
        q = civic.choose(teachers,w,p)
        out['apprentice'] = (f"Study with {q['name']}, {q['role']}",q['id'])
    if p.get('lessons',0)>=3 and p.get('trained_role')!=p['role']:
        out['change_career'] = ('Qualify as '+p['trained_role'],p['trained_role'])
    if p.get('milestones'):
        out['remember'] = ('Revisit a personal milestone',None)


def act(w, people, p, a, target, speech, messages, events, links):
    pid, tick, town, c = p['id'], w['tick']+1, p['town'], w['community']
    if a in ('publish','letter','festival') and not speech:
        return 'No text supplied.'
    if a=='publish':
        if len(c['library'])>=60:
            return 'Library full.'
        field = max(range(3),key=lambda i:p['expertise'][i])
        c['library'][civic.uid(c)] = dict(kind=target,author=pid,tick=tick,town=town,
                                          text=speech,field=field,readers=0)
        events.append(f"{p['name']} published a {target} in {town}.")
        return events[-1]+' '+speech
    if a=='read_work':
        b = c['library'][target]
        b['readers'] += 1
        p.setdefault('read',[]).append(target)
        if b['kind']=='manual':
            p['expertise'][b['field']] += 1
        result = f"Read {b['kind']} by #{b['author']}: {b['text']}"
        civic.note(p,tick,result)
        return result
    if a=='festival':
        if len(c['customs'])>=16:
            return 'Calendar full.'
        c['customs'][civic.uid(c)] = dict(name=speech[:32],founder=pid,tick=tick,followers=[pid])
        p['custom'] = speech[:32]
        events.append(f"{p['name']} started the tradition of {speech[:32]}.")
        return events[-1]
    if a=='observe_custom':
        tradition = c['customs'][target]
        if pid not in tradition['followers']:
            tradition['followers'].append(pid)
        p['custom'] = tradition['name']
        return 'Observed '+p['custom']
    if a=='remember':
        return 'Remembered '+civic.choose(p['milestones'],w,p)['text']
    if a=='mentor':
        p['teaches_until'] = tick+12
        return 'Offered apprenticeships.'
    if a=='change_career':
        p.update(role=target,lessons=0)
        events.append(f"{p['name']} qualified as {target}.")
        return events[-1]
    q = people[target]
    if a=='letter':
        mail = q.setdefault('mail',[])
        mail.append(dict(author=pid,text=speech,tick=tick))
        del mail[:-3]
        detail = f"Letter from {p['name']} to {q['name']}: {speech}"
    elif a=='apprentice':
        field = max(range(3),key=lambda i:q['expertise'][i])
        p['expertise'][field] += 1 + int(districts.working(c['towns'].get(town,{'buildings':{}}),'School'))
        if p.get('trained_role')!=q['role']:
            p['lessons'] = 0
        p.update(mentor=target,trained_role=q['role'],lessons=p.get('lessons',0)+1)
        detail = f"{p['name']} trained with {q['name']} as {q['role']}."
        civic.reputation(q,'teaching',1)
    elif a=='sponsor':
        if p['food']<2 or q['food']>=7:
            return 'No transfer needed or available.'
        p['food'] -= 1
        q['food'] += 1
        detail = f"{p['name']} supported {q['name']} with food."
    elif a=='adopt_ward':
        if str(target) in c['guardians']:
            return 'Another offer arrived first.'
        c['guardians'][str(target)] = dict(adult=pid,until=tick+8)
        detail = f"{p['name']} offered to care for {q['name']}."
    else:
        del c['guardians'][str(pid)]
        p['guardian'] = target
        detail = f"{p['name']} accepted care from {q['name']}."
    links.append(dict(actor=pid,target=target,detail=detail))
    messages[target].append(detail)
    return detail


def finish(w,people,messages,events):
    c, tick = w['community'],w['tick']
    alive = {p['id'] for p in people if not p.get('died')}
    for k,o in list(c['guardians'].items()):
        if o['until']<=tick or o['adult'] not in alive or int(k) not in alive:
            del c['guardians'][k]
    for p in people:
        if p.get('guardian') not in alive:
            p.pop('guardian',None)
        if p.get('died'):
            for q in people:
                if q['id'] in alive and (q.get('parent')==p['id'] or p['id'] in q.get('children',[])):
                    civic.note(q,tick,f"{p['name']} died at age {p['age']}.")
        if p.get('born')==tick:
            parent = next(q for q in people if q['id']==p['parent'])
            if parent.get('custom'):
                civic.note(p,tick,'Family tradition: '+parent['custom'])
    for item in c['customs'].values():
        item['followers'] = [i for i in item['followers'] if i in alive]
        if tick>item['tick'] and (tick-item['tick'])%112==0 and item['followers']:
            events.append(f"Anniversary of {item['name']}, founded by #{item['founder']}.")
