"""Deterministic rules of Alderfall. Only resident decisions come from models.

Every actor observes the same start-of-turn snapshot. Their intents and
interlocutors are locked in before a seeded lottery settles competition over
scarce resources. All persistent state fits in the JSON world and people.
"""
import random
import re

import civic
import agency
import ecology
import progress
import naming
import frontier
import survival as life

PLACES = ["Orchards", "Woodlands", "Quarry", "Market", "Commons", "Harbor"]
PHASES = ("Morning", "Afternoon", "Evening", "Night")
SEASONS = ("Spring", "Summer", "Autumn", "Winter")
POLICIES = {"Equal shares": 3, "Common table": 5, "Private stores": 1}
PROJECTS = {
    "Irrigation": ("Orchards", "Faster fruit regrowth"),
    "Breakwater": ("Harbor", "More fish return each turn"),
    "Tree nursery": ("Woodlands", "Faster timber regrowth"),
    "Stoneworks": ("Quarry", "Expose new stone faster"),
    "Granary": ("Market", "More communal food storage"),
    "Bathhouse": ("Commons", "Stronger rest"),
}
ROLES = {
    "Grower": "harvest", "Beekeeper": "harvest",
    "Fisher": "fish", "Sailor": "fish",
    "Forester": "log", "Carpenter": "build",
    "Miner": "mine", "Mason": "build",
    "Merchant": "trade", "Weaver": "trade",
    "Healer": "share", "Teacher": "talk",
}
GATHER = {
    "harvest": ("Orchards", "food", 6),
    "fish": ("Harbor", "food", 6),
    "log": ("Woodlands", "wood", 4),
    "mine": ("Quarry", "stone", 4),
}
# One prebound alternative for Produce. No secondary speech, naming or family decisions.
FALLBACKS = (set(GATHER) | {"rest", "vote", "build", "forage"}
             | frontier.ACTIONS | progress.ACTIONS) - {"tend"}
CAP = {"Orchards": 420, "Harbor": 390, "Woodlands": 250, "Quarry": 230}
NAMES = """
Ada Eli Mira Finn Iris Leo Nia Theo Cleo Arlo
Luna Omar Nell Silas Mae Hugo June Ravi Tess Bram
Isla Abel Amara Emmett Rosa Ivo Sora Milo Wren Jon
Lila Otto Keira Felix Ivy Noah Yara Ellis Esme Emile
Alma Ben Pia Ezra Lyra Owen Adaire Rhys Talia Orin
Zoe Ian Anya Jonah Hara Soren Lark Kit Hazel Jude
Elena Amos Ines Oscar Dina Kian Lina Luka Esther Enzo
Asha Kai Flora Andre Noemi Axel Juno Sami Fern Jasper
Lena Remy Astrid Theoan Emery Morgan Celia Matteo Gwen Beck
Rhea Reed Alba Sol Nori Micah Elin Miles Mara Robin
""".split()
FAMILIES = """
Alder Vale Imani Rivers Flint Moreno Watanabe Patel Moss Ha
Bauer Noor Silva Osei Lin Ellis Stone Okafor Vega Hart
Novak Cho Reed Wells Quinn Costa Park Amin Sen Brooks
""".split()
TRAITS = ("patient", "curious", "thrifty", "bold", "inventive", "ambitious",
          "skeptical", "protective", "generous", "proud", "cautious", "pragmatic")
BELIEFS = (
    "Shared meals keep a town together", "Work should earn privileges",
    "Too much charity breeds dependence", "Tradition deserves respect",
    "Conservation beats short-term profit", "Fresh ideas deserve a trial",
    "Trade makes strangers allies", "A promise is as binding as a law",
    "Power must rotate among neighbors", "Family comes first",
    "Building for the future is worth sacrifice", "Nobody should go hungry",
    "A good village makes time for art", "Justice matters more than loyalty",
    "Dissent protects the community", "Self-reliance brings freedom",
)
GOALS = (
    "Win {friend}'s confidence", "Get {project} built before winter",
    "Persuade {friend} to back Common table", "Earn enough to open a shop",
    "Make my name as a {role}", "Keep {place} well supplied",
    "Leave a legacy at {place}", "Help {friend} through hard times",
    "Protect our reserves from waste", "Organize a feast with {friend}",
    "Defend private ownership in the next vote", "Secure a steady food supply",
    "Prove that {project} is worth the cost", "Make peace with {rival}",
    "Outdo {rival} at work", "Learn about other trades from {friend}",
)
GREAT_DRIVES = {
    "inventor": ("Inventor", "Pursue useful discoveries, keep testing them and put proven ideas to work.",
                 ("study", "explore", "apply")),
    "builder": ("Builder", "Create lasting public works and secure the materials to finish them.",
                ("build", "develop", "log", "mine", "craft")),
    "steward": ("Steward", "Keep neighbors fed and protect the land and waters they depend on.",
                ("restore", "share", "harvest", "fish", "forage")),
    "organizer": ("Organizer", "Build trust across households and rally neighbors around shared decisions.",
                  ("talk", "seek", "vote", "support", "oppose", "propose")),
    "explorer": ("Explorer", "Open new places to live and work by investigating unfamiliar territory.",
                 ("survey", "found", "migrate", "develop")),
    "producer": ("Producer", "Build reliable supplies by filling essential jobs and bottlenecks.",
                 ("tend", "log", "mine", "smelt", "generate", "fabricate")),
}


