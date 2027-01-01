"""Aggregate the evidence already recorded in accepted and failed attempts."""
from collections import Counter
import archive
import records


def report(db, start, end):
    if start<1 or start>end or end>archive.latest(db)['tick']:
        raise ValueError('Choose a settled range beginning at 1 or later')
    offered, selected, outcome, runs = Counter(),Counter(),Counter(),Counter()
    lengths, costs, previous = [], Counter(), {}
    repeats = compared = 0
    for row in db.execute("""SELECT pid,tick,status,request,response,decision FROM attempts
                             WHERE tick BETWEEN ? AND ? ORDER BY tick,id""",(start,end)):
        outcome[row['status']] += 1
        response = archive.unpack(row['response']) if row['response'] else None
        if isinstance(response,dict):
            usage = response.get('usage') or {}
            if usage.get('prompt_tokens'):
                lengths.append(usage['prompt_tokens'])
            for k in ('prompt_tokens','completion_tokens'):
                costs[k] += usage.get(k) or 0
        if row['status']!='accepted':
            continue
        request = archive.unpack(row['request'])
        decision = archive.unpack(row['decision'])
        offered.update(request.get('options',{}).keys())
        selected[decision['action']] += 1
        runs[request.get('body',{}).get('model','unknown')] += 1
        pid = row['pid']
        if pid in previous:
            compared += 1
            repeats += previous[pid]==decision.get('reason')
        previous[pid] = decision.get('reason')
    lengths.sort()
    shifts = list(records.series(db,end,end-start+1))
    totals = {k:sum(r[k] or 0 for r in shifts) for k in ('missed','waste','shortage')}
    totals['blackout_shifts'] = sum(r['shortage']>0 for r in shifts)
    totals['generation_shifts_measured'] = sum(r['generated'] is not None for r in shifts)
    totals['generated'] = sum(r['generated'] or 0 for r in shifts)
    return dict(start=start,end=end,shifts=len(shifts),resources=totals,
                attempts=dict(outcome),models=dict(runs),tokens=dict(costs),
                measured_prompts=len(lengths),max_prompt=lengths[-1] if lengths else None,
                p95_prompt=lengths[(95*len(lengths)-1)//100] if lengths else None,
                exact_reason_repeats=repeats,reason_pairs=compared,
                actions={a:dict(offered=offered[a],chosen=selected[a])
                         for a in sorted(offered.keys() | selected.keys())})
