# Resident agency release ledger

Baseline was bfae628 on main and dev, live executable 5e649c1. T1667, year 15 day 417, 99 living and five memorials, Full speed, limit 100. Existing code checksums matched. Migration assigned no affiliations or assets. Release markers in each settled world drive replay. The tracker distinguishes planned work from deployed behavior.

The following tables are cumulative. The latest section supersedes earlier pending items. All packages have deployed code. Linked-world features are dormant in Alderfall. Individual capabilities remain limited as noted below.

## First release · fd93208

Packages 01, 02, 19 and 21 are partially live. The executable was staged with checksums and an isolated online copy of T1673. That copy retained 86 accepted replies and completed T1674. Replay verified T1672–74. Five additional same-backend sampling requests used 901–1,364 input tokens. Production drained at T1677 (99 living, five deceased). The final online backup passed integrity checking and row comparison through all 167,293 frames and 167,189 attempts. The original database activated the menu marker at T1678. A real open_community call followed by a settled decision at T1679 exercised same-shift navigation. Browser checks at 390 and 1,380 px confirmed both live and older Society views. All 136 tests passed.

Each open_DOMAIN request is archived as browsed. The next request within the shift carries a bound page, optionally with a contact ID supplied in speech. Navigation is capped at one extra inference per actor per turn. The pinned domain changes only on a new selection. Closing a goal records self-assessment, never an objective achievement. Private notes and interpretations are stored in resident frames and protected calls are omitted from public streams and raw traces. Local research archives remain sensitive.

## Second release · a20e786

The marker advances directly to version 3. No backfill. All new menus are staged after settlement. The active objects below are frame state or world.agency state. Publication lookup uses a new additive SQLite index copied by lab.fork. Public records are rendered by web/app.js under Society. Older snapshots keep their original rules.

| WP | Implemented menus, logic and persistence | Observer, tests and scope |
|---|---|---|
|01|agency.menu, unions.options and act compose purpose, rules, membership, leadership, votes, funding and scheduling|Directory, test_agency and test_unions. Menus have a bounded contact selector. No arbitrary executable programs.|
|02|self_, drop_, done_ and note_ actions, goal horizons, values, journaling and scored recall|test_agency. Text is private. Active notes limited to 24, older frames preserved.|
|03–05|households.py binds offers and clears consent after settlement. Relationship dimensions, mutual adult unions, guardianship adoption, home construction, rent, deeds, keepsakes, wills, estate challenges, games and wagers. survival and commerce use heir_id.|Profiles, Homes, Events. test_households and test_unions. Existing shelter retained. Sports and insecurity extensions pending.|
|06,10,13,15,17|works.py supports w_start, append, revise, collaborate, publish, issue, read, review, fees, resale, interviews, corrections, timed mail, research and teaching, museums, memorials and capsules. Personal methods can be learned, lost or rediscovered.|Press, arts, education, communications and history. test_works. Bounded reading copies, indexed releases. Creative content is text, including descriptions of visual works. Technology-dependent venues share common mechanics.|
|07–08|unions.py supports congregations, schisms, private spiritual views, clubs, parties, petitions, municipal polls, budgets and campaigns.|Faith, Clubs and Politics. test_unions. No seeded religion. Municipal sovereignty and constitutional change have limited scope.|
|09|hearings.py adds prospective codes, optional misconduct, claims, observations, testimony, review, fines, appeals and service alongside prior theft law.|Justice. test_hearings, test_justice. Fixed code bundle. No arbitrary sentencing.|
|11–12|wellbeing.py and ecology.py add training, care requests, visits, providers, consent withdrawal, supply use, prevention, injury, distress, sanctuary, water, waste, fire, goat, animal naming, rescue and veterinary care.|Care, habitat, profiles. test_wellbeing, test_ecology. Abstract conditions and treatments.|
|14|unions.py shares, debt, pooled risk, pensions, wages, charity, backed notes and succession.|Finance. test_unions. Mortgage and insolvency extension pending.|
|16|foreign.py and diplomacy.py add missions, visas, cultural exchange, translation, education, border trade, federations and mediation.|Foreign relations. test_foreign. Linked archives only. No second production world. CLI for linking existing histories added separately at 14f6a94.|
|18|transit.py books trips against actual network, seats, ticket price, markets, visitor jobs and shipping.|Transport and recorded map legs. test_transit. Home held throughout travel.|
|19|Fifteen linked views, snapshots and publication history via observer.py and web/app.js.|Browser test on isolated synthetic archive at 390/1,380 px including literal HTML in published text.|
|20|diagnostics.py counts menus and nonselection, tracks explicit blocked results, lab.py exports social and environmental aggregates.|test_records and replay. Unselected is not necessarily consciously rejected. Older actions do not all have explicit blocked codes.|
|21|185 unit tests, 15,000 synthetic decisions across 357 distinct actions replayed.|Production trial and cutover evidence follows.|

