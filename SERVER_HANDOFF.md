# Server trial for Emergent Worlds

Use a separate checkout of dev. Leave the running service, main branch and
live database alone during this trial. Record the commit, model weight hash,
context size, inference settings and source turn alongside the results.

## Reproduce local checks

```bash
python3 -m unittest discover
python3 go.py --self-test
python3 stress.py
node --check web/app.js
node --check web/view.js
```

The default stress run uses synthetic choices with food and energy priorities.
It replayed 120 turns and 18,721 decisions locally. Vary --seed for other draws.
This checks accounting and replay. Unassisted random choices can drive a world
to extinction. Measure model behavior separately.

## Compare two copies of the same settled history

Set SOURCE to a consistent SQLite backup of Alderfall. Use SQLite's online
backup facility if the service is writing. Allow room for two more archives,
their journals and new turns. Keep all archives private. Accepted prompts,
replies and memories survive the fork. A fork omits pending work and failed
attempts and rewrites gift request IDs, so retain the original backup for recovery.

Use an isolated llama.cpp completion endpoint on the trial host. Set EW_MODEL_PORT
and, if required, EW_MODEL_KEY in the shell. Choose EW_PARALLEL for the available
slots. This runs 24 shifts total, roughly 2,400 calls at 100 residents plus retries.
Use a pre-activation source for the control.

```bash
set -eu
: "${SOURCE:?Set SOURCE to the backup path}"
: "${EW_MODEL_PORT:?Set EW_MODEL_PORT to the trial model port}"
export EW_MODEL_PORT
trial=$(mktemp -d)
echo "$trial"
python3 lab.py fork "$SOURCE" "$trial/control"
python3 lab.py fork "$trial/control/alder.sqlite3" "$trial/civic"
for arm in control civic; do
  export EW_DB="$trial/$arm/alder.sqlite3"
  set --
  if [ "$arm" = civic ]; then set -- --society; fi
  start=$(python3 -c 'import archive; print(archive.latest(archive.connect(True))["tick"]+1)')
  python3 simulate.py "$@" --turns 12 --seed 429
  python3 verify.py --start "$start"
  python3 lab.py report "$EW_DB" --start "$start" > "$trial/$arm.json"
done
python3 observer.py --archive "$trial/civic/alder.sqlite3" --port 17882
```

Open the loopback observer through an SSH tunnel. Confirm both reports contain
12 shifts. The first civic settlement activates the rules for subsequent decisions.
Compare prompt p95 and maximum plus reply allowance against each slot. Inspect
retries, failed requests, repeated explanations, meals, power shortages and
generation offers versus selections. Review actual agreements and freight outcomes.
A seed controls requests but cannot guarantee identical model responses. Extend
the trial across several seasons before drawing conclusions about balance.

## Server and release checks

- Exercise Society, historical deep links, map playback, graph navigation and
  favorites on desktop and mobile. Check reconnects and a return to live view.
- Run the paired and linked examples in [implementation status](IMPLEMENTATION_STATUS.md)
  with installed Ollama models. Restart between shifts and verify both histories.
- Build the public site with `python3 public/build.py NEW_OUTPUT_DIRECTORY`.
  Test the relay and the snapshot and trends routes in public/civ.conf on staging.
  Run nginx -t before reloading. Check packaged builds on each supported OS.
- Report findings before production promotion. For a later approved cutover,
  stop the writer at a settled boundary and retain the matching code, config
  and complete database backup. Activation persists even if --society is removed.
  To roll back, stop the new writer and restore the previous code and backup
  together in a clean directory. Keep the newer history separately. Restoring
  the backup drops subsequent turns from the active timeline.

## Remaining development

Freight supplements shared stocks. There is no passenger ticket simulation.
Institutions use predefined motions and policies. Focus spends a shift choosing
a field. Scenarios use declarative settings and forks run through the CLI.
International migration and federal governance remain open. See the
[feature notes](IMPLEMENTATION_STATUS.md) for limits by subsystem.
