"""Render public resident records from one consistent, offline world snapshot."""
from collections import Counter
from html import escape
from itertools import groupby
from textwrap import shorten


ACTIONS = {
    "apply": "Prototype", "assemble": "Assemble a spacecraft", "build": "Build",
    "craft": "Make tools", "develop": "Expand a settlement", "explore": "Research",
    "fabricate": "Make parts", "fish": "Fish", "found": "Found a town", "generate": "Generate power",
    "harvest": "Harvest", "launch": "Launch", "log": "Gather timber", "migrate": "Move",
    "mine": "Mine", "oppose": "Oppose a name", "propose": "Propose a name", "rename": "Change name",
    "rest": "Rest", "restore": "Restore land", "seek": "Meet", "share": "Share food",
    "smelt": "Smelt metal", "steal": "Attempt theft", "study": "Research", "support": "Support a name",
    "survey": "Survey", "talk": "Talk", "tend": "Local production", "trade": "Trade",
    "visit": "Visit", "vote": "Vote",
}


def _people(data):
    return {int(p["id"]): p for p in data["people"]}


def _portrait(p, size):
    return (f'<img src="/images/people/{int(p["id"])}.png" alt="" loading="lazy" '
            f'width="{size}" height="{size}">')


def _turn(tick, available, label=None):
    text = escape(label or (f"Turn {tick:,}" if tick else "Founding"))
    if tick in available:
        return f'<a href="#turn-{tick}">{text}</a>'
    return text


def _location(data, p):
    labels = data["world"].get("names", {}).get("labels", {})
    town = p.get("town", "Alderfall")
    return labels.get(p["place"], p["place"]), labels.get(town, town)


def directory(data):
    """An ordinary list of links remains fully usable without client-side scripts."""
    ordered = sorted(data["people"], key=lambda p: (p["role"], p["name"].casefold()))
    jumps, groups = [], []
    for i, (role, group) in enumerate(groupby(ordered, lambda p: p["role"])):
        people = list(group)
        title = escape(role) + "s"
        jumps.append(f'<a href="#trade-{i}">{title} <span>{len(people)}</span></a>')
        cards = []
        for p in people:
            cards.append(
                f'<li><a href="/residents/{int(p["id"])}/">{_portrait(p, 48)}'
                f'<div><strong>{escape(p["name"])}</strong>'
                f'<span>{escape(p["trait"].capitalize())} · Age {int(p["age"])}</span></div></a></li>')
        groups.append(
            f'<section id="trade-{i}"><h2>{title}</h2><ul>{"".join(cards)}</ul></section>')
    return (f'<div class="rp-directory"><nav aria-label="Browse residents by trade">{"".join(jumps)}</nav>'
            f'{"".join(groups)}</div>')


def _bonds(data, p):
    """Rank by the resident's own scores. Preserve a strained tie if one exists."""
    people = _people(data)
    bonds = [(int(v), people[int(key)]) for key, v in p.get("relationships", {}).items()
             if int(key) in people and int(key) != p["id"]]
    bonds.sort(key=lambda pair: (-abs(pair[0]), pair[1]["id"]))
    chosen = bonds[:4]
    if chosen and all(score >= 0 for score, _ in chosen):
        strained = next((b for b in bonds if b[0] < 0), None)
        if strained:
            chosen[-1] = strained
    return chosen


def description(data, pid):
    """Plain text for the page's metadata. The document wrapper escapes attributes."""
    p = _people(data)[int(pid)]
    _, town = _location(data, p)
    record = data["records"][str(pid)]
    start = record["first"]["relationships"]
    lead = f'Meet {p["name"]}, a {p["role"].lower()} in the {town} AI simulation.'
    detail = 'Read their decisions, changing goals and relationships with other residents.'
    for score, other in _bonds(data, p):
        initial = int(start.get(str(other["id"]), 0))
        if score != initial:
            detail = (f'See how their bond with {other["name"]} went from {initial} to {score} '
                      f'over {int(data["tick"])} turns.')
            break
    return shorten(lead + " " + detail, width=157, placeholder="…")


def _changes(rows, key):
    revisions = []
    for r in rows:
        value = r["person"][key]
        if not revisions or value != revisions[-1][1]:
            revisions.append((int(r["tick"]), value))
    return revisions


def _outlook(record, key, heading, available):
    value = record[key]
    start, first = value["initial"]
    latest, current = value["latest"]
    if latest == start:
        history = f'Since {_turn(start, available, "founding" if not start else None)}'
    else:
        count = value["changes"]
        history = (f'{count} revision{"s" if count != 1 else ""} · Last changed on {_turn(latest, available)}'
                   f'<p>{_turn(start, available)} · {escape(first)}</p>')
    return (f'<section><h2>{heading}</h2><blockquote>“{escape(current)}”</blockquote>'
            f'<div class="rp-revisions">{history}</div></section>')


def _selected(rows, revisions):
    """Show the first and last decisions, then distinct moments from the intervening turns."""
    if len(rows) <= 5:
        return rows
    chosen = [rows[0], rows[-1]]
    counts = Counter(r["action"] for r in rows)
    for _ in range(3):
        def weight(r):
            action, effect = r["action"], r["effect"]
            milestone = any(s in effect for s in
                            (" Adopted ", " Completed level ", "Founded ", "Placed weather satellite", " chose the name "))
            personal = bool(r.get("links")) and not any(x.get("links") for x in chosen)
            revision = r["tick"] in revisions
            unique = action not in {x["action"] for x in chosen}
            distance = min(abs(x["tick"] - r["tick"]) for x in chosen)
            return milestone, personal, unique, revision, -counts[action], distance
        chosen.append(max((r for r in rows if r not in chosen), key=weight))
    return sorted(chosen, key=lambda r: r["tick"])


