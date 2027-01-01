"""Resident property, a local order book and peer credit. All orders are funded."""
import civic

ACTIONS = {'ask', 'bid', 'take_order', 'cancel_order', 'lend', 'borrow', 'repay',
           'bankrupt', 'open_shop', 'hire', 'work_shop', 'close_shop', 'save_coin', 'draw_coin'}


def begin(w, people):
    w['community'].update(orders={}, loans={}, shops={}, sales=[])


def context(w, p):
    c = w['community']
    loan = c['loans'].get(str(p['id']))
    if loan:
        yield f"Debt {loan['due_amount']} to #{loan['owner']} due T{loan['due']}."
    if p.get('savings'):
        yield f"Savings {p['savings']}."
    if p.get('career'):
        yield f"Career: {p['career']}, shifts {p.get('experience', 0)}."


def options(w, people, p, out, urgent):
    c, pid = w['community'], p['id']
    town, key = p['town'], str(pid)
    if p['coins']:
        out['save_coin'] = ('Deposit 1 coin in personal savings', None)
    if p.get('savings'):
        out['draw_coin'] = ('Withdraw 1 saved coin', None)
    own = next((k for k,v in c['orders'].items() if v['owner']==pid), None)
    if own:
        out['cancel_order'] = ('Cancel listing and recover escrow', own)
    else:
        if p['food'] >= 3:
            out['ask'] = ('Sell 2 rations. Set price 1–5 in speech', None)
        if p['coins']:
            out['bid'] = ('Bid for 2 rations. Set price 1–5 in speech', None)
        if p['coins'] >= 3:
            out['lend'] = ('Offer 3 coins for 4 back within 12 shifts', None)
    orders = [(k,v) for k,v in c['orders'].items() if v['town']==town and v['owner']!=pid]
    local = [(k,v) for k,v in orders if (v['kind']=='ask' and p['coins']>=v['price'] and p['food']<=5)
             or (v['kind']=='bid' and p['food']>=3)]
    if local:
        k, o = civic.choose(local,w,p)
        verb = 'Buy' if o['kind']=='ask' else 'Sell'
        out['take_order'] = (f"{verb} 2 food for {o['price']} coins with #{o['owner']}", k)
    if key in c['loans']:
        debt = c['loans'][key]
        if p['coins'] >= debt['due_amount']:
            urgent['repay'] = (f"Repay {debt['due_amount']} coins", None)
        elif w['tick'] >= debt['due']:
            urgent['bankrupt'] = ('Surrender cash and savings to settle default', None)
    elif p.get('credit_after',0) <= w['tick']:
        offer = civic.choose([k for k,v in orders if v['kind']=='lend'],w,p)
        if offer:
            out['borrow'] = ('Receive 3 coins. Owe 4 within 12 shifts',offer)
    shop = c['shops'].get(key)
    if not shop and p['coins'] >= 2:
        out['open_shop'] = ('Open bakery for 2 coins. Name in speech',None)
    if shop:
        out['close_shop'] = ('Close bakery and return payroll',None)
        if not shop['wage'] and p['coins']:
            out['hire'] = ('Fund one shift. Set wage 1–5 in speech',None)
    jobs = [(k,v) for k,v in c['shops'].items() if k!=key and v['town']==town and v['wage']]
    if jobs and p['energy']>=12 and w['stocks']['Orchards']>=3:
        k,v = civic.choose(jobs,w,p)
        out['work_shop'] = (f"Bake at {v['name']} for {v['wage']} coins, 12 energy",k)


def release(w, owner, order):
    if order['kind']=='ask':
        if owner:
            owner['food'] += 2
        else:
            w['food'] = min(w['pantry_capacity'],w['food']+2)
    elif owner:
        owner['coins'] += order['price']
    else:
        w['treasury'] += order['price']


