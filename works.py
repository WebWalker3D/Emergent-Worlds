"""Public workshops, journals and communication. Carry a bounded reading copy
in settlement. Each revision and encounter also has a permanent archival entry.
Catalog identifiers and authored content are data, never executable instructions.
"""
import civic

DOMAINS = ('arts', 'news', 'education', 'communications', 'legacy')
KINDS = {
    'arts': 'fiction poem memoir essay philosophy lyrics composition painting sculpture theater story design children artifact',
    'news': 'report interview investigation opinion debate rumor gossip propaganda correction fact-check',
    'education': 'curriculum textbook paper experiment lecture',
    'communications': 'bulletin post webpage service',
    'legacy': 'biography genealogy chronicle memorial monument street building award capsule',
}
VENUES = {
    'arts': 'gallery stage',
    'news': 'newspaper editorial',
    'education': 'school university laboratory library',
    'communications': 'post-office telegraph telephone radio television website network',
    'legacy': 'museum society',
}
# Only prospective specializations require personal training. Historic
# industrial processes and the civilization's technology register stay intact.
METHODS = {
    'canals': ('irrigate orchards +6', 'Orchards', 420, 6),
    'sanitation': ('filter pollution -4', 'pollution', 0, -4),
    'clean': ('collect renewable power +5', 'power', 500, 5),
}
GATES = dict(newspaper='press', university='schools', telegraph='grid',
             telephone='grid', radio='grid', television='chips',
             website='computer', network='computer', webpage='computer', post='computer')
ELECTRIC = {'telegraph', 'telephone', 'radio', 'television', 'website', 'network', 'webpage', 'post'}
DELAYS = {'post-office': 4, 'telegraph': 2, 'telephone': 1}
MAX_ACTIVE = 96
MAX_TEXT = 460


def _allowed(w, kind):
    return ((kind not in GATES or GATES[kind] in w['civ']['known'])
            and (kind not in ELECTRIC or w['civ']['power'] > 0))


def _catalog(w):
    return w['agency'].get('works', {}).get('catalog', {})


def _visible(w, p, book):
    if p['id'] in (book['owner'], book.get('editor')):
        return True
    if not book.get('published') or w['tick'] < book.get('opens', 0):
        return False
    if not _allowed(w, book['kind']):
        return False
    outlet = _catalog(w).get(book.get('outlet'))
    if outlet and not _allowed(w, outlet['kind']):
        return False
    if book['town'] == p['town']:
        return True
    if book.get('venue'):
        return book['kind'] in ELECTRIC or book['kind'] == 'post-office'
    return bool(outlet and outlet['kind'] in ELECTRIC or
                book['kind'] in ELECTRIC or
                'press' in w['civ']['known'] and book['domain'] in ('education', 'news'))


def _shelf(w, p, domain, venues=False):
    return [b for b in _catalog(w).values() if b['domain'] == domain
            and bool(b.get('venue')) == venues and _visible(w, p, b)]


def _current(p, shelf, domain, venues=False):
    selected = p.get('outlets' if venues else 'folio', {}).get(domain)
    return next((b for b in shelf if b['id'] == selected), shelf[-1] if shelf else None)


def _select(p, book):
    p.setdefault('outlets' if book.get('venue') else 'folio', {})[book['domain']] = book['id']


def _record(w, p, b, kind, text, **extra):
    entry = dict(id=b['id'], author=p['id'], kind=kind, text=text, tick=w['tick']+1,
                 domain=b['domain'], town=p['town'], title=b['title'], revision=b['revision'],
                 published=bool(b.get('published')), **extra)
    if b.get('opens'):
        entry['opens']=b['opens']
    if b.get('ref'):
        entry['ref'] = b['ref']
    if b.get('outlet'):
        entry['outlet'] = b['outlet']
    w['agency'].setdefault('entries', []).append(entry)