def genesis(*, great_people=False, ruleset=1):
    rng = random.Random(429)
    world = dict(tick=0, day=1, phase=PHASES[0], season=SEASONS[0], weather="Clear",
                 food=230, wood=46, stone=34, treasury=240, pantry_capacity=600,
                 policy="Equal shares", votes=dict.fromkeys(POLICIES, 0), ballots={},
                 stocks=CAP.copy(), projects={
                     key: dict(progress=0, goal=24, level=0, benefit=benefit, place=site)
                     for key, (site, benefit) in PROJECTS.items()
                 })
    if great_people:
        world["great_people"] = dict(next=6, emerged=0)
    if ruleset != 1:
        world["ruleset"] = ruleset
    names = NAMES.copy()
    rng.shuffle(names)
    roles = list(ROLES) * 8 + ["Grower", "Fisher", "Forester", "Miner"]
    rng.shuffle(roles)
    people = []
    for i, (name, role) in enumerate(zip(names, roles, strict=True)):
        place = PLACES[i % 6]
        # Small recurring neighborhood circles and one cross-district contact.
        nearby = [j for j in range(len(names)) if j != i and j % 6 == i % 6]
        friend, rival = rng.sample(nearby, 2)
        other = rng.choice([j for j in range(len(names)) if j % 6 != i % 6])
        people.append(dict(
            id=i + 1, name=f"{name} {rng.choice(FAMILIES)}", role=role,
            trait=rng.choice(TRAITS), age=rng.randrange(18, 81), place=place,
            energy=rng.randrange(53, 101), food=rng.randint(1, 5), coins=rng.randint(2, 6),
            belief=rng.choice(BELIEFS),
            motivation=rng.choice(GOALS).format(
                friend=names[friend], rival=names[rival], place=place,
                role=role.lower(), project=rng.choice(list(PROJECTS))),
            relationships={str(friend + 1): rng.randint(18, 50),
                           str(rival + 1): -rng.randint(9, 29),
                           str(other + 1): rng.randint(5, 20)},
        ))
    return world, people


def _rest(w,p):
    recovery = 42 + min(30, w["projects"]["Bathhouse"]["level"] * 2)
    if "lands" in w:
        recovery += frontier.rest_bonus(w, p)
    return recovery - 8 * life.impairment(p)