def _action(r):
    return ACTIONS.get(r["action"], r["action"].capitalize())


def _decisions(decisions):
    items = []
    for r in decisions:
        tick = int(r["tick"])
        reason = escape(r["reason"])
        items.append(f'<li id="turn-{tick}"><h3>Turn {tick:,} <span>{escape(_action(r))}</span></h3>'
                     f'<blockquote>“{reason}”</blockquote><p>{escape(r["effect"])}</p></li>')
    if not items:
        return ""
    return ('<section class="rp-turns"><h2>Selected decisions</h2>'
            '<p>Each quote gives the resident’s stated reason. The text beneath it records what happened.</p>'
            f'<ol>{"".join(items)}</ol></section>')


def _relationships(data, p, record, available):
    cards = []
    for score, other in _bonds(data, p):
        oid = int(other["id"])
        shared = record["contacts"].get(str(oid))
        intro = record["first"]["relationships"].get(str(oid), 0)
        detail = (_turn(shared, available, f'Last contact · Turn {shared}')
                  if shared else "No recorded encounters")
        cards.append(f'<li><a class="rp-neighbor" href="/residents/{oid}/">{_portrait(other, 40)}'
                     f'<span>{escape(other["name"])}</span></a>'
                     f'<b class="{"rp-low" if score < 0 else "rp-high"}">{int(intro):+d} → {score:+d}</b>'
                     f'<div>{detail}</div></li>')
    if not cards:
        return ""
    return (f'<section class="rp-bonds"><h2>Relationships</h2><p>How {escape(p["name"])} rated each bond '
            'at founding and at the snapshot. Scores range from −100 to +100.</p>'
            f'<ul>{"".join(cards)}</ul></section>')


def _counts(record):
    counts = record["totals"]
    items = "".join(f'<li><span>{escape(action)}</span><b>{count:,}</b></li>' for action, count in counts)
    return (f'<section class="rp-totals"><h2>Most frequent choices</h2>'
            f'<p>Across {record["turns"]:,} recorded turn{"s" if record["turns"] != 1 else ""}</p><ol>{items}</ol></section>')


def profile(data, pid):
    pid = int(pid)
    p = _people(data)[pid]
    record = data["records"][str(pid)]
    decisions = record["decisions"]
    available = {0, *(r["tick"] for r in decisions)}
    place, town = _location(data, p)
    facts = [("Age", str(int(p["age"]))), ("Trait", p["trait"].capitalize()), ("Location", f"{place} · {town}"),
             ("Energy", f'{int(p["energy"])} / 100'), ("Food", str(int(p["food"]))), ("Coins", str(int(p["coins"])))]
    stats = "".join(f'<div><dt>{k}</dt><dd>{escape(v)}</dd></div>' for k, v in facts)
    first = record["first"]
    began = (f'{escape(first["name"])} started in {escape(first["place"])} '
             f'as a {escape(first["role"].lower())}.')
    return (f'<div class="rp-profile"><dl>{stats}</dl>'
            f'<p class="rp-origin" id="turn-0">Founding · {began}</p>'
            f'<div class="rp-outlook">{_outlook(record, "belief", "Belief", available)}'
            f'{_outlook(record, "motivation", "Motivation", available)}</div>'
            f'<div class="rp-story">{_decisions(decisions)}<aside>'
            f'{_relationships(data, p, record, available)}{_counts(record)}</aside></div></div>')

def summarize(snapshot):
    """Retain only the published facts and quotes, with no prompts or raw frames."""
    facts = ('id', 'name', 'role', 'age', 'trait', 'place', 'town', 'energy', 'food', 'coins')
    result = dict(tick=snapshot["world"]["tick"], people=[], records={},
                  world={"names":{"labels":snapshot["world"].get("names",{}).get("labels", {})}})
    for p in sorted(snapshot["people"], key=lambda item:item["id"]):
        pid = str(p["id"])
        rows = list(reversed(snapshot["histories"][pid]))
        if [r["tick"] for r in rows] != list(range(result["tick"]+1)):
            raise ValueError(f'Incomplete historical record for {pid}')
        decisions = rows[1:]
        bonds = {str(other["id"]): score for score,other in _bonds(snapshot,p)}
        result["people"].append(dict({k:p[k] for k in facts},relationships=bonds))
        first = rows[0]["person"]
        contacts = {}
        for r in decisions:
            for link in r.get("links",[]):
                for person in (link["actor"],link["target"]):
                    if str(person) in bonds:
                        contacts[str(person)] = r["tick"]
        record = dict(contacts=contacts, turns=len(decisions),
                      totals=Counter(_action(r) for r in decisions).most_common(5),
                      first=dict(name=first["name"], role=first["role"], place=first["place"],
                                 relationships={k:first["relationships"].get(k,0) for k in bonds}))
        revisions = set()
        for field in ("belief","motivation"):
            history = _changes(rows,field)
            revisions.update(tick for tick,_ in history[1:])
            record[field] = dict(initial=history[0],latest=history[-1],changes=len(history)-1)
        record["decisions"] = [
            dict(tick=r["tick"],action=r["action"],effect=r["effect"],reason=r["decision"]["reason"])
            for r in _selected(decisions,revisions)]
        result["records"][pid] = record
    return result
