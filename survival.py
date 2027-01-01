"""Physical health and voluntary family formation, applied at settled boundaries.

All transitions are deterministic given the public state and the chosen actions.
The first boundary enables these rules prospectively for an existing world.
"""
import random

YEAR = 112                      # four turns per day, four seven-day seasons
TARGET = 100                      # default living population limit
MAX_POPULATION = 1000             # absolute ceiling, including growth scenarios
ACTIONS = {"forage", "call", "learn", "raise"}


def _person(p, born=0, parent=None):
    p.update(born=born, generation=parent["generation"] + 1 if parent else 1,
             parent=parent["id"] if parent else None, children=[], died=None, cause=None,
             health=100, nutrition=100, hunger=0, condition="Healthy", last_meal=None)
    # Spread founder birthdays across the year. Children age on their birth date.
    p["birthday"] = born % YEAR if born else (p["id"] * 73) % YEAR
    p["lifespan"] = random.Random(92761 + p["id"]).randint(84, 100)


def begin(w, people, events):
    if "life" in w:
        return
    w["life"] = dict(since=w["tick"], births=0, deaths=0, target=TARGET,
                     next_id=max((p["id"] for p in people), default=0)+1,
                     year=w["tick"]//YEAR+1, missed=w.get("civ", {}).get("missed", 0),
                     gathered=0, memorial={}, retired_names=[])
    for p in people:
        _person(p)
    events.append("Health, nutrition, aging and families are now tracked. Earlier missed meals carry no retroactive penalties.")


def condition(health, nutrition, hunger):
    if health <= 0:
        return "Deceased"
    if health <= 25 or nutrition == 0:
        return "Critical"
    if health <= 55 or nutrition <= 28:
        return "Ill"
    if nutrition <= 64:
        return "Malnourished"
    return "Hungry" if hunger else "Healthy"


def impairment(p):
    status = p.get("condition")
    return 2 if status in ("Critical", "Ill") else int(status == "Malnourished")


def forecast(p, ate):
    """Single source of truth for physical outcomes and the model's risk display."""
    nutrition = max(0, min(100, p["nutrition"] + (8 if ate else -12)))
    hunger = 0 if ate else p["hunger"] + 1
    if ate:
        change = 4 if nutrition >= 56 else 0
    else:
        change = -12 if not nutrition else -6 if nutrition <= 28 else -2 if nutrition <= 64 else 0
    health = max(0, min(100, p["health"] + change))
    return health, nutrition, hunger, condition(health, nutrition, hunger)


def meal(p, source, messages):
    old_health, old_nutrition, prior = p["health"], p["nutrition"], p["condition"]
    p["last_meal"] = source
    health, nutrition, hunger, status = forecast(p, source is not None)
    p.update(health=health, nutrition=nutrition, hunger=hunger, condition=status)
    summary = f"Nutrition {old_nutrition}→{nutrition}, health {old_health}→{health}."
    if hunger:
        summary += f" {hunger} consecutive missed meal{'s' if hunger != 1 else ''}."
    if prior != status or hunger or health != old_health or old_nutrition != nutrition:
        messages[p["id"]].append(f"{summary} {status}.")


def context(w, people, p):
    health, nutrition, _, status = forecast(p, False)
    after_food = forecast(p, True)
    penalty = impairment(p)
    detail = (f"Body: {p['condition']}, health {p['health']}/100, nutrition {p['nutrition']}/100, "
              f"consecutive meals missed {p['hunger']}. Each shift one ration from your own food, "
              f"then pantry if available ({w['food']} for {len(people)} people). "
              f"If fed: health {after_food[0]}, nutrition {after_food[1]}. "
              f"If unfed: lose up to 12 energy, health {health}, nutrition {nutrition} ({status}). "
              "Hunger continues at zero energy. Zero health means permanent death. "
              "Talk and meetings change bonds only. A promise does not deliver food. "
              "Harvest and fishing need 15 energy.")
    if w.get("ruleset", 1) >= 2:
        unfed = sum(q["food"] == 0 for q in people)
        shortfall = max(0, unfed - w["food"])
        pending = (f"The pantry is short by {shortfall} ration{'s' if shortfall != 1 else ''} before actions."
                   if shortfall else "The pantry can currently cover them.")
        missed = w["life"]["missed"]
        detail += (f" {unfed} resident{'s have' if unfed != 1 else ' has'} no personal ration. {pending}"
                   f" {missed} resident{'s' if missed != 1 else ''} missed a meal last shift.")
        if shortfall and not p["food"]:
            detail += (" You risk missing this meal. Give extra weight to an available action that can"
                       " secure food this shift. Harvest, fish or forage can put food in your own stores."
                       " Produce is subject to limited job slots and puts any food in the shared pantry."
                       " If you apply, consider a fallback. A conversation takes the whole shift.")
    if penalty:
        detail += f" Ill health reduces gathering by {penalty} and rest by {8*penalty} energy."
    if p["parent"] or p["children"]:
        family = {q["id"]:q for q in people}
        if p["parent"]:
            parent = family.get(p["parent"])
            detail += f" Parent: {parent['name'] if parent else 'deceased'}."
        if p["children"]:
            living = [family[pid] for pid in p["children"] if pid in family]
            detail += " Living children: " + (", ".join(
                f"{q['name']} age {q['age']} food {q['food']} ({q['condition']})"
                for q in living[:4]) or "none") + "."
    if "aid" in w["life"] and w["tick"] == w["life"]["since"]:
        detail += " " + w["life"]["aid"] + " Already delivered, included in existing balances."
    return detail


