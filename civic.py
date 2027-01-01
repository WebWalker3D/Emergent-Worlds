"""Voluntary civic actions. Bind every target before the work lottery.

All mutable records live in the existing historical world or resident frames.
Only the active window is kept in each new frame. Prior frames remain intact.
"""
import random

import commerce
import ecology
import districts
import council
import culture
import diplomacy
import associations

MODULES = (commerce, districts, council, culture, associations, diplomacy)
ACTIONS = {'organize', 'enroll', 'resign', 'notice', 'pledge', 'withdraw', 'fund', 'focus',
           'request', 'accept', 'refuse'}


def begin(w, people, version=2):
    if 'community' in w:
        return
    w['community'] = dict(version=version, since=w['tick'], groups={}, board=[], agreements={},
                          recent=[], sequence=0, outages=[], metrics={})
    for module in MODULES:
        module.begin(w, people)


def uid(c):
    c['sequence'] += 1
    return str(c['sequence'])


def note(p, tick, detail):
    memories = p.setdefault('milestones', [])
    memories.append(dict(tick=tick, text=detail[:180]))
    del memories[:-10]


def reputation(p, key, delta):
    scores = p.setdefault('reputation', {})
    scores[key] = max(-100, min(100, scores.get(key, 0) + delta))


def choose(rows, w, p):
    return rows[(w['tick'] + p['id']) % len(rows)] if rows else None


def duty(w):
    c = w['civ']
    if c['era'] >= 4 and c['power'] < 3 * demand(w):
        return 'generate'
    if w['food'] < 200:
        return 'harvest'
    if c['pollution'] >= 5 or c['soil'] < 90:
        return 'restore'
    return 'generate' if c['era'] >= 4 else 'harvest'


def demand(w):
    return (0, 0, 0, 0, 5, 9, 14)[w['civ']['era']]


def context(w, p):
    c = w['community']
    pid = p['id']
    parts = []
    if demand(w) and c['outages']:
        parts.append(f"Grid needs {demand(w)}/shift. Blackouts {sum(c['outages'])}/{len(c['outages'])} recent shifts.")
    if demand(w):
        parts.append(f"Demand {demand(w)} power. A shortfall costs each unprotected resident 3 energy.")
    active = c['agreements'].get(str(pid))
    if active:
        parts.append(f"Your {active['status']}: {active['task']} by T{active['due']}.")
    group = c['groups'].get(p.get('guild'))
    if group:
        parts.append(f"Your group {group['name']}: {group['task']}, funds {group['coins']}.")
    posts = [r for r in c['board'] if r['town'] == p['town'] or 'press' in w['civ']['known']]
    if posts:
        post = choose(posts, w, p)
        parts.append(f"Resident claim (unverified) #{post['author']}: {post['text']!r}")
    for module in MODULES:
        parts.extend(module.context(w, p))
    parts.extend(ecology.context(w,p))
    return ' '.join(parts)