def _new(w, p, domain, kind, title, **extra):
    store = w['agency'].setdefault('works', {})
    catalog = store.setdefault('catalog', {})
    store['seq'] = store.get('seq', 0) + 1
    key = 'work'+str(store['seq'])
    book = catalog[key] = dict(id=key, author=p['id'], owner=p['id'], town=p['town'],
                               kind=kind, domain=domain, title=title, tick=w['tick']+1,
                               revision=0, text='', **extra)
    _select(p, book)
    _record(w, p, book, kind, book['text'] or title)
    return book


def _full(w, domain):
    return sum(b['domain'] == domain for b in _catalog(w).values()) >= MAX_ACTIVE


def _receipt(p, b):
    return p.get('reading', {}).get(b['domain']) == [b['id'], b['revision']]


def _fee(w, b):
    return _catalog(w).get(b.get('outlet'), {}).get('fee', 0)


def _target(b):
    return b['id'] + '/' + str(b['revision'])


def _next(shelf, b):
    return shelf[(shelf.index(b)+1) % len(shelf)]


def context(w, p, domain):
    if domain not in DOMAINS:
        return ''
    notes = []
    if domain == 'news' and p.get('interview'):
        notes.append('Question '+repr(p['interview']['question'])[:90])
    if domain == 'news' and p.get('_source'):
        notes.append('Confidential claim (unverified) '+repr(p['_source']['text'])[:80])
    if domain == 'education' and p.get('techniques'):
        notes.append('Training ' + ', '.join(p['techniques']))
    for venues in (False, True):
        book = _current(p, _shelf(w, p, domain, venues), domain, venues)
        if not book:
            continue
        state = 'published' if book.get('published') else 'workshop'
        notes.append(f"{book['id']} {state} {book['kind']} {book['title']!r} by #{book['author']}")
        if 'score' in book:
            notes.append(f"Reader credibility {book['score']:+d}")
        if book.get('review'):
            notes.append('Review '+repr(book['review']['text'])[:52])
        if book['text'] and (venues or _receipt(p, book) or p['id'] in (book['owner'], book.get('editor'))):
            notes.append('Authored view '+repr(book['text'][-82:]))
    return ' '.join(notes)[:250]