def _choices(w, people, p):
    """Return descriptions and bindings, independent of list order and wall time."""
    pid = p["id"]
    rng = random.Random(8913 * w["tick"] + pid)
    skill = ROLES.get(p["role"])
    nearby = sorted((q for q in people if q["place"] == p["place"] and q.get("town")==p.get("town") and q["id"] != pid),
                    key=lambda q: q["id"])
    rng.shuffle(nearby)
    result = {"rest": (f"Recover {_rest(w,p)} energy here", None)}
    tech = w.get("civ",{}).get("known",{})
    if p["energy"] >= 15 or ("bronze" in tech and p["energy"] >= 11):
        available_units = {action: w["stocks"][place] for action, (place, _, _) in GATHER.items()}
        if w.get("ruleset", 1) >= 2:
            for action, item in (("log", "wood"), ("mine", "stone")):
                available_units[action] = min(available_units[action], 1000 - w[item])
        # One food source and one material are offered each shift. An exhausted
        # source shifts the opportunity toward the remaining alternative.
        for pair in [("harvest", "fish"), ("log", "mine")]:
            if p["energy"] < 15 and pair[0]=="harvest":
                continue
            possible = [act for act in pair if available_units[act] > 0]
            if not possible:
                continue
            action = skill if skill in possible and rng.random() < .65 else rng.choice(possible)
            place, item, base = GATHER[action]
            bonus = 2 if (action=="log" and "mill" in tech) or (action=="mine" and "rail" in tech) else 0
            if "lands" in w:
                bonus+=frontier.tool_bonus(p,action)
            units = min(available_units[action], base + bonus + int(skill == action) * 2 - life.impairment(p))
            if item == "food":
                tax = min(POLICIES[w["policy"]], units - 1)
                gain = f"{units} food ({tax} public)"
            else:
                gain = f"{units} public {item} + wage" + (" (11 energy)" if "bronze" in tech else "")
            result[action] = (f"{place}: up to {gain}", None)
        if p["energy"]>=15 and min(w["wood"], w["stone"]) >= 2:
            name = rng.choice(sorted(w["projects"]))
            pr = w["projects"][name]
            result["build"] = (f"{name} {pr['progress']}/{pr['goal']} + wage: {pr['benefit']}", name)
    if str(pid) not in w["ballots"]:
        policy = rng.choice(list(POLICIES))
        result["vote"] = (f"{policy}: {POLICIES[policy]}/6 food to town", policy)
    if nearby:
        def relation(q):
            return p["relationships"].get(str(q["id"]), 0)
        def identify(q):
            return f"{q['name'].split()[0]} (bond {relation(q):+d})"

        known = [q for q in nearby if relation(q)]
        contact = rng.choice(known) if known and rng.random() < .6 else nearby[0]
        result["talk"] = (f"Speak to {identify(contact)}, {contact['role']}", contact["id"])
        if "life" in w and w.get("ruleset", 1) >= 2:
            needy = min(nearby, key=lambda q: (q["food"], q["health"], q["nutrition"],
                                               -q["hunger"], q["id"] not in p["children"]))
        elif "life" in w and p["children"]:
            needy = min(nearby, key=lambda q: (q["food"], q["id"] not in p["children"]))
        else:
            needy = min(nearby, key=lambda q: q["food"])
        if p["food"] >= 2 and needy["food"] < p["food"]:
            result["share"] = (f"Give 1 food to {identify(needy)}, has {needy['food']}", needy["id"])
        supplier = max(nearby, key=lambda q: q["food"])
        if supplier["food"] >= 3 and p["food"] <= 3:
            if p["coins"]:
                result["trade"] = (f"Buy 2 food from {identify(supplier)} for 1 coin", supplier["id"])
            if p["food"] <= 1 or relation(supplier) < -10:
                result["steal"] = (f"Risk theft of 2 food from {identify(supplier)}", supplier["id"])
    if len(result) == 1:
        move = rng.choice([place for place in PLACES if place != p["place"]])
        result["visit"] = (f"Meet neighbors at {move}", move)
    # A goal may concern someone across town. The rendezvous takes this shift.
    words = set(re.findall(r"[A-Za-z]+", p["motivation"]))
    named = sorted((q for q in people if q["id"] != pid and q.get("town")==p.get("town") and
                    any(n.split()[0] in words for n in [q["name"],*q.get("former_names",[])])),
                   key=lambda q: q["id"])
    if named:
        q = named[w["tick"] % len(named)]
        if result.get("talk", (None, None))[1] != q["id"]:
            result["seek"] = (f"Meet {q['name']} at {q['place']} and speak directly",
                              (q["id"], q["place"]))
    if "civ" in w:
        result.update(progress.options(w,p))
    if "lands" in w:
        result.update(frontier.options(w,people,p))
    if p.get("town") == "Orbit":
        for task in (*GATHER, "build", "restore", "smelt", "generate"):
            result.pop(task,None)
        if "visit" in result:
            place = "Market" if p["place"]=="Commons" else "Commons"
            result["visit"] = (f"Meet neighbors at {place}", place)
    if "names" in w:
        result.update(naming.options(w,people,p))
    if "life" in w:
        result = life.choices(w, people, p, result)
    if "community" in w and p["age"] >= 18:
        result.update(civic.options(w, people, p, result))
        result.update(civic.districts.industry(w,p))
        result.update(ecology.options(w,p))
    elif "community" in w and p["age"]>=6:
        civic.culture.options(w, people, p, {}, result)
    if "agency" in w:
        result = agency.menu(w,people,p,result)
        if w["agency"]["version"]>=2:
            result=agency.transit.restrict(w,p,result)
        if p.get("childless"):
            result.pop("raise",None)
            result.pop("adopt_ward",None)
    keys = list(result)
    rng.shuffle(keys)
    return {key: result[key] for key in keys}


