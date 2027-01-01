"""Voluntary archive reading. Use only the dated, public projection of settled history."""
import re

DOMAINS=('history',)
TOPICS={'all':'All records','person':'Public identities','death':'Memorials',
        'family':'Genealogy','project':'Infrastructure & contributors','technology':'Inventions',
        'government':'Elections, laws & policies','crisis':'Disasters, shortages, recovery',
        'publication':'Authored accounts','testimony':'Public statements'}
PAGE=3
SAVED=8


def options(w,people,p,domain):
    out={'r_'+k:(v,None) for k,v in TOPICS.items()}
    page=p.get('_reading',{})
    for i,r in enumerate(page.get('records',[]),1):
        out['r_keep'+str(i)]=(f"Retain R{r['id']} for citation",str(r['id']))
    if page.get('more'):
        out['r_more']=('Next page',None)
    if page.get('offset'):
        out['r_back']=('Previous page',None)
    if page:
        out['r_close']=('Close records',None)
    if p.get('_sources'):
        out['r_forget']=('Forget saved record ID in speech',None)
        out['r_discuss']=('Discuss publicly in speech: Rnumber then your interpretation',None)
        out['r_challenge']=('Challenge publicly in speech: Rnumber then your objection',None)
    return out


def describe(r):
    person=f" #{r['pid']}" if r.get('pid') else ''
    return f"R{r['id']} T{r['tick']} {r['kind']}{person} {r['subject']}: {r['text']}"[:166]


def context(w,p,domain):
    page=p.get('_reading',{})
    return ('Optional search in speech: #residentID, subject words, Tturn or Rrecord. '
            'Blank browses oldest first. Publications and testimony are claims. '+
            ' '.join(describe(r) for r in page.get('records',[]))+
            (' No matches.' if page and not page['records'] else ''))


def select(db,topic,query,end,cursor=0,back=False):
    clauses=['tick<=?', 'id<?' if back else 'id>?']
    params=[end,cursor]
    if topic!='all':
        if topic not in TOPICS:
            raise ValueError('Unknown record class')
        clauses.append('kind=?')
        params.append(topic)
    for token in query.split()[:5]:
        if re.fullmatch(r'[#rRtT]?[0-9]{1,14}',token):
            field={'r':'id','t':'tick'}.get(token[0].lower(),'pid')
            if field=='pid' and topic=='family':
                clauses.append('(pid=? OR subject=?)')
                params.append(int(token.lstrip('#')))
                params.append(str(params[-1]))
                continue
            clauses.append(field+'=?')
            params.append(int(token.lstrip('#rRtT')))
        else:
            clauses.append("instr(lower(subject||' '||text),lower(?))>0")
            params.append(token[:40])
    sql='SELECT id,tick,kind,pid,subject,text FROM public_records WHERE '+' AND '.join(clauses)
    rows=[dict(row) for row in db.execute(sql+' ORDER BY id '+('DESC' if back else 'ASC')+' LIMIT ?',(*params,PAGE+1))]
    return (list(reversed(rows[:PAGE])) if back else rows[:PAGE]),len(rows)>PAGE


def settle(db,w,people,effects):
    for p in people:
        query=p.pop('_lookup',None)
        if not query:
            continue
        rows,more=select(db,query['topic'],query['text'],query['end'],query['cursor'],query['back'])
        query.update(records=rows,more=more or query['back'])
        p['_reading']=query
        effects[p['id']]+=f' Consulted {len(rows)} public records.'


def saved(p,value):
    return next((r for r in p.get('_sources',[]) if value.upper()=='R'+str(r['id'])),None)


def act(w,by_id,p,a,target,d,messages,events,links):
    text=d.get('speech','').strip()[:100]
    key=a[2:]
    if key in TOPICS:
        p['_lookup']=dict(topic=key,text=text,end=w['tick'],offset=0,cursor=0,back=False)
        return 'Searched public history.'
    if key in ('more','back'):
        prior=p['_reading']
        back=key=='back'
        p['_lookup']=dict(topic=prior['topic'],text=prior['text'],end=prior['end'],
                          offset=prior['offset']+(-1 if back else 1),back=back,
                          cursor=prior['records'][0 if back else -1]['id'])
        return 'Turned the archive page.'
    if key=='close':
        p.pop('_reading')
        return 'Closed the reading desk.'
    if key.startswith('keep'):
        row=next(r for r in p['_reading']['records'] if str(r['id'])==target)
        sources=p.setdefault('_sources',[])
        if row in sources:
            return 'Blocked: already retained.'
        if len(sources)>=SAVED:
            return 'Blocked: eight sources saved. Forget one first.'
        sources.append(row)
        return 'Retained a public record for later use.'
    ref,_,comment=text.partition(' ')
    row=saved(p,ref)
    if not row:
        return 'Blocked: cite a retained record.'
    if key=='forget':
        p['_sources'].remove(row)
        return 'Removed a saved reference.'
    if not comment:
        return 'Blocked: no statement.'
    kind='Objection' if key=='challenge' else 'Interpretation'
    statement=f"{kind} of R{row['id']}: {comment}"
    w['community']['board'].append(dict(tick=w['tick']+1,author=p['id'],text=statement,town=p['town'],source=row))
    return 'Posted: '+statement


def finish(w,people,messages,events):
    pass