def population_limit(w):
    if w.get('growth'):
        # Pre-setting experiments used a 300-person ceiling. Preserve their replay.
        return min(MAX_POPULATION, w.get('growth_limit', 300),
                   sum(t['capacity'] for t in w.get('lands',{}).values()))
    return min(MAX_POPULATION, w['life']['target'])


def _vacancy(w, people, p):
    town = p.get("town", "Alderfall")
    capacity = w.get("lands", {}).get(town, {}).get("capacity", TARGET)
    held=w.get('foreign',{}).get('travel',{}).get('held',{})
    capacity-=list(held.values()).count(town)
    return (len(people)+len(held) < population_limit(w)
            and sum(q.get("town", "Alderfall") == town for q in people) < capacity)


def _supplied(w, p):
    return p["food"] >= 3 or w["food"] >= 3


def choices(w, people, p, options):
    """Restrict dependents to age-appropriate actions. Never choose for an agent."""
    age = p["age"]
    if age < 18:
        allowed = {"rest"} if age < 6 else {"rest", "talk", "share", "rename"}
        options = {key: value for key, value in options.items() if key in allowed}
        adults = [q for q in people if q["age"] >= 18 and q.get("town") == p.get("town")]
        if adults:
            adult = min(adults, key=lambda q: (q["id"] != p["parent"], q["place"] != p["place"], q["id"]))
            options["call"] = (f"Ask {adult['name']} for care. They may share on a later turn", adult["id"])
        if age >= 6:
            options["learn"] = (f"Practice {p['vocation'].lower()} skills and gain experience", None)
    elif (p["health"] >= 75 and p["nutrition"] >= 76 and p["energy"] >= 15
          and _supplied(w, p) and _vacancy(w, people, p)
          and w["tick"] >= p.get("next_family", 0)):
        options["raise"] = ("Welcome and raise a newborn. One vacant bed, 15 energy and 2 rations "
                            "from your spare food or the pantry. The child will need meals every turn", None)
    if age >= 6 and not p["food"] and p.get("town") != "Orbit":
        sites = [k for k in ("Orchards", "Harbor") if w["stocks"][k]]
        if sites:
            site = max(sites, key=lambda k:w["stocks"][k])
            options["forage"] = (f"Gather 1 personal ration at {site} if stocks last. "
                                 "Costs this shift, no energy needed", site)
    return options


def _new_name(w, people, parent, pid):
    """Generate a new given name without taking a living or historical alias."""
    from society import FAMILIES
    reserved = list(w["life"]["retired_names"])
    reserved.extend(name for q in people for name in [q["name"], *q.get("former_names", [])])
    names = w.get("names", {})
    reserved.extend(names.get("labels", {}).values())
    reserved.extend(b["new"] for b in names.get("pending", {}).values())
    used = {name.split()[0].casefold() for name in reserved}
    roots = ("Al", "Ar", "Av", "Bri", "Ca", "Da", "El", "Fin", "Hal", "Il", "Jo", "Jun",
             "Ke", "Ki", "Len", "Lu", "Ma", "Mi", "Na", "No", "Or", "Per", "Ra", "Sa",
             "Sil", "Tal", "Te", "Va", "Vi", "Ya", "Zo")
    endings = ("an", "en", "in", "on", "a", "ia", "is", "rin", "el", "li", "ora", "ra", "wen", "yn")
    rng = random.Random(429 + pid)
    family = parent["name"].split()[-1] if " " in parent["name"] else rng.choice(FAMILIES)
    first = rng.choice(roots) + rng.choice(endings)
    while first.casefold() in used:
        first += rng.choice(endings)
    return f"{first} {family}"