def options(world, people, p):
    return {k: naming.display(world,v[0]) if k not in naming.ACTIONS else v[0]
            for k, v in _choices(world, people, p).items()}


def great_drive(person, choices):
    profile = person.get("great")
    if not profile:
        return ""
    _, _, preferred = GREAT_DRIVES[profile["key"]]
    relevant = [key for key in preferred if key in choices]
    detail = (f"Your lasting drive as a {profile['title']}: {profile['drive']} "
              "This drive carries unusual weight even when your immediate motivation changes.")
    if relevant:
        detail += (f" Give serious weight to these available actions: {', '.join(relevant)}. "
                   "Consider your condition and whether the action can make progress.")
    return detail


def _emerge_great_person(w, people, messages, events):
    schedule = w.get("great_people")
    if not schedule or w["tick"] < schedule["next"]:
        return
    tick = w["tick"]
    rng = random.Random(761003 + tick)
    schedule["next"] = tick + rng.randint(40, 90)
    living = [p for p in people if p.get("died") is None]
    active = {p["great"]["key"] for p in living if "great" in p}
    candidates = sorted((p for p in living if p["age"] >= 18 and "great" not in p),
                        key=lambda p: p["id"])
    if len(active) >= 3 or not candidates:
        return
    person = rng.choice(candidates)
    key = rng.choice([key for key in GREAT_DRIVES if key not in active])
    title, drive, _ = GREAT_DRIVES[key]
    person["great"] = dict(key=key, title=title, drive=drive, since=tick)
    schedule["emerged"] += 1
    detail = f"{person['name']} emerged as a great {title.lower()}. {drive}"
    messages[person["id"]].append(detail)
    events.append(detail)


def context(world, people, p):
    """Short public information and the resident's own strongest ties."""
    w = world
    own = p["relationships"]
    contacts = sorted((q for q in people if str(q["id"]) in own),
                      key=lambda q: -abs(own[str(q["id"])]))[:4]
    ties = ", ".join(f"{q['name'].split()[0]} {own[str(q['id'])]:+d} at {q['place']}" + (f" ({q['town']})" if q.get("town")!=p.get("town") else "") for q in contacts)
    votes = ", ".join(f"{k} {v}" for k, v in w["votes"].items())
    stocks = ", ".join(f"{k} {v}" for k, v in w["stocks"].items())
    return (f"Shared pantry {w['food']}/{w['pantry_capacity']}, "
            f"wood {w['wood']}, stone {w['stone']}, treasury {w['treasury']}. "
            f"Sources: {stocks}. Each turn eat 1 food (pantry covers shortages if able); "
            "personal surplus above 7 goes to pantry. Labor costs 15 energy; "
            "wage 1 coin for building, mining or logging while funded. Building uses 2 wood "
            "and 2 stone. Night: recover 12 energy, pay 1 coin tax if above 2. "
            f"Food law: {w['policy']} ({POLICIES[w['policy']]}/6 shared); "
            f"nightly vote: {votes}. Your bonds: {ties or 'none'}."
            + (progress.context(w,p) if "civ" in w else "")
            + (" "+frontier.context(w,p) if "lands" in w else "")
            + frontier.employment_report(w))


def _bond(person, partner, change):
    key = str(partner["id"])
    ties = person["relationships"]
    ties[key] = min(100, max(-100, ties.get(key, 0) + change))


def _interaction(rng, a, b, action, speech):
    """Exchange resources or words; return an event visible to both parties."""
    skill = ROLES.get(a["role"])
    if action == "talk":
        detail = "spoke to"
        changes = (3, 6 if skill == "talk" else 3)
    elif action == "share" and a["food"] > 0:
        a["food"] -= 1
        b["food"] += 1
        detail = "gave 1 food to"
        changes = (4, 12 if skill == "share" else 8)
    elif action == "trade" and a["coins"] >= 1 and b["food"] >= 3:
        a["food"] += 2
        a["coins"] -= 1
        b["food"] -= 2
        b["coins"] += 1
        detail = "bought 2 food for 1 coin from"
        changes = (2, 5 if skill == "trade" else 2)
    elif action == "steal":
        if b["food"] >= 2 and rng.random() < .60:
            a["food"] += 2
            b["food"] -= 2
            detail = "stole 2 food from"
        else:
            detail = "failed to steal food from"
        changes = (-5, -23)
    else:
        detail = f"lacked supplies for {action} with"
        changes = (0, 0)
    _bond(a, b, changes[0])
    _bond(b, a, changes[1])
    line = f"{a['name']} {detail} {b['name']}."
    if speech:
        line += f" {a['name'].split()[0]} said “{speech}”"
    return line


