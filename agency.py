"""Prospective menu rules. Navigation is a recorded inference, never a settled shift."""
import re
import naming

import civic
import ecology

import households, unions, works, wellbeing, hearings

import transit, foreign, inquiry

VERSION = 4
MODULES = {2:(households,unions,works,wellbeing,hearings,transit),3:(foreign,),4:(inquiry,)}
LEGACY = {'commerce':civic.commerce,'community':civic.associations,'government':civic.council,
          'infrastructure':civic.districts,'international':civic.diplomacy,'culture':civic.culture}
GOALS = ('goal','ambition','aspiration','project')
TRAITS = ('value','preference','dislike','hobby','boundary','concern','conviction','regret',
          'success','legacy','retirement','spirituality')
PRIVATE = {'goals','identity','journal','relationships','news','law','underground','arts','legacy','communications','education'}
ESSENTIAL = set('rest harvest fish forage call share trade accept refuse aye nay defend uphold dismiss complain pardon compensate ratify meet_trade withdraw'.split())


def modules(w):
    return [m for v,items in MODULES.items() if v<=w['agency']['version'] for m in items]


def domains(w,p):
    if p['age']<6:
        return []
    names = ['general','goals','identity','journal']
    if w['agency']['version']>=4:
        names.append('honors')
    if p['age']>=18:
        names.extend(['work','research','nature',*LEGACY])
        if 'foreign' not in w:
            names.remove('international')
    for module in modules(w):
        if module is foreign and 'foreign' not in w:
            continue
        names.extend(d for d in module.DOMAINS if p['age']>=18 or d=='family' or w['agency']['version']>=4 and d in ('history','legacy'))
    return names


def view(p,page):
    if not page:
        return p
    name,_,pid = page.partition(':')
    return dict(p,domain=name,contact=int(pid) if pid else p.get('contact'))


def destination(w,people,p,d):
    name=d['action'][5:]
    if name not in domains(w,p):
        raise ValueError('Unknown domain')
    value=d.get('speech','').strip().lstrip('#')
    if value.isascii() and value.isdigit() and len(value)<=9:
        if any(q['id']==int(value) and q['id']!=p['id'] for q in people):
            return name+':'+str(int(value))
    return name


def personal(p,name):
    if name=='goals':
        result={}
        for k in GOALS:
            current=p.get('_goals',{}).get(k)
            result['self_'+k]=('Revise' if current else 'Set',None)
            if current:
                result['drop_'+k]=('Abandon',None)
                result['done_'+k]=('Mark complete (self-assessment)',None)
        return result
    if name=='identity':
        return {'self_'+k:('Write or revise in speech',None) for k in TRAITS}
    if name=='journal':
        return {'note_'+k:('Private entry in speech',None)
                for k in ('observation','interpretation','rumor','reflection','important','achievement')}
    return {}


def menu(w,people,p,base):
    name=p.get('domain','general')
    if name=='general':
        return base
    out={k:v for k,v in base.items() if k in ESSENTIAL}
    if name in ('work','research'):
        subset = ('study','explore','apply','survey','craft','prototype','launch','assemble','fabricate')
        out.update((k,v) for k,v in base.items() if (k in subset)==(name=='research'))
    elif name=='honors':
        out.update(naming.nominations(w,p))
    elif name=='nature':
        out.update(ecology.options(w,p,full=True))
    elif name in LEGACY:
        LEGACY[name].options(w,people,p,out,out)
        if name=='community':
            out.update((k,v) for k,v in base.items() if k in civic.ACTIONS)
    else:
        out.update(personal(p,name))
        for m in modules(w):
            if name in m.DOMAINS:
                out.update(m.options(w,people,p,name))
    return out


def context(w,p):
    name=p.get('domain','general')
    text=[]
    if name=='history':
        text.append(inquiry.context(w,p,name))
    if name in ('history','honors','legacy','education','communications','news','arts') and p.get('_sources'):
        text.append('Saved sources '+', '.join('R'+str(r['id']) for r in p['_sources']))
        if name!='history':
            text.extend(inquiry.describe(r) for r in reversed(p['_sources'][-2:]))
    offer=w['agency'].get('households',{}).get('offers',{}).get(str(p['id']))
    if offer:
        text.append(f"Invitation from #{offer['sender']}. Open relationships or family before T{offer['until']}.")
    if p.get('injury') or p.get('stress',0)>5:
        text.append('Open health for optional care.')
    goals=p.get('_goals',{})
    if goals:
        text.append('Intentions: '+'; '.join(k+' '+v[:56] for k,v in goals.items()))
    if name=='identity':
        text.append('Your views: '+str(p.get('_views',{}))[:300])
    if name in ('identity','journal','goals'):
        text.append('Use speech for your private entry. Keep private material out of public statements.')
        if p.get('_notes'):
            words=lambda s:set(re.findall(r'\w{4,}',s.lower()))
            cues=words(str(goals)+p['motivation'])
            def score(n):
                return (2*len(words(n['text'])&cues)+(n['kind']=='important')+
                        (n.get('contact') is not None and n['contact']==p.get('contact'))+
                        1/(1+w['tick']-n['tick']))
            n=max(p['_notes'],key=score)
            text.append(f"Personal {n['kind']} T{n['tick']}: {n['text']}")
    for m in modules(w):
        if name in m.DOMAINS and m is not inquiry:
            text.append(m.context(w,p,name))
    return ' '.join(x for x in text if x)[:800]


def private(p):
    return (p.get('domain') in PRIVATE or bool(p.get('_goals')) or
            any(k.startswith('_') and v for k,v in p.items()))


def handles(a):
    return a.startswith(('self_','drop_','done_','note_','h_','w_','u_','x_','j_','f_','t_','r_'))


def act(w,by_id,p,a,target,d,messages,events,links):
    if a.startswith(('self_','drop_','done_','note_')):
        verb,kind=a.split('_',1)
        text=d.get('speech','').strip()[:115]
        if verb in ('drop','done'):
            text=p['_goals'].pop(kind)
        elif not text:
            return 'Blocked: no entry supplied.'
        elif verb=='self':
            p.setdefault('_goals' if kind in GOALS else '_views',{})[kind]=text
        notes=p.setdefault('_notes',[])
        notes.append(dict(kind=a if verb!='note' else kind,text=text,tick=w['tick']+1,contact=p.get('contact')))
        del notes[:-24]
        return 'Recorded a private reflection.'
    for m in modules(w):
        if p.get('domain') in m.DOMAINS:
            return m.act(w,by_id,p,a,target,d,messages,events,links)
    raise ValueError('No registered action')


def finish(w,people,messages,events,version):
    if 'community' not in w:
        return
    if 'agency' in w:
        for m in modules(w):
            m.finish(w,people,messages,events)
    if version:
        data=w.setdefault('agency',dict(since=w['tick'],entries=[]))
        if version>data.get('version',0):
            data['version']=version
            data.setdefault('releases',{})[str(version)]=w['tick']
