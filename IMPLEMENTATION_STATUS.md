# Development status

See the [agency ledger](AGENCY.md) for the current extensions, tests and limitations and the [deployment log](DEPLOYMENT.md) for production evidence. The sections below describe the underlying civic systems.

## Civic rules

Opt in with --society. Active adults get rotating community and specialist choices plus
time-sensitive responses. Cooperative names and notices use speech. Commitments
can be declined or withdrawn. A paid offer holds one coin until actual work,
withdrawal or expiry. The Society tab reads the same historical state as settlement.
The archive preserves previous frames while current notices and milestones are bounded.

## Commerce

Town order books reserve rations or coins. Buyers and sellers choose listings.
Residents can open and inherit a bakery, post wages, work shifts, save,
lend, repay or declare insolvency. No automatic purchase or compelled repayment.

## Districts

Town jobs route excess output into local stores while protecting inbound cargo space. Residents can generate power or smelt with town inputs, reserve supplies, dispatch freight, build roads and stations, repair
buildings, replant forests and charge backup substations. Local rations precede
the common pantry. Regional freight is a parallel reserve system, not a replacement
for all shared industrial inputs. Trains move cargo between equipped towns.

## Government and diplomacy

Towns elect stewards and can redirect tax receipts, enable grid wages, protect
woodlands or close freight borders by vote. Stewards negotiate bilateral freight
access. Recorded theft can lead to a claim, mediation, restitution or pardon.
These are municipalities inside one technological world.

## Culture

Writing permits letters and resident texts. Printing distributes texts across
towns. Manuals, teaching, school bonuses, career qualification, traditions,
guardianship and family memories can carry knowledge between residents.
The original civic texts are short works (100 characters). The library retains 60 titles and
the calendar 16 customs. Focus is an optional shift spent selecting a field.

## Observer

Archive supports shareable #history/NUMBER links, recorded town map playback,
settlement bulletins, favorites on this browser, action counts and 48-turn charts.
Profiles show a clickable graph of the ten strongest bonds. Society renders
town reserves, open agreements, public texts and recent outcomes.

## Lab

Use `python3 lab.py fork /path/alder.sqlite3 new-folder --tick 42` to extract and
replay a settled prefix, then `python3 go.py --data new-folder --society`. Only
accepted requests are included. Private gift IDs are replaced. The snapshot
still contains full simulation prompts, replies and memories. Review before sharing.
No public download endpoint is enabled.

Use `python3 lab.py export /path/alder.sqlite3 metrics.jsonl` or
`python3 lab.py run experiment.example.json new-results`. The example assumes
an installed Ollama model and makes real inference calls. Each result row
describes the final shift. Each run folder contains the full metric series.
Use a trusted plan and server. A manifest records Python source hashes and
configuration. Request seeds match by trial, tick, resident and attempt, but model
execution can vary. Use versioned model tags and record weight hashes separately.
A plan may use source and tick instead of scenarios. Already active civic rules
persist on every fork. For a control use an earlier snapshot. Fresh scenarios
support population (2–100), food, wood, stone, treasury, randomize_traits and
growth (bed-limited expansion up to 1,000 for new experiments). Each run uses a separate model cache.

## Linked civilizations

`python3 worlds.py cluster --init worlds.example.json` creates separate saves.
`python3 worlds.py cluster --turns 12 --verify` advances all countries via Ollama.
Restart the latter command to continue. A step delivers dispatches from the
previous boundary only. On interruption the lagging countries complete the
boundary before others advance. Cross-check messages with
`python3 worlds.py cluster --verify`. An individual verify.py run treats imports
as external inputs. Keep linked folders together. Standalone Go cannot advance
a linked save. Progress stops when a country loses its last resident.

Expeditions enable diplomatic messages, aid, reciprocal wood/stone barter,
theory sharing, alliances and embargoes. New linked saves support advance barter invitations. Each side still chooses whether to send goods on the agreed shift. Unmatched offers return the next
shift. Incoming cargo above capacity is reported lost. The countries have
separate names, governments, populations and technology but the same underlying
geography. Agency v4 adds restricted voluntary relocation and federation agreements. Countries retain separate elections.

## Local knowledge

A fresh scenario with `"information": "local"` and society enabled limits the
decision summary to local supplies and dated reports from visits or printing.
Action availability, names and common meal coverage remain visible. Milestones
are ranked by goal terms, current work, shortages, family loss and recency.

## Cooperative governance

Members can invite others, vote on admission rules, purpose and dissolution,
fund campaign notices and volunteer for three successive work commitments.
Deadlines can be renegotiated once and a counterparty may forgive a missed
commitment. Residents still choose each actual work shift.

## Inspect a run

`python3 observer.py --archive path/to/alder.sqlite3 --port 17881` opens a
read-only local observer without a model. `python3 lab.py report path/to/alder.sqlite3`
reports the last 48 settled turns by default. Use --start and --end for an
inclusive range. Counts compare offered options with primary accepted decisions,
not fallback outcomes. Token diagnostics use available usage records only.