def _labor(w, p, action, target, events):
    """Settle one work order. A failed order costs no supplies or energy."""
    known = w.get("civ",{}).get("known",{})
    specialist = ROLES[p["role"]] == action
    tool = frontier.tool_bonus(p,action) if "lands" in w else 0
    if action == "build":
        project = w["projects"][target]
        p["place"] = project["place"]
        if min(w["wood"], w["stone"]) < 2:
            return f"Could not build {target}; other workers used the last materials."
        w["wood"] -= 2
        w["stone"] -= 2
        gain = (2 if specialist else 1) + tool
        project["progress"] += gain
        result = f"Added {gain} work to {target} using 2 wood and 2 stone."
        if project["progress"] >= project["goal"]:
            project["level"] += 1
            project["progress"] -= project["goal"]
            project["goal"] += 8
            if target == "Granary":
                w["pantry_capacity"] += 60
            events.append(f"{p['name']} finished {target} level {project['level']}. "
                          f"{project['benefit']}.")
            result += f" Completed level {project['level']}."
    else:
        place, item, base = GATHER[action]
        p["place"] = place
        bonus = 2 if (action=="log" and "mill" in known) or (action=="mine" and "rail" in known) else 0
        gain = min(w["stocks"][place], base + bonus + 2 * specialist + tool - life.impairment(p))
        if item != "food":
            gain = min(gain, 1000 - w[item])
        if action == "log" and "community" in w:
            local = w["community"]["towns"][p["town"]]
            reserve = 25 if w["community"]["councils"][p["town"]]["conservation"] else 0
            gain = min(gain,max(0,local["forest"]-reserve))
            local["forest"] -= gain
        if gain == 0:
            if "employment" in w:
                cause = "Source depleted" if not w["stocks"][place] else "Storage full"
                return f"No {item} collected at {place}. {cause}."
            return f"No {item} collected at {place}. Source depleted or stores full."
        w["stocks"][place] -= gain
        if item == "food":
            shared = min(POLICIES[w["policy"]], gain - 1)
            w["food"] += shared
            p["food"] += gain - shared
            result = f"Collected {gain} food at {place}, contributed {shared} to the pantry."
        else:
            w[item] += gain
            result = f"Delivered {gain} {item} from {place}."
    if tool:
        result += " " + frontier.wear(p,action).strip()
    cost = 11 if action in ("log","mine") and "bronze" in known else 15
    p["energy"] -= cost
    result += f" Spent {cost} energy."
    if action not in ("harvest", "fish"):
        if w["treasury"] > 0:
            p["coins"] += 1
            w["treasury"] -= 1
            result += " Earned 1 coin."
        else:
            result += " Treasury empty; no wage."
    return result


def _night(w, order, messages, events):
    votes = w["votes"]
    winners = [k for k, n in votes.items() if n == max(votes.values())]
    if len(winners) == 1 and winners[0] != w["policy"]:
        w["policy"] = winners[0]
        events.append(f"{w['policy']} won the vote, with {max(votes.values())} of "
                      f"{sum(votes.values())} ballots. {POLICIES[w['policy']]} of "
                      "each six gathered rations now go to the pantry.")
    elif any(votes.values()):
        events.append(f"After {sum(votes.values())} ballots, {w['policy']} remains in force.")
    w["ballots"].clear()
    w["votes"] = dict.fromkeys(POLICIES, 0)
    # Coin supply is conserved. Residents with savings return one coin daily
    # to fund public wages. Work on the next shift depends on available funds.
    for p in order:
        if p["coins"] > 2:
            p["coins"] -= 1
            council = w.get("community",{}).get("councils",{}).get(p.get("town"))
            if council and council["autonomy"]:
                council["funds"] += 1
            else:
                w["treasury"] += 1
            messages[p["id"]].append("Paid 1 coin in tax.")
        gain = min(12, 100 - p["energy"])
        p["energy"] += gain
        if gain:
            messages[p["id"]].append(f"Recovered {gain} energy overnight.")
    civ = w.get("civ",{})
    cooled = "cold" in civ.get("known",{}) and civ["power"]>=5
    spoiled = w["food"] // (40 if cooled else 10)
    w["food"] -= spoiled
    if spoiled:
        events.append(f"{spoiled} rations spoiled overnight.")