def options(w, people, p, domain):
    if domain not in DOMAINS or p['age'] < 6:
        return {}
    out = {}

    def add(key, description, target=None):
        out['w_'+key] = (description, target)

    pid = p['id']
    adult = p['age'] >= 18
    shelf = _shelf(w, p, domain)
    venues = _shelf(w, p, domain, True)
    b, v = _current(p, shelf, domain), _current(p, venues, domain, True)
    contact = p.get('contact')
    q = next((r for r in people if r['id'] == contact and r['id'] != pid and not r.get('died')), None) if contact else None
    if len(shelf)>1:
        nxt = _next(shelf, b)
        add('browse', 'Inspect '+nxt['title'], nxt['id'])
    if len(venues)>1:
        nxt = _next(venues, v)
        add('visit', 'Inspect '+nxt['title'], nxt['id'])
    if not _full(w, domain):
        kinds = ' '.join(k for k in KINDS[domain].split() if _allowed(w, k))
        add('start', 'Start workshop. speech "kind: title" from '+kinds, domain)
        if adult and p['coins'] and not any(r['owner']==pid for r in venues):
            types = ' '.join(k for k in VENUES[domain].split() if _allowed(w, k))
            add('found', 'Open for 1 coin. speech "kind: name" from '+types, domain)
    managing = p.get('managing') == domain and v and v['owner']==pid
    if v and v['owner']==pid and not managing:
        add('manage','Inspect and manage venue finances and editorial access',_target(v))
    if managing:
        add('return','Return to creative work',_target(v))
        add('charter', 'Set venue rules or editorial position in speech', _target(v))
        add('fee', 'Set reader/service fee in speech 0–9 coins', _target(v))
        if q and q['age'] >= 18:
            add('invite', f"Authorize #{contact} to publish here", _target(v)+'/'+str(contact))
        if v.get('editor'):
            add('remove', 'Revoke venue publishing authority', _target(v))
        return out
    if b:
        key = _target(b)
        owner = b['owner']==pid
        if not b.get('published'):
            if len(b['text']) + 1 < MAX_TEXT:
                add('append', 'Add original content in speech', key)
            if b['text']:
                add('revise', 'Replace draft with speech', key)
                if owner:
                    add('publish', 'Publish independently', key)
                    if v and pid in (v['owner'], v.get('editor')):
                        add('issue', 'Publish via '+v['title'], key+'/'+_target(v))
            if owner and q:
                add('collaborate', f"Allow #{contact} to contribute", key+'/'+str(contact))
            if owner and b.get('editor'):
                add('end_collaboration', 'Revoke editing permission', key)
        else:
            fee = _fee(w,b)
            if p['coins']>=fee and (not owner or pid!=b['author']):
                add('read', f"Read for {fee} coin(s)", key+'/'+str(fee))
            if _receipt(p,b) and not owner:
                add('review', 'Critique in speech. Optional + or - prefix rates credibility', key)
                if domain=='news' and not _full(w,domain):
                    add('repeat', 'Repeat as attributed rumor in speech', key)
                    add('check', 'Publish evidence or correction in speech', key)
            if owner:
                add('perform', 'Perform or exhibit here', key)
                add('sell', 'List price 1–9 coins in speech, 0 cancels', key)
                if q:
                    add('give', f"Gift to #{contact}", key+'/'+str(contact))
                add('preserve', 'Retire to public archive permanently', key)
            elif b.get('price') and p['coins']>=b['price']:
                add('buy', f"Buy for {b['price']} coins", key+'/'+str(b['price']))
        if owner:
            add('destroy', 'Destroy owned copy. History remains', key)
    if domain=='education':
        if (b and b['owner']==pid and not b.get('published') and p.get('techniques')
                and b['kind'] in ('textbook','paper','lecture')):
            add('document','Teach in draft. speech '+', '.join(p['techniques']), _target(b))
        for tech,(description,*_) in METHODS.items():
            if tech not in w['civ']['known']:
                continue
            if tech in p.get('techniques',[]):
                if p['energy']>=8:
                    add('practice_'+tech, description+' for 8 energy', tech)
            elif w['wood'] and p['energy']>=8:
                add('experiment_'+tech, 'Test '+tech+' method for 1 timber, 8 energy', tech)
    if domain=='news' and q and q['town']==p['town']:
        add('private_tip', f"Confide tip to #{contact} in speech", str(contact))
        add('interview', f"Public question to #{contact} in speech", str(contact))
    if domain=='news' and p.get('interview'):
        add('answer','Answer public question in speech', p['interview']['id'])
    if domain=='communications' and q and v and v['kind'] in DELAYS and p['coins']>=v.get('fee',0):
        add('send', f"Send public text to #{contact} via {v['kind']}, {DELAYS[v['kind']]} shifts, {v.get('fee',0)} coins",
            _target(v)+'/'+str(contact))
    return out


def _write(w, p, item, text, kind):
    item['revision'] += 1
    _record(w, p, item, kind, text)


def _transfer(b, q):
    b['owner'] = q['id']
    b.pop('price', None)
    b.pop('editor', None)


def _method(w, p, action, tech):
    if not _allowed_method(w, tech) or p['energy']<8:
        return 'Blocked: method or energy unavailable.'
    if action.startswith('w_experiment_'):
        if w['wood']<1:
            return 'Blocked: no timber.'
        w['wood'] -= 1
        p['energy'] -= 8
        p.setdefault('techniques',[]).append(tech)
        return 'Developed practical '+tech+' technique with one timber and eight energy.'
    change, resource, cap, delta = METHODS[tech]
    stock = w['stocks'] if resource=='Orchards' else w['civ']
    if tech not in p.get('techniques',[]) or stock[resource]==cap:
        return 'Blocked: missing training or no room.'
    before = stock[resource]
    stock[resource] = (min if delta>0 else max)(before+delta, cap)
    p['energy'] -= 8
    return f"Applied {tech} training. {resource} {before} to {stock[resource]} for 8 energy."


def _allowed_method(w, tech):
    return tech in METHODS and tech in w['civ']['known']


