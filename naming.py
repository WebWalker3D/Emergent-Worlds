"""Optional naming decisions, settled after ordinary work and conversations.

Canonical keys identify the same subjects for the entire simulation. Public
names are presentation labels. Personal names belong only to their owners.
All registry state is JSON data. Historical decisions remain in the archive.
"""
from functools import lru_cache
import inquiry
import re
import unicodedata

import frontier
import progress

ACTIONS = {"dedicate", "rename", "propose", "support", "oppose"}
THRESHOLD = 5
VOTING_SHIFTS = 6
QUIET_SHIFTS = 112
MAX_PENDING = 3
TECHNOLOGIES = {v["name"]: key for key, v in progress.CATALOG.items()}


def begin(w, people):
    """Open a registry while retaining every existing name and gameplay key."""
    if "names" in w:
        return
    # Import here because society also imports this module for settlement.
    from society import PLACES
    keys = ["Alderfall", *PLACES, *w["projects"], *w["votes"],
            *TECHNOLOGIES, *w.get("lands", {})]
    w["names"] = dict(since=w["tick"], labels={k: k for k in keys},
                      pending={}, records=[], cooldowns={}, retired=[])
    for p in people:
        p.setdefault("original_name", p["name"])
        p.setdefault("former_names", [])
    _register(w, people)


def _register(w, people):
    """Register a tool design on first manufacture, even if every kit later wears out."""
    labels = w["names"]["labels"]
    for key in w.get("lands", {}):
        labels.setdefault(key, key)
    for p in people:
        if p.get("tool"):
            key = p["tool"]["name"]
            labels.setdefault(key, key)


@lru_cache(maxsize=16)
def _matcher(tokens):
    # Longest first protects compound labels such as "New Harbor" from
    # another expansion of "Harbor". Single-pass substitution avoids cascades.
    choices = sorted(tokens, key=lambda s: (-len(s), s))
    return re.compile(r"(?<!\w)(?:" + "|".join(map(re.escape, choices)) + r")(?!\w)")


def display(w, text):
    """Render canonical public names in newly generated text, never in old records."""
    state = w.get("names")
    if not state:
        return text
    labels = state["labels"]
    if not any(k != v for k, v in labels.items()):
        return text
    pattern = _matcher(frozenset(labels) | frozenset(labels.values()))
    return pattern.sub(lambda m: labels.get(m[0], m[0]), text)


def _eligible(w, key):
    if key.startswith('facility:'):
        return False
    if key in TECHNOLOGIES:
        return TECHNOLOGIES[key] in w.get("civ", {}).get("known", {})
    if key in w.get("lands", {}):
        return w["lands"][key].get("founded") is not None
    return True