def _birth(w, people, p, babies, events, messages, links):
    from society import ROLES, TRAITS
    # Previously reserved beds count against both the town and population limits.
    if not _vacancy(w, people + babies, p) or not _supplied(w, p):
        return "Could not welcome a child. No spare bed or rations remained. Nothing spent."
    life = w["life"]
    pid = life["next_id"]
    life["next_id"] += 1
    tick = w["tick"] + 1
    rng = random.Random(31977 + pid)
    name = _new_name(w, people + babies, p, pid)
    child = dict(id=pid, name=name, original_name=name, former_names=[], role="Child",
                 trait=rng.choice(TRAITS), age=0, place=p["place"], town=p.get("town", "Alderfall"),
                 energy=75, food=2, coins=0, tool=None, expertise=[0, 0, 0],
                 belief=p["belief"], motivation=f"Learn from {p['name']} and find my own way",
                 relationships={str(p["id"]):50}, vocation=rng.choice([p["role"], rng.choice(list(ROLES))]))
    _person(child, born=tick, parent=p)
    babies.append(child)
    p["children"].append(pid)
    p["relationships"][str(pid)] = 60
    p["next_family"] = tick + YEAR
    p["energy"] -= 15
    source = p if p["food"] >= 3 else w
    source["food"] -= 2
    life["births"] += 1
    detail = (f"{name} was born in {p.get('town','Alderfall')} to {p['name']} "
              f"(generation {child['generation']}).")
    messages[pid] = [detail, f"Received two rations and learned a first belief from {p['name']}."]
    events.append(detail)
    links.append(dict(actor=p["id"], target=pid, detail=detail))
    return detail + " Spent 15 energy and transferred 2 " + ("personal" if source is p else "public") + " rations."


def act(w, people, p, action, target, babies, events, messages, links):
    if action == "forage":
        if not w["stocks"][target]:
            return f"Could not forage. Others had exhausted {target}."
        w["stocks"][target] -= 1
        p["place"] = target
        p["food"] += 1
        w["life"]["gathered"] += 1
        return f"Foraged 1 personal ration at {target}. Spent the shift and no energy."
    if action == "call":
        adult = next(q for q in people if q["id"] == target)
        if p.get("town") == adult.get("town"):
            p["place"] = adult["place"]
        detail = f"{p['name']} asked {adult['name']} for care and food."
        links.append(dict(actor=p["id"], target=target, detail=detail))
        messages[target].append(detail)
        return detail
    if action == "learn":
        i = (p["id"]+w["tick"]) % 3
        p["expertise"][i] += 1
        return f"Practiced {p['vocation'].lower()} skills. Gained 1 {('welfare','industry','knowledge')[i]} experience."
    return _birth(w, people, p, babies, events, messages, links)


def finish(w, people, babies, messages, events, links, missed):
    """Apply birthdays and death after the last action, then distribute estates."""
    life = w["life"]
    tick = w["tick"] + 1
    if w.get('growth'):
        life['target'] = population_limit(w)
    life.update(year=tick//YEAR + 1, missed=missed)
    living, dead = {}, []
    for p in sorted(people, key=lambda q:q["id"]):
        pid = p["id"]
        if tick % YEAR == p["birthday"]:
            p["age"] += 1
            messages[pid].append(f"Turned {p['age']}.")
            if p["age"] == 18:
                p["role"] = p.pop("vocation")
                detail = f"{p['name']} came of age and became a {p['role'].lower()}."
                messages[pid].append(detail)
                events.append(detail)
        if p["health"] <= 0 or p["age"] >= p["lifespan"]:
            cause = "starvation" if p["health"] <= 0 else "old age"
            p.update(died=tick, cause=cause, health=0, energy=0, condition="Deceased")
            life["deaths"] += 1
            life["memorial"][str(pid)] = tick
            life["retired_names"].extend([p["name"], *p.get("former_names", [])])
            detail = f"{p['name']} died of {cause} at age {p['age']}."
            messages[pid].append(detail)
            events.append(detail)
            dead.append(p)
        else:
            living[pid] = p
    living.update({p["id"]:p for p in babies})
    for p in dead:
        pid = p["id"]
        from households import heir_id
        heir = living.get(heir_id(p,living))
        coins, food = p["coins"], p["food"]
        p.update(coins=0, food=0)
        if heir:
            heir["coins"] += coins
            portion = min(food, 7-heir["food"])
            heir["food"] += portion
            food -= portion
            detail = f"{heir['name']} inherited {coins} coins and {portion} rations from {p['name']}."
            messages[heir["id"]].append(detail)
            messages[pid].append(detail)
            links.append(dict(actor=pid, target=heir["id"], detail=detail))
        else:
            w["treasury"] += coins
            messages[pid].append(f"Returned {coins} coins to the treasury.")
        if food:
            added = min(food, max(0, w["pantry_capacity"] - w["food"]))
            w["food"] += added
            messages[pid].append(f"Returned {added} rations to the pantry. {food-added} spoiled.")
        for member in [p["parent"], *p["children"]]:
            if member in living:
                messages[member].append(f"{p['name']} died of {p['cause']}.")
    people.extend(babies)
    if life["gathered"]:
        events.append(f"Residents foraged {life['gathered']} emergency rations.")
    if not living:
        events.append("The last resident has died. The historical record remains available.")
