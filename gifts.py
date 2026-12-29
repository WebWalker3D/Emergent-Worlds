"""Voluntary owner gifts delivered between shifts, with a replayable public ledger.

The launcher queues intents on its own connection. The simulation worker calls
apply inside the transaction that saves the next world and 100 stateframes.
No function here commits a transaction or exposes the private request ID.
"""
import re

RESOURCES = {"food": "Food", "wood": "Timber", "stone": "Stone",
             "metal": "Metal", "power": "Power", "parts": "Parts"}
PERSONAL = {"food": "Food", "energy": "Energy"}
MAX_AMOUNT = 1000
_INDUSTRY = {"metal", "power", "parts"}
_PUBLIC = "id, resource, amount, pid, requested_tick, tick, prior, result, credited, detail"


def initialize(db):
    db.execute("""
        CREATE TABLE IF NOT EXISTS gifts (
            id INTEGER PRIMARY KEY,
            request_id TEXT NOT NULL UNIQUE,
            resource TEXT NOT NULL,
            amount INTEGER NOT NULL CHECK(amount BETWEEN 1 AND 1000),
            pid INTEGER CHECK(pid BETWEEN 1 AND 100),
            requested_tick INTEGER NOT NULL,
            tick INTEGER CHECK(tick > requested_tick),
            prior INTEGER, result INTEGER, credited INTEGER,
            detail TEXT NOT NULL DEFAULT '',
            CHECK(credited BETWEEN 0 AND amount AND result = prior + credited)
        )
    """)
    db.execute("CREATE INDEX IF NOT EXISTS gift_turn ON gifts(tick, id)")


def _exists(db):
    return db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='gifts'").fetchone()


def _public(row):
    gid, resource, amount, pid, requested, tick, prior, result, credited, detail = row
    return dict(id=gid, resource=resource, amount=amount, pid=pid, requested_tick=requested,
                status="pending" if tick is None else "applied", tick=tick,
                before=prior, after=result, applied=credited, detail=detail,
                overflow=None if credited is None else amount - credited)


def enqueue(db, request_id, resource, amount, pid=None):
    """Queue once. Retrying the same intent returns its current public receipt."""
    if type(request_id) is not str or not re.fullmatch(r"[a-zA-Z0-9._:-]{1,128}", request_id):
        raise ValueError("Invalid request ID.")
    if pid is not None and (type(pid) is not int or not 1 <= pid <= 100):
        raise ValueError("Choose a resident from 1 to 100.")
    if type(resource) is not str or resource not in (RESOURCES if pid is None else PERSONAL):
        raise ValueError("Invalid resource for this recipient.")
    if type(amount) is not int or not 1 <= amount <= MAX_AMOUNT:
        raise ValueError(f"Choose a whole amount between 1 and {MAX_AMOUNT}.")
    # Taking the write lock and reading the last committed tick in one
    # statement makes the cut-off unambiguous if settlement is in progress.
    db.execute("""
        INSERT INTO gifts(request_id, resource, amount, pid, requested_tick)
        VALUES (?, ?, ?, ?, (SELECT MAX(tick) FROM worlds))
        ON CONFLICT(request_id) DO NOTHING
    """, (request_id, resource, amount, pid))
    row = db.execute(f"SELECT {_PUBLIC} FROM gifts WHERE request_id=?", (request_id,)).fetchone()
    receipt = _public(row)
    if (receipt["resource"], receipt["amount"], receipt["pid"]) != (resource, amount, pid):
        raise ValueError("Request ID already belongs to a different gift.")
    return receipt


def history(db, limit=50, before=None):
    """Page through both pending and applied gifts by descending public ID."""
    if not _exists(db):
        return []
    if type(limit) is not int or not 0 <= limit <= 500:
        raise ValueError("Invalid page size.")
    if before is not None and (type(before) is not int or not 0 <= before < 2**63):
        raise ValueError("Invalid gift cursor.")
    clause, params = ("", (limit,)) if before is None else ("WHERE id<?", (before, limit))
    return [_public(row) for row in db.execute(
        f"SELECT {_PUBLIC} FROM gifts {clause} ORDER BY id DESC LIMIT ?", params)]


def at_turn(db, tick, pid=None):
    """Read receipts in delivery order, optionally filtering to one person's view."""
    if not _exists(db):
        return []
    return [_public(row) for row in db.execute(
        f"""SELECT {_PUBLIC} FROM gifts
            WHERE tick=? AND (? IS NULL OR pid IS NULL OR pid=?) ORDER BY id""",
        (tick, pid, pid))]


def _target(world, residents, pid, resource):
    if pid is not None:
        person = residents[pid]
        return person, 7 if resource == "food" else 100, person["name"]
    if resource in _INDUSTRY:
        # An old world without workshops cannot accept industrial inputs.
        return world.get("civ"), 500 if "civ" in world else 0, "public stores"
    if resource == "food":
        return world, world["pantry_capacity"], "the pantry"
    return world, 1000, "public stores"


def _deliver(world, people, events, records, *, replaying=False):
    residents = {p["id"]: p for p in people}
    for record in records:
        pid, key, amount = record["pid"], record["resource"], record["amount"]
        target, cap, recipient = _target(world, residents, pid, key)
        before = target[key] if target is not None else 0
        added = min(amount, max(0, cap - before))
        after = before + added
        if replaying:
            if (before, after, added) != (record["before"], record["after"], record["applied"]):
                raise ValueError(f"Gift #{record['id']} did not reproduce its stored outcome.")
        else:
            label = (PERSONAL if pid is not None else RESOURCES)[key].lower()
            detail = f"Owner gift #{record['id']} added {added} {label} to {recipient}."
            if added < amount:
                detail += f" {amount - added} exceeded capacity."
            record.update(tick=world["tick"], status="applied", before=before, after=after,
                          applied=added, overflow=amount-added, detail=detail)
        if added:
            target[key] = after
        events.append(record["detail"])


def apply(db, world, people, events):
    """Deliver queued gifts in submission order. The caller saves and commits."""
    if not _exists(db):
        return []
    # A Python sqlite3 context manager by itself does not start a transaction.
    # Acquire the worker's writer lock before selecting the pending batch.
    if not db.in_transaction:
        db.execute("BEGIN IMMEDIATE")
    records = [_public(row) for row in db.execute(
        f"SELECT {_PUBLIC} FROM gifts WHERE tick IS NULL AND requested_tick<? ORDER BY id",
        (world["tick"],))]
    if records:
        _deliver(world, people, events, records)
        db.executemany("""
            UPDATE gifts SET tick=:tick, prior=:before, result=:after, credited=:applied,
                             detail=:detail WHERE id=:id AND tick IS NULL
        """, records)
    return records


def replay(db, world, people, events):
    """Reproduce this historical boundary without reading pending gifts or writing SQL."""
    records = at_turn(db, world["tick"])
    _deliver(world, people, events, records, replaying=True)
    return records


def remember(records, effects):
    """Keep a short personal receipt near the start of each affected memory."""
    summaries = {}
    for r in records:
        if r["pid"] is None or r["status"] != "applied":
            continue
        totals = summaries.setdefault(r["pid"], {})
        added, overflow = totals.get(r["resource"], (0, 0))
        totals[r["resource"]] = added + r["applied"], overflow + r["overflow"]
    for pid, totals in summaries.items():
        items = [f"{added} {key}" + (f" ({extra} over capacity)" if extra else "")
                 for key, (added, extra) in totals.items()]
        effects[pid] = "Owner gifts added " + " and ".join(items) + ". " + effects[pid]
    return effects