def _correspond(w, p, q, text, kind, messages, links):
    if not q or p['town']!=q['town']:
        return 'Blocked: person no longer here.'
    if kind=='private_tip':
        q['_source'] = dict(author=p['id'], tick=w['tick']+1, text=text)
        return 'Sent a confidential tip.'
    if _full(w, 'news'):
        return 'Blocked: reading room full.'
    b = _new(w, p, 'news', 'interview', 'Question for #'+str(q['id']), published=w['tick']+1)
    q['interview'] = dict(id=b['id'], question=text, asker=p['id'])
    b['text'] = text
    _write(w, p, b, text, 'question')
    detail = f"#{p['id']} asked #{q['id']}: {text}"
    links.append(dict(actor=p['id'],target=q['id'],detail=detail))
    messages[q['id']].append(detail)
    return detail


def _relay(w, p, book, action, text):
    if _full(w,'news'):
        return 'Blocked: reading room full.'
    kind = 'rumor' if action=='w_repeat' else 'fact-check'
    response = _new(w,p,'news',kind,kind+' on '+book['id'],published=w['tick']+1,ref=book['id'])
    response['text'] = text
    _write(w,p,response,text,kind)
    return f"Published {kind} on {book['id']} by #{book['author']}: {text}"


def act(w, by_id, p, action, target, decision, messages, events, links):
    """Targets were bound in the preflight menu. Recheck mutable conditions
    after earlier actions, especially title, editorial rights, prices and cash.
    """
    tick, pid = w['tick']+1, p['id']
    text = ' '.join((decision.get('speech') or '').split())[:115]
    catalog = _catalog(w)
    verb = action[2:]
    if verb in ('start','found','append','revise','review','repeat','check','charter',
                'private_tip','interview','answer','send') and not text:
        return 'Blocked: supply original text.'
    if verb in ('fee','sell') and text not in tuple('0123456789'):
        return 'Blocked: enter a single digit.'
    if verb in ('start','found'):
        domain = target
        venue = verb=='found'
        kind, _, title = text.partition(':')
        kind, title = kind.strip().lower(), title.strip()[:48]
        if kind not in (VENUES if venue else KINDS)[domain].split() or not title:
            return 'Blocked: use an offered kind, colon and title.'
        if _full(w,domain) or not _allowed(w,kind):
            return 'Blocked: room, power or technology unavailable.'
        if venue:
            if p['coins']<1:
                return 'Blocked: no coin.'
            p['coins'] -= 1
            w['treasury'] += 1
        if kind in ('monument','building','street'):
            if w['stone']<1:
                return 'Blocked: needs one stone.'
            w['stone'] -= 1
        b = _new(w,p,domain,kind,title,**(dict(venue=True,published=tick) if venue else {}))
        if venue:
            events.append(f"{p['name']} opened {kind} {title} in {p['town']}.")
        return f"Created {kind} {title} ({b['id']})."
    if verb.startswith(('experiment_', 'practice_')):
        return _method(w,p,action,target)
    if verb in ('interview','private_tip'):
        return _correspond(w,p,by_id.get(int(target)),text,verb,messages,links)
    key, *args = target.split('/')
    b = catalog.get(key)
    if not b or not _visible(w,p,b):
        return 'Blocked: no longer accessible.'
    if verb in ('browse','visit'):
        _select(p,b)
        return f"Inspected {b['kind']} {b['title']} in {b['town']}."
    if verb=='answer':
        question = p.get('interview',{})
        if question.get('id')!=key:
            return 'Blocked: question changed.'
        del p['interview']
        b['text'] += f" / #{pid}: {text}"
        _write(w,p,b,text,'answer')
        if question['asker'] in messages:
            messages[question['asker']].append(f"#{pid} answered: {text}")
        return 'Answered '+key+': '+text
    if b['revision']!=int(args[0]):
        return 'Blocked: terms changed. Inspect again.'
    owner = b['owner']==pid
    if verb in ('charter','fee','sell','invite','remove','end_collaboration','collaborate',
                'publish','issue','perform','give','preserve','destroy') and not owner:
        return 'Blocked: no longer owner.'
    if verb=='manage':
        p['managing'] = b['domain']
        return f"Inspected {key}, fee {b.get('fee',0)}, editor {b.get('editor','none')}."
    if verb=='return':
        p.pop('managing',None)
        return 'Closed venue register.'
    if verb in ('charter','fee','sell','invite','remove','end_collaboration','collaborate'):
        if verb=='charter':
            b['text'] = text
        elif verb in ('fee','sell'):
            b['fee' if verb=='fee' else 'price'] = int(text)
        elif verb in ('invite','collaborate'):
            b['editor'] = int(args[1])
            text = f"#{pid} invited #{b['editor']} to contribute to {key}."
            messages[b['editor']].append(text)
        else:
            b.pop('editor',None)
            text = 'Publishing permission revoked.'
        _write(w,p,b,text,verb)
        return f"{key} {verb}: {text}"
    if verb in ('append','revise') or verb=='document':
        if b.get('published') or pid not in (b['owner'],b.get('editor')):
            return 'Blocked: editing closed.'
        if verb=='document':
            if text not in p.get('techniques', []):
                return 'Blocked: select a personally tested or learned technique.'
            b['technique'] = text
            text = 'Documented practical '+text+' training.'
        else:
            prefix = b['text']+' ' if verb=='append' and b['text'] else ''
            text = text[:MAX_TEXT-len(prefix)]
            if not text:
                return 'Blocked: workshop draft full.'
            b['text'] = prefix + text
            if pid!=b['author'] and pid not in b.get('contributors',[]):
                b.setdefault('contributors',[]).append(pid)
        _write(w,p,b,text,verb)
        return f"{key} revision {b['revision']} saved."
    if verb in ('publish','issue'):
        if b.get('published') or not b['text']:
            return 'Blocked: needs an unpublished draft.'
        if verb=='issue':
            v = catalog.get(args[1])
            if (not v or pid not in (v['owner'],v.get('editor')) or
                    v['revision']!=int(args[2]) or not _allowed(w,v['kind'])):
                return 'Blocked: issue permission or service changed.'
            b['outlet'] = v['id']
        b['published'] = tick
        if b['kind']=='capsule':
            b['opens'] = tick+112
        _write(w,p,b,b['text'],verb)
        events.append(f"{p['name']} published {b['title']} ({key}).")
        return events[-1]
    if verb in ('read','send'):
        site = b if verb=='send' else catalog.get(b.get('outlet'),{})
        fee = site.get('fee',0)
        if p['coins']<fee or fee and site.get('owner') not in by_id:
            return 'Blocked: fee unavailable.'
        if verb=='read' and fee!=int(args[1]):
            return 'Blocked: fee changed.'
        if verb=='send':
            mail = w['agency']['works'].setdefault('mail',[])
            if not _allowed(w,b['kind']) or len(mail)>=256:
                return 'Blocked: service unavailable.'
            delay = DELAYS[b['kind']]
            mail.append(dict(sender=pid,recipient=int(args[1]),due=tick+delay,text=text,via=key))
            _record(w,p,b,'dispatch',text,recipient=int(args[1]),due=tick+delay)
            result = f"Sent {key} message, delivery T{tick+delay}."
        else:
            _select(p,b)
            p.setdefault('reading',{})[b['domain']] = [key,b['revision']]
            b['readers'] = b.get('readers',0)+1
            _record(w,p,b,'read','Read '+key)
            tech = b.get('technique')
            if tech and tech not in p.get('techniques',[]):
                p.setdefault('techniques',[]).append(tech)
                p['expertise'][2] += 1
            result = f"Read {b['kind']} {key} by #{b['author']} (authored view): {b['text'][:106]}"
            civic.note(p,tick,result)
        if fee:
            p['coins'] -= fee
            by_id[site['owner']]['coins'] += fee
        return result+f" Fee {fee}."
    if verb in ('review','repeat','check'):
        if not _receipt(p,b):
            return 'Blocked: read current version first.'
        if verb!='review':
            return _relay(w,p,b,action,text)
        # A reader may file a signed rating once per active work, never
        # granting automatic truth to an endorsed account.
        ratings = b.get('ratings',[])
        if (pid!=b['author'] and pid not in ratings and len(ratings)<32
                and text[0] in '+-' and len(text)>1):
            delta = 1 if text[0]=='+' else -1
            b.setdefault('ratings',[]).append(pid)
            b['score'] = b.get('score',0)+delta
            if b['author'] in by_id:
                civic.reputation(by_id[b['author']],'credibility',delta)
            venue = catalog.get(b.get('outlet'))
            if venue:
                venue['score'] = venue.get('score',0)+delta
        _record(w,p,b,'review',text)
        b['review'] = dict(author=pid,text=text,tick=tick)
        if b['author'] in messages:
            messages[b['author']].append(f"#{pid} on {key}: {text}")
        return 'Reviewed '+key+': '+text
    if verb=='perform':
        b['exhibited'] = tick
        b['town'] = p['town']
        _record(w,p,b,'perform',b['text'])
        events.append(f"{p['name']} presented {b['title']} at {p['town']}.")
        return events[-1]
    if verb in ('buy','give'):
        buyer = p if verb=='buy' else by_id[int(args[1])]
        seller = by_id.get(b['owner'])
        price = int(args[1]) if verb=='buy' else 0
        if not seller or buyer['coins']<price or (price and price!=b.get('price')):
            return 'Blocked: transaction no longer available.'
        seller['coins'] += price
        buyer['coins'] -= price
        _transfer(b,buyer)
        b['town'] = buyer['town']
        _select(buyer,b)
        detail = f"#{seller['id']} transferred {key} to #{buyer['id']} for {price}."
        _write(w,p,b,detail,verb)
        links.append(dict(actor=seller['id'],target=buyer['id'],detail=detail))
        messages[buyer['id'] if owner else seller['id']].append(detail)
        return detail
    if verb in ('destroy','preserve'):
        _record(w,p,b,verb,b['text'])
        del catalog[key]
        return f"{key} {'archived' if verb=='preserve' else 'destroyed'}."
    return 'Blocked: unknown work action.'