def options(w, people, p, base):
    c = w['community']
    pid = p['id']
    key = str(pid)
    active = c['agreements'].get(key)
    group = c['groups'].get(p.get('guild'))
    task = group['task'] if group else duty(w)
    out = {}
    urgent = {}
    if active:
        if active['status'] == 'offered':
            urgent['accept'] = (f"Accept #{active['issuer']}'s {active['task']} request for {active['pay']} coin", None)
            urgent['refuse'] = ('Decline request', None)
        else:
            urgent['withdraw'] = ('Cancel your commitment openly', None)
    elif task in base:
        out['pledge'] = (f"Promise {task} within 4 shifts; voluntary", task)
    if not group:
        if len(c['groups']) < 24:
            out['organize'] = (f"Found a {task} cooperative; name in speech", task)
        other = choose([k for k,g in c['groups'].items() if not g.get('restricted')], w, p)
        if other:
            g = c['groups'][other]
            out['enroll'] = (f"Join {g['name']} ({g['task']})", other)
    else:
        out['resign'] = ('Leave your cooperative', p['guild'])
        if p['coins']:
            out['fund'] = ('Donate 1 coin to cooperative', p['guild'])
        eligible = [i for i in group['members'] if i != pid and str(i) not in c['agreements']]
        if eligible and group['coins']:
            target = choose(eligible, w, p)
            score = next(q for q in people if q['id']==target).get('reputation',{}).get('reliability',0)
            out['request'] = (f"Offer #{target} (reliability {score}) 1 group coin for {task}", target)
    out['notice'] = ('Post a public notice in speech', None)
    extra = {}
    for module in MODULES:
        module.options(w, people, p, extra, urgent)
    # A resident may deliberately focus next shift on one field.
    field = p.get('focus')
    if field:
        focused = {k:v for k,v in extra.items() if k in MODULES[field-1].ACTIONS}
        if focused:
            extra = focused
    topic = (w['tick']+pid) % (len(MODULES) if 'foreign' in w else len(MODULES)-1)
    out['focus'] = ('See more '+MODULES[topic].__name__+' choices next shift',topic+1)
    # Sample rotating invitations, never remove an existing survival or work option.
    keys = sorted(set(out)-{'focus'})
    random.Random(313 * pid + w['tick']).shuffle(keys)
    others = sorted(extra)
    random.Random(827 * pid + w['tick']).shuffle(others)
    return {'focus':out['focus'], **{k: out[k] for k in keys[:5]}, **{k: extra[k] for k in others[:3]}, **urgent}


def refund(w, item):
    if item['pay']:
        group = w['community']['groups'].get(item['group'])
        account = group if group else w
        account['coins' if group else 'treasury'] += item['pay']


def act(w, by_id, p, action, target, decision, messages, events, links):
    c = w['community']
    pid = p['id']
    key = str(pid)
    tick = w['tick'] + 1
    speech = ' '.join(decision.get('speech', '').split())[:100]
    if action in ('ask','bid','hire'):
        # Legacy decisions carried the price in speech.
        speech = decision.get('price', speech)
    groups = c['groups']
    agreements = c['agreements']
    group = groups.get(p.get('guild'))
    if action == 'focus':
        p['focus'] = target
        return 'Focused on '+MODULES[target-1].__name__+'.'
    if action == 'notice':
        if not speech:
            return 'Kept the notice blank.'
        c['board'].append(dict(tick=tick, author=pid, text=speech, town=p['town']))
        return 'Posted: ' + speech
    if action == 'organize':
        if len(groups) >= 24:
            return 'Cooperative register full.'
        gid = p['guild'] = uid(c)
        name = speech[:36] or f"{p['name']} Cooperative"
        groups[gid] = dict(name=name, founder=pid, members=[pid], task=target, coins=0, tick=tick)
        events.append(f"{p['name']} founded {name} for {target}.")
        return events[-1]
    if action == 'enroll':
        groups[target]['members'].append(pid)
        p['guild'] = target
        return 'Joined ' + groups[target]['name']
    if action == 'resign':
        group['members'].remove(pid)
        del p['guild']
        return 'Left ' + group['name']
    if action == 'fund':
        if not p['coins']:
            return 'No coin available.'
        p['coins'] -= 1
        group['coins'] += 1
        reputation(p, 'generosity', 1)
        return 'Donated 1 coin.'
    if action in ('request', 'pledge'):
        other = target if action == 'request' else pid
        paid = action == 'request'
        if str(other) in agreements or (paid and (not group['coins'] or other not in group['members'])):
            return 'Offer no longer available. Nothing reserved.'
        if paid:
            group['coins'] -= 1
        task = group['task'] if paid else target
        agreements[str(other)] = dict(task=task, issuer=pid, due=tick+4, start=tick,
                                     group=p.get('guild'), pay=int(paid),
                                     status='offered' if paid else 'promised')
        detail = f"#{pid} {'offered 1 coin to #' + str(other) if paid else 'pledged'}: {task} by T{tick+4}."
        if paid:
            messages[other].append(detail)
            links.append(dict(actor=pid, target=other, detail=detail))
        return detail
    if action == 'accept':
        agreements[key].update(status='promised', due=tick+4, start=tick)
        return 'Accepted work agreement.'
    if action in ('withdraw', 'refuse'):
        item = agreements.pop(key)
        refund(w, item)
        if action == 'withdraw':
            reputation(p, 'reliability', -1)
        return 'Closed agreement and released any escrow.'
    for module in MODULES:
        if action in module.ACTIONS:
            return module.act(w, by_id, p, action, target, speech, messages, events, links)
    raise ValueError(action)


