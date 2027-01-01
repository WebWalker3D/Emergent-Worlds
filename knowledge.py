"""Short civic prompts and optional local-information scenarios."""
import re

import civic
import naming


def observe(w, people):
    """A visit gives a dated, first-hand report. Printing distributes one per shift."""
    c = w['community']
    names = sorted(c['towns'])
    if not names:
        return
    for p in people:
        if p.get('died'):
            continue
        places = [p['town']]
        if 'press' in w['civ']['known']:
            places.append(names[w['tick']%len(names)])
        for name in places:
            if name not in c['towns']:
                continue
            stock = c['towns'][name]['stock']
            p.setdefault('reports',{})[name] = dict(tick=w['tick'],food=stock['food'],
                source='visit' if name==p['town'] else 'press',wood=stock['wood'])


def recall(p,w):
    memories = p.get('milestones',[])
    if not memories:
        return ''
    active = w['community']['agreements'].get(str(p['id']),{})
    def words(s):
        return {v.lower() for v in re.findall(r'\w+',s) if len(v)>3}
    cues = words(' '.join((p['motivation'],p['belief'],p['town'],active.get('task',''))))
    if w['civ']['shortage']:
        cues.update(('generate','grid','power'))
    def score(m):
        tokens = words(m['text'])
        return len(tokens & cues)*3+int('died' in tokens)*2+1/(1+max(0,w['tick']-m['tick']))
    m = max(memories,key=score)
    return f"Milestone T{m['tick']}: {m['text'][:90]}"


def brief(w, people, p, attempt):
    """Never offer a different action or change its bound target on retry."""
    c = w['civ']
    local = w.get('information')=='local'
    pantry = w['food']
    unfed = sum(q['food']==0 for q in people)
    notice = ('Shared meals automatic even at zero personal food. '
              f"Pantry covers all {unfed} without personal food." if unfed<=pantry
              else f"{unfed} lack personal food. Local reserves and pantry may run short.")
    gear = p.get('tool')
    notes = [f"T{w['tick']+1} {w['season']} {w['phase']} {w['weather']}. "
             f"{p['name']} #{p['id']}, age {p['age']}, {p['trait']} {p['role']}, {p['town']}/{p['place']}.",
             f"Energy {p['energy']}, health {p['health']}, nutrition {p['nutrition']}, "
             f"food {p['food']}, missed {p['hunger']}, coins {p['coins']}. "
             "Meals use personal, town then public food. Misses harm nutrition. "+notice,
             f"Belief: {p['belief']}. Goal: {p['motivation']}.",
             f"Food law: {w['policy']}. Equipment: {gear['name'] if gear else 'none'}. "
             f"Skills {p['expertise']}. Last power shortage {c['shortage']}. "
             "Labor/travel cost 15 energy, research/industry 12."]
    if local:
        others = [(k,r) for k,r in p.get('reports',{}).items() if k!=p['town']]
        if others:
            name,r = civic.choose(others,w,p)
            notes.append(f"{name} via {r['source']} T{r['tick']}: food {r['food']}, timber {r['wood']}.")
    else:
        if pantry >= len(people):
            notes.append(f"Pantry holds {pantry//len(people)} full shifts for everyone before spoilage. "
                         "Food gathering is optional. Weigh other goals too.")
        notes.append(f"Public food {pantry}/{w['pantry_capacity']}, wood {w['wood']}, "
                     f"stone {w['stone']}, funds {w['treasury']}, power {c['power']}, "
                     f"metal {c['metal']}, parts {c['parts']}, soil {c['soil']}, pollution {c['pollution']}. "
                     f"Discarded {w['community']['metrics'].get('wasted',0)} excess food.")
    employment = w.get('employment',{}).get(p['town'])
    if employment:
        notes.append(f"Local jobs last shift: {employment['applications']} applied, "
                     f"{employment['filled']}/{employment['capacity']} filled. "
                     f"Blocked by slots/storage/inputs: {employment['jobs']}/{employment['storage']}/{employment['supplies']}.")
    if attempt<2:
        kin = [q for q in people if q['id'] in p.get('children',[]) or q['id']==p.get('parent')]
        if kin:
            notes.append('Family: '+', '.join(f"{q['name']} ({q['condition']})" for q in kin[:3]))
        ties = sorted(p['relationships'].items(), key=lambda pair:-abs(pair[1]))[:4]
        if ties:
            notes.append('Bonds: '+', '.join(f"#{i} {value:+}" for i,value in ties))
        notes.append(recall(p,w))
    notes.append(civic.context(w,p))
    return [naming.display(w,n) for n in notes if n]