def finish(w, people, messages, events):
    store = w['agency'].get('works')
    if not store:
        return
    from households import heir_id
    tick = w['tick']
    alive = {p['id']:p for p in people if not p.get('died')}
    dead = {p['id']:p for p in people if p.get('died')}
    for letter in list(store.get('mail',[])):
        if letter['due']>tick:
            continue
        store['mail'].remove(letter)
        recipient = alive.get(letter['recipient'])
        detail = 'Recipient deceased. No delivery.'
        if recipient:
            detail = f"Received via {letter['via']} from #{letter['sender']} (claim): {letter['text']}"
            messages[recipient['id']].append(detail)
            civic.note(recipient,tick,detail)
        w['agency']['entries'].append(dict(id=letter['via'],author=letter['sender'],kind='delivery',
            text=detail,tick=tick,domain='communications',recipient=letter['recipient'],published=True))
    for key,b in list(store['catalog'].items()):
        if b.get('editor') not in alive:
            b.pop('editor',None)
        if b.get('opens')==tick:
            events.append(f"Time capsule {key} opened: {b['title']}.")
        if b['domain']=='legacy' and b.get('published') and (tick-b['published'])%112==0 and tick>b['published']:
            events.append(f"Anniversary of {b['title']} by #{b['author']}.")
        if b['owner'] not in dead:
            continue
        deceased = dead[b['owner']]
        heir = alive.get(heir_id(deceased,alive))
        if heir:
            _transfer(b,heir)
            detail = f"#{heir['id']} inherited {b['title']} ({key})."
            messages[heir['id']].append(detail)
        else:
            # No invented successor. Published works become public reading
            # copies; vacant outlets close and drafts remain in the archive.
            if b.get('venue') or not b.get('published'):
                del store['catalog'][key]
                detail = f"{key} closed without an heir."
            else:
                b.update(owner=None,price=0)
                detail = f"{key} became a public reading copy."
        w['agency']['entries'].append(dict(id=key,author=deceased['id'],kind='estate',
            text=detail,tick=tick,domain=b['domain'],published=bool(b.get('published'))))
