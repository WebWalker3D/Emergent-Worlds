# Resident agency release ledger

Baseline was bfae628 on main and dev, live executable 5e649c1. T1667, year 15 day 417, 99 living and five memorials, Full speed, limit 100. Existing code checksums matched. No affiliations or assets will be seeded. Release markers in each settled world drive replay. The tracker distinguishes planned work from deployed behavior.

| WP | Scope and files | Resident path and settlement | Persistence and observer | Verification and limits |
|---|---|---|---|---|
|01|agency.py, simulate.py|Deliberate domain exploration, pinned activities|Decision trace and frames|In progress|
|02|agency.py|Self-directed goals and reflection|Private frame, public outcome only|In progress|
|03|households.py|Consent and independent feelings|Frames, household register|In progress|
|04|households.py|Ownership, transfers, estate|Household register|In progress|
|05|households.py, unions.py|Recreation and events|Attendance and resident history|In progress|
|06|works.py|Draft and circulate works|Catalog and dated revisions|In progress|
|07|unions.py|Found and leave congregations|Public declarations only|In progress|
|08|unions.py, council.py|Motions, political groups|Town register|In progress|
|09|justice.py, council.py|Existing theft and courts|Cases and votes|Baseline live, extension pending|
|10|works.py|Journalism and sources|Published articles|In progress|
|11|survival.py|Health and nutrition|Personal frames|Baseline live, extension pending|
|12|ecology.py|Gardening and domestication|Wildlife and personal frames|Baseline live, extension pending|
|13|works.py|Learning and research|Personal expertise and texts|In progress|
|14|unions.py, commerce.py|Capital and partnerships|Institution balances|In progress|
|15|works.py|Technology-dependent communication|Channels and mail|In progress|
|16|worlds.py, diplomacy.py|Optional linked archives|Dispatch barrier|Standalone linkage pending|
|17|works.py|Resident historical accounts|Dated records|In progress|
|18|districts.py|Freight|Town movements|Baseline live, passenger service pending|
|19|observer.py, web/app.js|History and cross-links|Public projections|In progress|
|20|lab.py, diagnostics.py|Research, replay, forks|Offline exports|Extension pending|
|21|DEPLOYMENT.md|Backup, trial, drain, resume|Original database only|New release pending|

## First release · fd93208

Packages 01, 02, 19 and 21 are partially live. The executable was staged with checksums and an isolated online copy of T1673. That copy retained 86 accepted replies and completed T1674. Replay verified T1672–74. Five additional same-backend sampling requests used 901–1,364 input tokens. Production drained at T1677 (99 living, five deceased). The final online backup passed integrity checking and row comparison through all 167,293 frames and 167,189 attempts. The original database activated the menu marker at T1678. A real open_community call followed by a settled decision at T1679 exercised same-shift navigation. Browser checks at 390 and 1,380 px confirmed both live and older Society views. All 136 tests passed.

Each open_DOMAIN request is archived as browsed. The next request within the shift carries a bound page, optionally with a contact ID supplied in speech. Navigation is capped at one extra inference per actor per turn. The pinned domain changes only on a new selection. Closing a goal records self-assessment, never an objective achievement. Private notes and interpretations are stored in resident frames and protected calls are omitted from public streams and raw traces. Local research archives remain sensitive.

## Second release candidate · a20e786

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