def _advance(w, rng, events):
    w["tick"] += 1
    w["phase"] = PHASES[w["tick"] % 4]
    w["day"] = 1 + w["tick"] // 4
    season = w["tick"] // 28 % 4
    if w["season"] != SEASONS[season]:
        w["season"] = SEASONS[season]
        events.append(f"{w['season']} begins in Alderfall.")
    if w["phase"] == "Morning":
        if w.get("ruleset", 1) >= 2:
            rng = random.Random(2718289 + w["tick"])
        w["weather"] = rng.choice(("Clear", "Clear", "Cloudy", "Windy", "Rain", "Storm",
                                   "Snow" if season == 3 else "Rain"))
        if w["weather"] in ("Snow", "Storm"):
            events.append(f"{w['weather']} slows the return of fish and fruit.")
    # Each shift replenishes only a fraction of the local source. Bad weather
    # and winter can be weathered by storing surplus or building improvements.
    rate = {"Orchards": (76, 85, 92, 38)[season], "Harbor": (66, 57, 54, 48)[season],
            "Woodlands": 39, "Quarry": 37}
    if w["weather"] in ("Snow", "Storm"):
        rate["Orchards"] //= 2
        rate["Harbor"] //= 2
    elif w["weather"] == "Rain":
        rate["Orchards"] += 12
    for project in w["projects"].values():
        if project["place"] in rate:
            rate[project["place"]] += 2 * project["level"]
    if "civ" in w:
        progress.yields(w,rate)
    for place, amount in rate.items():
        w["stocks"][place] = min(CAP[place], w["stocks"][place] + amount)


def _ledger(w, p, partner):
    out = {k: w[k] for k in ("food", "wood", "stone", "treasury", "pantry_capacity")}
    for name, project in w["projects"].items():
        for field in ("level", "goal", "progress"):
            out[f"{name} {field}"] = project[field]
    for key in ("stocks", "votes"):
        out.update({f"{name} {key}": v for name, v in w[key].items()})
    for q in (p, partner):
        if q is not None:
            for k in ("place", "energy", "food", "coins", "belief", "motivation"):
                out[f"{q['name']} · {k}"] = q[k]
            if partner is not None:
                other = p if q == partner else partner
                out[f"{q['name']} → {other['name']}"] = q["relationships"].get(str(other["id"]), 0)
    if "civ" in w:
        out.update(progress.ledger(w,p))
    if "lands" in w:
        out.update(frontier.ledger(w,p))
    return out


