"""Member proposals, invitations and renewable agreements for cooperative work."""
import civic

ACTIONS = {'invite','join_invitation','decline_invitation','charter','endorse','veto',
           'rotation','negotiate','extend_due','deny_extension','forgive_breach','campaign'}


def begin(w,people):
    w['community'].update(invitations={},resolutions=[])


def context(w,p):
    group = w['community']['groups'].get(p.get('guild'))
    if group and group.get('proposal'):
        m = group['proposal']
        yield f"Member proposal: {m['key']}={m['value']} until T{m['end']}."


def options(w,people,p,out,urgent):
    c, pid = w['community'],p['id']
    group = c['groups'].get(p.get('guild'))
    invitation = c['invitations'].get(str(pid))
    if invitation and not group:
        g = c['groups'][invitation['gid']]
        urgent['join_invitation'] = ('Join '+g['name']+' for '+g['task'],invitation['gid'])
        urgent['decline_invitation'] = ('Decline cooperative invitation',None)
    if group:
        candidates = [q for q in people if q['age']>=18 and not q.get('guild')
                      and q['town']==p['town'] and str(q['id']) not in c['invitations']]
        if candidates:
            q = civic.choose(candidates,w,p)
            out['invite'] = ('Invite '+q['name']+' to cooperative',q['id'])
        proposal = group.get('proposal')
        if not proposal:
            motions = [('task',d) for d in ('harvest','restore','generate') if group['task']!=d
                       and (d!='generate' or civic.demand(w))]
            motions += [('restricted',not group.get('restricted')),('dissolve',True)]
            key,value = civic.choose(motions,w,p)
            out['charter'] = (f"Propose {key}={value} for members",key+':'+str(value))
        elif pid in proposal['electorate'] and str(pid) not in proposal['votes']:
            for a in ('endorse','veto'):
                out[a] = (f"{a} {proposal['key']}={proposal['value']}",None)
        if str(pid) not in c['agreements'] and group['task']!='restore':
            out['rotation'] = (f"Volunteer for {group['task']} every four shifts, three times",None)
        council = c['councils'].get(p['town'])
        if council and council['candidates'] and group['coins']:
            candidate = civic.choose(council['candidates'],w,p)
            out['campaign'] = (f"Spend 1 group coin publicly backing #{candidate}",candidate)
    own = c['agreements'].get(str(pid))
    if own and own['status']=='promised' and own['issuer']!=pid and 'extension' not in own:
        out['negotiate'] = ('Ask for four extra shifts',None)
    for key,item in c['agreements'].items():
        if item['issuer']==pid and item.get('extension')=='requested':
            urgent['extend_due'] = ('Grant #'+key+' four more shifts',key)
            urgent['deny_extension'] = ('Keep deadline for #'+key,key)
            break
    for item in reversed(c['recent']):
        if item['issuer']==pid and item['pid']!=pid and item['status']=='broken' and not item.get('forgiven'):
            if any(q['id']==item['pid'] for q in people):
                out['forgive_breach'] = (f"Forgive #{item['pid']} for missing {item['task']}",f"{item['pid']}:{item['settled']}")
                break


def act(w,people,p,a,target,speech,messages,events,links):
    c,pid,tick = w['community'],p['id'],w['tick']+1
    group = c['groups'].get(p.get('guild'))
    key = str(pid)
    failed = 'The request is no longer available.'
    if a=='invite':
        if people[target].get('guild') or str(target) in c['invitations']:
            return failed
        c['invitations'][str(target)] = dict(gid=p['guild'],expires=tick+8)
        detail = f"{p['name']} invited #{target} to {group['name']}."
        messages[target].append(detail)
        links.append(dict(actor=pid,target=target,detail=detail))
        return detail
    if a in ('join_invitation','decline_invitation'):
        c['invitations'].pop(key,None)
        if a=='join_invitation':
            p['guild'] = target
            c['groups'][target]['members'].append(pid)
            return 'Accepted invitation to '+c['groups'][target]['name']
        return 'Declined invitation.'
    if a=='charter':
        if group.get('proposal'):
            return failed
        field,value = target.split(':')
        group['proposal'] = dict(author=pid,key=field,value=value if field=='task' else value=='True',
                                 electorate=group['members'][:],votes={key:True},end=tick+6)
        return 'Submitted '+target
    if a in ('endorse','veto'):
        group['proposal']['votes'][key] = a=='endorse'
        return 'Recorded '+a
    if a=='rotation':
        if key in c['agreements']:
            return failed
        c['agreements'][key] = dict(task=group['task'],issuer=pid,due=tick+4,start=tick,
                                    group=p['guild'],pay=0,status='promised',remaining=3)
        return 'Began three voluntary commitments. Withdraw at any time.'
    if a=='campaign':
        if not group['coins']:
            return failed
        group['coins'] -= 1
        w['treasury'] += 1
        text = f"{group['name']} backs #{target} for steward."
        c['board'].append(dict(author=pid,tick=tick,text=text,town=p['town']))
        return text
    if a=='negotiate':
        c['agreements'][key]['extension'] = 'requested'
        return 'Requested extension.'
    if a=='forgive_breach':
        for item in c['recent']:
            if f"{item['pid']}:{item['settled']}"==target and not item.get('forgiven'):
                item['forgiven'] = True
                civic.reputation(people[item['pid']],'reliability',2)
                return 'Forgave breach and restored reliability.'
        return failed
    item = c['agreements'].get(target)
    if not item or item['status']!='promised':
        return failed
    item['extension'] = a
    if a=='extend_due':
        item['due'] += 4
    messages[int(target)].append(f"Extension decision: {a}.")
    return 'Responded to extension request.'


def finish(w,people,messages,events):
    c,tick = w['community'],w['tick']
    living = {p['id']:p for p in people if not p.get('died')}
    for gid,g in list(c['groups'].items()):
        m = g.get('proposal')
        if not m or tick<m['end']:
            continue
        passed = sum(m['votes'].values())*2>len(m['electorate'])
        c['resolutions'].append(dict(m,group=g['name'],passed=passed))
        events.append(f"{g['name']} {'approved' if passed else 'rejected'} {m['key']}={m['value']}.")
        del g['proposal']
        if passed and m['key']=='dissolve':
            for i in g['members']:
                living[i].pop('guild',None)
            w['treasury'] += g['coins']
            del c['groups'][gid]
        elif passed:
            g[m['key']] = m['value']
    del c['resolutions'][:-24]
    for k,r in list(c['invitations'].items()):
        if r['expires']<=tick or r['gid'] not in c['groups'] or int(k) not in living or living[int(k)].get('guild'):
            del c['invitations'][k]