def act(w, people, p, a, target, speech, messages, events, links):
    c, pid, tick = w['community'], p['id'], w['tick']+1
    key = str(pid)
    orders, shops, loans = c['orders'], c['shops'], c['loans']
    failed = 'Offer unavailable or insufficient funds. Nothing exchanged.'
    if a in ('ask','bid','hire') and speech not in ('1','2','3','4','5'):
        return 'No listing placed. Enter a price from 1 to 5.'
    if a in ('ask','bid','lend'):
        price = 3 if a=='lend' else int(speech)
        if a=='ask':
            if p['food'] < 3:
                return failed
            p['food'] -= 2
        else:
            if p['coins'] < price:
                return failed
            p['coins'] -= price
        orders[civic.uid(c)] = dict(kind=a, price=price, owner=pid, town=p['town'], expires=tick+12)
        return f"Listed {a} at {price} coins for 12 shifts."
    if a=='cancel_order':
        if target not in orders:
            return failed
        release(w,p,orders.pop(target))
        return 'Recovered order escrow.'
    if a in ('take_order','borrow'):
        o = orders.get(target)
        if not o:
            return failed
        other, price = people[o['owner']], o['price']
        if a=='borrow':
            p['coins'] += price
            loans[key] = dict(owner=other['id'], due=tick+12, due_amount=4)
            detail = f"#{pid} borrowed 3 coins from #{other['id']}."
        else:
            if o['kind']=='ask':
                if p['coins']<price or p['food']>5:
                    return failed
                p['coins'] -= price
                other['coins'] += price
                p['food'] += 2
            else:
                if p['food']<3:
                    return failed
                p['food'] -= 2
                other['food'] += 2
                p['coins'] += price
            c['sales'].append(dict(tick=tick, town=o['town'], price=price, maker=o['owner'], taker=pid))
            detail = f"#{pid} traded 2 rations with #{other['id']} at {price} coins."
        del orders[target]
        links.append(dict(actor=pid,target=other['id'],detail=detail))
        messages[other['id']].append(detail)
        return detail
    if a in ('repay','bankrupt'):
        loan = loans[key]
        due = loan['due_amount']
        if a=='repay' and p['coins']<due:
            return failed
        amount = min(due,p['coins']+p.get('savings',0))
        cash = min(p['coins'],amount)
        p['coins'] -= cash
        p['savings'] = p.get('savings',0)-(amount-cash)
        owner = people.get(loan['owner'])
        if owner:
            owner['coins'] += amount
            messages[owner['id']].append(f"#{pid} paid {amount} of {due} coins.")
        else:
            w['treasury'] += amount
        if amount<due:
            p['credit_after'] = tick+28
        civic.reputation(p,'credit',1 if amount==due else -3)
        del loans[key]
        return f"Debt settled. Paid {amount}, wrote off {due-amount}."
    if a in ('save_coin','draw_coin'):
        delta = 1 if a=='save_coin' else -1
        if p['coins']<delta or p.get('savings',0)+delta<0:
            return failed
        p['coins'] -= delta
        p['savings'] = p.get('savings',0)+delta
        return f"Savings balance {p['savings']}."
    if a=='open_shop':
        if p['coins']<2:
            return failed
        p['coins'] -= 2
        w['treasury'] += 2
        shops[key] = dict(name=speech[:32] or p['name']+' Bakery', town=p['town'], wage=0, shifts=0)
        events.append(f"{p['name']} opened {shops[key]['name']} in {p['town']}.")
        return events[-1]
    if a=='close_shop':
        p['coins'] += shops.pop(key)['wage']
        return 'Closed bakery.'
    if a=='hire':
        if p['coins']<int(speech):
            return failed
        p['coins'] -= int(speech)
        shops[key]['wage'] = int(speech)
        return 'Reserved payroll.'
    shop = shops.get(target)
    if not shop or not shop['wage'] or w['stocks']['Orchards']<3:
        return failed
    wage, shop['wage'] = shop['wage'], 0
    shop['shifts'] += 1
    w['stocks']['Orchards'] -= 3
    p['energy'] -= 12
    p['coins'] += wage
    p.update(career='Baker', experience=p.get('experience',0)+1)
    people[int(target)]['food'] += 3
    detail = f"#{pid} baked 3 rations for {shop['name']}, earned {wage} coins."
    messages[int(target)].append(detail)
    links.append(dict(actor=pid,target=int(target),detail=detail))
    return detail


def finish(w, people, messages, events):
    c = w['community']
    living = {p['id']:p for p in people if not p.get('died')}
    del c['sales'][:-48]
    for k,o in list(c['orders'].items()):
        if o['expires']<=w['tick'] or o['owner'] not in living:
            release(w,living.get(o['owner']),c['orders'].pop(k))
    for p in people:
        if not p.get('died'):
            continue
        pid = str(p['id'])
        heir = next((living[i] for i in p['children'] if i in living),None)
        funds = p.pop('savings',0)
        shop = c['shops'].pop(pid,None)
        if shop:
            if heir and str(heir['id']) not in c['shops']:
                c['shops'][str(heir['id'])] = shop
            else:
                funds += shop['wage']
        if heir:
            heir['coins'] += funds
        else:
            w['treasury'] += funds
        c['loans'].pop(pid,None)
        for loan in c['loans'].values():
            if loan['owner']==p['id']:
                loan['owner'] = heir['id'] if heir else 0