def resolve(world, people, decisions, audit=None, enable=False, registry=False, expansion=False,
            survival=False, employment=False, community=False, incoming=None, justice=False, version=0, link=None):
    """Apply exactly one complete turn, returning effects, public events, links.

    Input must contain an allowed action for every resident. This preflight
    happens before mutating any state, so invalid model output can be retried.
    """
    w = world
    # Boundary flags let old turns replay with their original rules and wording.
    employment = employment or "employment" in w
    new_rules = w.get("ruleset", 1) >= 2
    by_id = {p["id"]: p for p in people}
    if set(by_id) != set(decisions):
        raise ValueError("Expected one decision per person")
    bindings, alternatives = {}, {}
    for pid, p in by_id.items():
        act = decisions[pid]["action"]
        page = decisions[pid].get('page')
        if page and ('agency' not in w or page.split(':')[0] not in agency.domains(w,p)):
            raise ValueError("Unavailable domain")
        available = _choices(w, people, agency.view(p,page))
        if act not in available:
            raise ValueError(f"Invalid action {act!r} for {pid}")
        bindings[pid] = available[act][1]
        if act=='dedicate':
            nomination=naming.dedication(w,p,decisions[pid].get('speech',''))
            bindings[pid]=nomination or None
        if employment and act == "tend":
            fallback = decisions[pid].get("fallback", "")
            if fallback != "" and (fallback not in FALLBACKS or fallback not in available):
                raise ValueError(f"Invalid fallback {fallback!r} for {pid}")
            alternatives[pid] = (fallback, available[fallback][1] if fallback else None)

    if 'agency' in w:
        w['agency']['entries']=[]
        for pid,p in by_id.items():
            page=decisions[pid].get('page')
            if page:
                p.update(agency.view(p,page))
    rng = random.Random(930001 + w["tick"])
    order = [by_id[i] for i in sorted(by_id)]
    rng.shuffle(order)
    if employment:
        w["employment"] = {}
    messages = {pid: [] for pid in by_id}
    events, links = [], []
    babies = []
    if "life" in w:
        w["life"]["gathered"] = 0
    counts = {}
    if "foreign" in w:
        w['foreign']['dispatches'] = []
    social = "community" in w
    if social:
        w["community"]["metrics"] = dict(generated=0, wasted=0)
    for rank, p in enumerate(order, start=1):
        pid = p["id"]
        decision, target = decisions[pid], bindings[pid]
        action = decision["action"]
        denial = ""
        if pid in alternatives:
            fallback, fallback_target = alternatives[pid]
            record = w["employment"].setdefault(target, frontier.job_counts())
            record["applications"] += 1
            blocked, denial = frontier.production_block(w, target)
            record[blocked or "filled"] += 1
            if blocked and fallback:
                action, target = fallback, fallback_target
        partner = by_id.get(target[0] if action == "seek" else target) if not agency.handles(action) and action!="dedicate" else None
        if audit is not None:
            original = _ledger(w, p, partner)
        if action == "steal" or (action == "harvest" and not new_rules):
            counts[action] = counts.get(action, 0) + 1
        if social:
            before = (w['civ']['power'], w['stocks']['Orchards'], w['civ']['soil'], w['civ']['pollution'])
        if agency.handles(action):
            result = agency.act(w,by_id,p,action,target,decision,messages,events,links)
        elif action in ecology.ACTIONS:
            result = ecology.act(w,p,action)
        elif action in civic.ACTIONS or any(action in m.ACTIONS for m in civic.MODULES):
            result = civic.act(w, by_id, p, action, target, decision, messages, events, links)
        elif denial and action == "tend":
            result = denial + " No energy spent. No fallback chosen."
        elif action in naming.ACTIONS:
            result = ""
        elif action in life.ACTIONS:
            result = life.act(w, people, p, action, target, babies, events, messages, links)
        elif action in frontier.ACTIONS:
            result = frontier.act(w, people + babies, p, action, target, events)
        elif action in progress.ACTIONS:
            result = progress.act(w,p,action,target,events)
        elif action in GATHER or action == "build":
            fruit_before = w["stocks"]["Orchards"]
            result = _labor(w, p, action, target, events)
            if new_rules and action == "harvest" and w["stocks"]["Orchards"] < fruit_before:
                counts[action] = counts.get(action, 0) + 1
        elif action == "rest":
            gain = min(100 - p["energy"], _rest(w,p))
            p["energy"] += gain
            result = f"Rested at {p['place']}, recovered {gain} energy."
        elif action == "visit":
            p["place"] = target
            result = f"Traveled to {target}."
        elif action == "vote":
            w["votes"][target] += 1
            w["ballots"][str(pid)] = target
            p["place"] = "Commons"
            result = f"Voted for {target} at the Commons."
        else:
            verb = action
            if action == "seek":
                target, p["place"] = target
                verb = "talk"
            prior_food = p["food"]
            result = _interaction(rng, p, by_id[target], verb, decision.get("speech", ""))
            if social and action=="steal" and p["food"]>prior_food and p["town"]!="Orbit":
                civic.council.incident(w, by_id[target], p)
            messages[target].append(result)
            links.append({"actor": pid, "target": target, "detail": result})
        if social:
            civic.record(w, p, action, before, result, messages)
            if w.get("agency",{}).get("version",0)>=2 and not result.startswith(("Blocked:", "No ", "Supplies,")):
                agency.wellbeing.exposure(w,p,action,messages)
        if denial and action != "tend":
            result = f"{denial} Fallback {action}: {result}"
        if p.get("town") == "Orbit" and p["place"] not in ("Commons","Market","Harbor"):
            p["place"] = "Market"
        if result:
            messages[pid].insert(0, result)
        for field in ("belief", "motivation"):
            value = (decision.get(field) or "").strip()
            if value and not decision.get("page"):
                p[field] = value
        if audit is not None:
            settled = _ledger(w, p, partner)
            audit[pid] = dict(rank=rank, seed=930001+w["tick"], target=target,
                              changes={k: [v, settled[k]] for k, v in original.items()
                                       if v != settled[k]})
            if action=="dedicate" and target:
                audit[pid]["target"]=list(target)
            if agency.handles(action):
                audit[pid]['outcome']='blocked' if result.startswith('Blocked:') else 'settled'
            if pid in alternatives:
                audit[pid].update(target=bindings[pid], blocked=blocked,
                                  fallback=fallback, fallback_target=fallback_target,
                                  fallback_used=bool(blocked and fallback))
            if "life" in w or employment:
                audit[pid]["total"] = len(order)

    # All collected and donated rations are available before anyone eats.
    for p in order:
        extra = max(0, p["food"] - 7)
        if extra:
            p["food"] -= extra
            w["food"] += extra
            messages[p["id"]].append(f"Sent {extra} surplus to the pantry.")
    helped = hungry = 0
    meal_order = order
    if employment:
        # Neither work priority nor RNG draws for actions/weather affect meals.
        meal_seed = 1800001 + w["tick"]
        meal_order = [by_id[i] for i in sorted(by_id)]
        random.Random(meal_seed).shuffle(meal_order)
    for meal_rank, p in enumerate(meal_order, 1):
        if employment and audit is not None:
            audit[p["id"]].update(meal_rank=meal_rank, meal_seed=meal_seed)
        source = None
        if p["food"] > 0:
            p["food"] -= 1
            source = "personal"
            messages[p["id"]].append("Ate 1 ration.")
        elif social and w['community']['towns'].get(p['town'],{}).get('stock',{}).get('food'):
            w['community']['towns'][p['town']]['stock']['food'] -= 1
            source = "town"
            messages[p["id"]].append("Ate from town reserves.")
        elif w["food"] > 0:
            helped += 1
            source = "pantry"
            w["food"] -= 1
            messages[p["id"]].append("Ate from the pantry.")
        else:
            hungry += 1
            loss = min(12, p["energy"])
            p["energy"] -= loss
            messages[p["id"]].append(f"No meal. Lost {loss} energy.")
        if "life" in w:
            life.meal(p, source, messages)
    if hungry:
        events.append(f"The pantry ran dry. {hungry} residents missed a meal.")
    elif helped:
        events.append(f"The pantry served {helped} residents this shift.")
    overflow = max(0, w["food"] - w["pantry_capacity"])
    if social:
        w['community']['metrics']['wasted'] = overflow
    if overflow:
        w["food"] -= overflow
        events.append(f"Storage full. {overflow} excess rations went to waste.")
    if counts.get("steal"):
        events.append(f"Residents reported {counts['steal']} theft attempts.")
    if w["phase"] == "Night":
        _night(w, order, messages, events)
    if "civ" in w:
        progress.after_shift(w,order,counts,hungry,messages,events)
    if "names" in w:
        for entries in messages.values():
            entries[:] = [naming.display(w,entry) for entry in entries]
        for item in links:
            item["detail"] = naming.display(w,item["detail"])
        events[:] = [naming.display(w,event) for event in events]
        naming.settle(w,people + babies,decisions,bindings,messages,events,audit)
    if "life" in w:
        life.finish(w, people, babies, messages, events, links, hungry)
    _advance(w, rng, events)
    if enable and "civ" not in w:
        progress.begin(w,people,events)
    if expansion and "lands" not in w:
        frontier.begin(w,people)
    if employment:
        # A town can be founded or expanded during settlement.
        for name, site in w.get("lands", {}).items():
            if site["founded"] is not None:
                stats = w["employment"].setdefault(name, frontier.job_counts())
                stats["capacity"] = site["level"]
    if registry and "names" not in w:
        naming.begin(w,people)
    if survival and "life" not in w:
        life.begin(w, people, events)
        w["life"]["missed"] = hungry
        if "civ" in w:
            w["civ"]["missed"] = hungry
    _emerge_great_person(w, people, messages, events)
    if social:
        civic.finish(w, people, messages, events)
    elif community:
        civic.begin(w, people, 2 if community is True else community)
        if w['community']['version'] >= 2:
            w['community']['metrics']['wasted'] = overflow
            w['community']['outages'] = [int(bool(w['civ']['shortage']))]
        events.append("The civic register opened. Residents can organize and make agreements.")
    if justice and 'community' in w:
        civic.council.justice.begin(w)
    if "community" in w and (justice or "wildlife" in w["community"]):
        ecology.finish(w,people,messages)
    if 'foreign' in w:
        civic.diplomacy.receive(w,incoming or [],events)
    w.pop('_honorees',None)
    agency.finish(w,people,messages,events,version)
    if link and 'foreign' not in w:
        civic.diplomacy.register(w,link['name'],link['neighbors'])
        w['foreign'].update(language=link['language'],linked=w['tick'])
    effects = {pid: " ".join(parts) for pid, parts in messages.items()}
    return effects, events, links