def options(w, people, p):
    """Two rotating personal opportunities and at most two nominations per shift."""
    state = w.get("names")
    if not state:
        return {}
    pid, now = p["id"], w["tick"]
    elapsed = now - state["since"]
    position = sorted(q["id"] for q in people).index(pid)
    slot = (position - 2 * elapsed) % len(people)
    pending, labels = state["pending"], state["labels"]
    choices = {}
    own = f"person:{pid}"
    if slot < 2 and now >= state["cooldowns"].get(own, 0):
        choices["rename"] = (f"Choose a new personal name for yourself, currently {p['name']}. "
                             "Explain why and put just the new name in speech.", own)
    public_slot = slot - len(people) // 2
    if 0 <= public_slot < min(2, MAX_PENDING - len(pending)):
        # Traverse the entire registry, including discoveries as they become
        # available. Sorting makes the rotation stable after a JSON round trip.
        keys = sorted((k for k in labels if _eligible(w, k) and k not in pending
                       and now >= state["cooldowns"].get(k, 0)),
                      key=lambda k: (k != "Alderfall", k))
        if public_slot < len(keys):
            key = keys[(elapsed * 2 + public_slot) % len(keys)]
            choices["propose"] = (f"Suggest a new name for {labels[key]} for a public vote. "
                                  "Explain why and put just the new name in speech.", key)
    ballots = [k for k, b in sorted(pending.items())
               if pid != b["proposer"] and pid not in b["yes"] and pid not in b["no"]
               and now < b["deadline"]]
    # Invite a quarter of the population each turn. Abstaining costs nothing.
    if ballots and position % 4 == elapsed % 4:
        key = ballots[(position // 4 + elapsed) % len(ballots)]
        b = pending[key]
        description = (f"renaming {b['old']} to {b['new']} "
                       f"({len(b['yes'])} for, {len(b['no'])} against). "
                       f"Proposer's reason: “{b['reason'][:120]}”")
        choices["support"] = ("Support " + description, key)
        choices["oppose"] = ("Oppose " + description, key)
    return choices


def _normalize(value):
    return " ".join(unicodedata.normalize("NFC", value).split())


def _fold(value):
    return unicodedata.normalize("NFKC", value).replace("’", "'").casefold()


def _invalid(state, people, name, owner):
    if not 2 <= len(name) <= 32 or len(name.split()) > 4:
        return "Use one to four words totaling 2–32 characters."
    if any(not part or not all(ch.isalpha() for ch in part)
           for part in re.split(r"[- '’]", name)):
        return "Use letters with spaces, hyphens or apostrophes between them."
    # Preserve old aliases for citations and the ability to find a person by
    # the name in a memory. Only the same resident can keep their given name.
    labels = state["labels"]
    public = [*labels, *labels.values(), *frontier.TOOLS, *state["retired"],
              *(b["new"] for b in state["pending"].values())]
    reserved = {_fold(v) for v in public}
    full = _fold(name)
    first = full.split()[0]
    if full in reserved:
        return "That public name is already used, reserved or pending."
    if owner and _matcher(frozenset(labels)).search(name):
        return "A personal name cannot contain a public place or project label."
    for p in people:
        for previous in (p["name"], p["original_name"], *p["former_names"]):
            identity = _fold(previous)
            alias = identity.split()[0]
            if full == identity or (p["id"] != owner and (full == alias or owner and first == alias)):
                return "That name or given name already belongs to a resident."
    return ""


def _record(state, proposal, pid, tick, status, reason, detail):
    rec = {k: proposal[k] for k in ("key", "old", "new", "origin", "proposer")}
    rec.update(pid=pid, tick=tick, status=status, reason=reason, detail=detail,
               yes=len(proposal["yes"]), no=len(proposal["no"]))
    if 'honoree' in proposal:
        rec['honoree']=proposal['honoree']
    if proposal.get('source'):
        rec['source']=proposal['source']
    state["records"].append(rec)
    return rec


def settle(w, people, decisions, bindings, messages, events, audit=None):
    """Tally all voluntary votes before deciding a proposal, never mid-shift."""
    if "names" not in w:
        return []
    state = w["names"]
    state["records"] = []
    tick = w["tick"] + 1
    pending, labels = state["pending"], state["labels"]
    _register(w, people)
    by_id = {p["id"]: p for p in people}
    # The same actors win simultaneous claims under replay, regardless of
    # model response order or whether an optional ledger was requested.
    for pid in sorted(decisions):
        d = decisions[pid]
        action = d["action"]
        if action not in ACTIONS:
            continue
        p, key = by_id[pid], bindings[pid]
        honor = key if action=='dedicate' else None
        if honor:
            key,honoree,memorial_name,source=honor
        elif action=='dedicate':
            key='memorial'
        old = p["name"] if action == "rename" else labels.get(key, key)
        new = _normalize(d.get("speech") or "")
        if honor:
            old=labels.get(key,key.replace('facility:','').replace(':',' '))
            new=memorial_name
        reason = (d.get("reason") or "").strip()
        ballot = action in ("support", "oppose")
        proposal = (pending.get(key) if ballot else None) or dict(
            key=key, old=old, new=new, origin=tick, proposer=pid, reason=reason,
            deadline=tick + VOTING_SHIFTS, yes=[], no=[])
        error = ""
        if not reason:
            error = "An explanation is required."
        elif action=='dedicate':
            if not honor or len(pending)>=MAX_PENDING or key in pending:
                error='Choose a deceased ID and an available structure.'
            elif new in labels.values() or new in state["retired"] or any(b["new"]==new for b in pending.values()):
                error='That dedication is already in the register.'
            else:
                proposal['honoree']=honoree
                if source:
                    proposal['source']=source
        elif action == "rename" and key != f"person:{pid}":
            error = "Only a resident can change their own name."
        elif action == "propose" and (key not in labels or not _eligible(w, key)
                                      or key in pending or len(pending) >= MAX_PENDING):
            error = "This subject is unavailable for nomination."
        elif not ballot:
            if state["cooldowns"].get(key, 0) > w["tick"]:
                error = "This name is still in its waiting period."
            elif new and any(_fold(new) == _fold(old) or _fold(new).split()[0] == _fold(old).split()[0]
                             for old in w.get("life", {}).get("retired_names", [])):
                error = "That name is reserved for a resident in the memorial."
            else:
                error = _invalid(state, people, new, pid if action == "rename" else None)
        elif (key not in pending or not proposal["origin"] < tick <= proposal["deadline"]
              or pid == proposal["proposer"] or pid in proposal["yes"] or pid in proposal["no"]):
            error = "Only one independent vote per resident is allowed."

        if error:
            status, detail = "failed", f"Naming action failed. {error}"
        elif action == "rename":
            p["former_names"].append(old)
            p["name"] = new
            state["cooldowns"][key] = tick + QUIET_SHIFTS
            status, detail = "accepted", f"{old} chose the name {new}. {reason}"
            events.append(detail)
        elif action in ("propose","dedicate"):
            pending[key] = proposal
            status = "proposed"
            detail = f"{p['name']} proposed renaming {old} to {new}. {reason}"
            events.append(detail)
        else:
            proposal["yes" if action == "support" else "no"].append(pid)
            status = action
            side = "for" if action == "support" else "against"
            detail = f"{p['name']} voted {side} renaming {proposal['old']} to {proposal['new']}."
        record = _record(state, proposal, pid, tick, status, reason, detail)
        if messages[pid] and not messages[pid][0]:
            messages[pid][0] = detail
        else:
            messages[pid].insert(0, detail)
        if audit is not None:
            row = audit.setdefault(pid, {})
            row["naming"] = record
            if status == "accepted":
                row.setdefault("changes", {})[f"{old} · name"] = [old, new]

    for key in sorted(pending):
        b = pending[key]
        yes, no = len(b["yes"]), len(b["no"])
        if yes >= THRESHOLD and yes > no:
            status = "accepted"
            state["retired"].append(b["old"])
            labels[key] = b["new"]
            if 'honoree' in b:
                state.setdefault('dedications',{})[key]=dict(honoree=b['honoree'],tick=tick,
                    proposer=b['proposer'],reason=b['reason'],name=b['new'],source=b.get('source'))
            elif 'dedications' in state:
                state['dedications'].pop(key,None)
        elif no >= THRESHOLD and no > yes:
            status = "rejected"
        elif tick >= b["deadline"]:
            status = "expired"
        else:
            continue
        state["cooldowns"][key] = tick + (QUIET_SHIFTS if status == "accepted" else 12)
        del pending[key]
        detail = (f"Proposal to rename {b['old']} to {b['new']} {status} "
                  f"with {yes} for and {no} against.")
        _record(state, b, b["proposer"], tick, status, b["reason"], detail)
        events.append(detail)
        # A proposal can be resolved after the resident's final turn.
        if b["proposer"] in messages:
            messages[b["proposer"]].append(detail)
    return state["records"]


def assets(w,p):
    """Only existing public assets can receive a dedication. IDs never change."""
    result={k:k for k,v in w['projects'].items() if v['level']>0}
    town=p['town']
    buildings=w['community']['towns'].get(town,{}).get('buildings',{})
    services=w['agency'].get('services',{}).get(town,{}).get('built',{})
    for kind in sorted(set(buildings)|set(services)):
        result[f'facility:{town}:{kind}']=kind.title()
    if town in w['agency'].get('transit',{}).get('ports',{}):
        result[f'facility:{town}:Port']='Port'
    state=w['names']
    return {k:v for k,v in result.items() if k not in state['pending']
            and state['cooldowns'].get(k,0)<=w['tick']}


def nominations(w,p):
    if 'names' not in w:
        return {}
    state=w['names']
    result={}
    offered=assets(w,p)
    if offered and w['life']['memorial'] and len(state['pending'])<MAX_PENDING:
        items=', '.join(f'{i} {v}' for i,v in enumerate(offered.values(),1))
        result['dedicate']=('Propose memorial. In speech put deceased ID then asset number, then optional saved Rnumber. Reason is public. '+items,None)
    for k,b in state['pending'].items():
        if b.get('honoree') and p['id'] not in [b['proposer'],*b['yes'],*b['no']]:
            info=f"{b['old']} → {b['new']} in memory of #{b['honoree']}."
            result['support']=('Support '+info,k)
            result['oppose']=('Oppose '+info,k)
            break
    return result


def dedication(w,p,text):
    numbers=re.fullmatch(r'#?([0-9]{1,9})[ ,:]+#?([0-9]{1,2})(?: +([Rr][0-9]{1,14}))?',text.strip())
    if not numbers:
        return
    pid,index=map(int,numbers.groups()[:2])
    ref=numbers.group(3)
    source=inquiry.saved(p,ref) if ref else None
    if ref and not source:
        return
    name=w.get('_honorees',{}).get(str(pid))
    choices=list(assets(w,p).items())
    if not name or str(pid) not in w['life']['memorial'] or not 1<=index<=len(choices):
        return
    key,kind=choices[index-1]
    return key,pid,name+' '+kind,source