The T1684 copy retained 85 accepted choices through T1685. Five additional model samples used 899–1,437 input tokens and all validated. Production advanced T1687 → T1688 with 99 living and five deceased. Prior rows matched the backup, including 168,283 resident frames and 168,186 attempts. Browser checks covered the 15 public views.

## Third release · 04d97f1 · active since T1704

Version 4 adds public_records and public_record_state through history_index.py. Only the derived index is built retrospectively. All new actions and changes to existing mechanics apply prospectively. Older menus replay under their saved version. See [deployment evidence](DEPLOYMENT.md#resident-agency-and-history).

| WP | Further implementation and settlement | Persistent evidence, tests and remaining scope |
|---|---|---|
|01–02|agency.py binds resident-selected menus and supplies relevant personal entries. inquiry.py uses a private research desk.|test_agency, test_inquiry. One navigation request per shift. Search results are bounded and require a choice.|
|03–05|households.py adds kin reunions, voluntary unsheltered living, personal storage, disputed estates, vacations and team cups.|test_households, Events and Homes. Existing shared accommodation survives. Games use common competition rules.|
|06–07,10,13,15,17|works.py accepts citations and curated collections. inquiry.py supports paging, retention, discussion and challenges. naming.py validates a deceased subject, actual structure and optional retained citation.|Publications, History & museums and Names. test_works, test_honors, test_inquiry, test_history_index. Selective public evidence, text-based works and limited specialist methods. No retroactive beliefs or unrestricted history access.|
|08–09,11–12,18|Version 3 municipal, justice, care, ecological and transit mechanics continue. Historical queries include dated policies, disruptions, testimony and projects.|Tests listed above. No universal political constitution, general criminal code authoring, detailed clinical progression or model of every animal.|
|14|unions.py adds financed purchases, collateral, foreclosure, debtor relief, market quotes for backed notes and negotiated wage floors.|Finance and Homes. test_unions checks competition for deeds, repayment, reserves and consent. Limited debt relief and backed notes.|
|16|worlds.py links existing archives. migration.py checks visas, unresolved obligations and destination capacity, preserves origin identity and settles receipts.|test_migration, test_worlds. One first departure by an eligible adult. Destination IDs are local. Origin records stay in the original archive. No live foreign partner.|
|19|web/app.js links the public record index to original turns and renders new registers. observer.py serves dated projections.|Mobile and desktop browser checks. Favorites follow residents. Other entity types lack equivalent follow controls.|
|20|lab.py evidence exports local JSONL traces. diagnostics.py tracks offer counts and explicit failures.|test_records, test_lab. Confidential local data. Metrics describe associations, not causal proof.|
|21|222 tests passed. Stress replay covered 16,000 synthetic decisions over 160 turns with 377 distinct actions. Full production replay verified T1–1704.|No real 1,000-person inference benchmark. The local synthetic preparation and rest settlement took about 1.69 s and 1.34 s respectively, excluding model time.|

### Research rehearsal

Run `python3 test_inquiry.py --copy PATH` against a private copy. On the T1701 branch, scripted choices in the normal menus led resident 101 (born T817) to founder 88 (died T712), then to [the founder's work on the Granary at T6](https://civ.kairo.icu/live/#turn/88/6). The resident retained R600011 and cited it in a proposal at T1706. Replay matched. No vote or renaming was simulated in this rehearsal. A separate Qwen sample selected crisis research from an opened history menu. Neither test establishes autonomous adoption on the live run.