def record(w, p, action, before, result, messages):
    """Use settled deltas, including fallback actions. A promise alone never counts."""
    c = w['community']
    key = str(p['id'])
    contract = c['agreements'].get(key)
    tick = w['tick'] + 1
    if action == 'local_generate':
        action = 'generate'
    if action != 'focus':
        p.pop('focus',None)
    if action in ('found', 'organize', 'raise', 'launch', 'apply', 'pledge', 'accept'):
        note(p, tick, result)
    if action == 'generate':
        g = c['councils'].get(p['town'])
        if g and g['grid_pay'] and g['funds'] and w['civ']['power']>before[0]:
            g['funds'] -= 1
            p['coins'] += 1
            messages[p['id']].append('Earned municipal grid wage.')
        c['metrics']['generated'] += max(0, w['civ']['power'] - before[0])
    if not contract or contract['status'] != 'promised' or contract['task'] != action:
        return
    if action == 'generate':
        success = w['civ']['power'] > before[0]
    elif action == 'harvest':
        success = w['stocks']['Orchards'] < before[1]
    else:
        success = w['civ']['soil'] > before[2] or w['civ']['pollution'] < before[3]
    if success:
        contract.update(status='fulfilled', settled=tick)
        p['coins'] += contract['pay']
        reputation(p, 'reliability', 2)
        messages[p['id']].append('Fulfilled ' + action + ' commitment.')
        note(p, tick, messages[p['id']][-1])


def finish(w, people, messages, events):
    c = w['community']
    tick = w['tick']
    alive = {p['id']: p for p in people if not p.get('died')}
    for key, item in list(c['agreements'].items()):
        pid = int(key)
        if item['status'] != 'fulfilled':
            if pid in alive and item['due'] > tick:
                continue
            refund(w, item)
            if pid in alive and item['status'] == 'promised':
                reputation(alive[pid], 'reliability', -2)
                item['status'] = 'broken'
            else:
                item['status'] = 'expired'
        detail = f"#{pid} {item['task']} agreement {item['status']} at T{tick}."
        for who in {pid, item['issuer']}:
            if who in alive:
                messages[who].append(detail)
        c['recent'].append(dict(item, pid=pid, settled=tick))
        if item.get('remaining',1)>1 and pid in alive and alive[pid].get('guild')==item['group']:
            c['agreements'][key] = dict(task=item['task'],issuer=pid,due=tick+4,start=tick,
                                        group=item['group'],pay=0,status='promised',
                                        remaining=item['remaining']-1)
        else:
            del c['agreements'][key]
    del c['recent'][:-30]
    for gid, group in list(c['groups'].items()):
        group['members'] = [i for i in group['members'] if i in alive]
        if not group['members']:
            w['treasury'] += group['coins']
            del c['groups'][gid]
    c['board'] = [post for post in c['board'][-24:] if tick-post['tick'] < 12]
    c['outages'] = (c['outages'] + [int(bool(w['civ']['shortage']))])[-12:]
    for module in MODULES:
        module.finish(w, people, messages, events)
    if w.get('information')=='local':
        import knowledge
        knowledge.observe(w,people)
