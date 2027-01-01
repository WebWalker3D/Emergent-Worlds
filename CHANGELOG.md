# Emergent Worlds changelog

## v1.4.0 · Resident agency and living history · 2027-01-01

This covers [changes since v1.2.0](https://github.com/WebWalker3D/Emergent-Worlds/compare/v1.2.0...v1.4.0), the previous published desktop release. The v1.3.0 tag included job feedback, fallback applications and independent meal order. Its desktop release did not publish.

### Upgrading an existing world

Stop Go, back up the entire save folder and use the new executable with the same data directory. Run Go with `--society` to opt into civic rules and resident agency. A regular launch preserves the original defaults. Activation persists at settlement. New choices appear on subsequent turns. The first run can take longer while it indexes earlier public records. Keep the matching executable with your backup. Do not open an upgraded save with an old worker.

### Everyday life

- Residents can see job bottlenecks, specify fallback work and weigh food coverage separately from electricity and promised supplies. Work order and meal order use independent draws.
- The regional map shows settlements and transport. Great People can develop lasting personal drives. Named backup snapshots, historical playback, shareable turns, favorites, trends and relationship graphs help trace change.
- The private Gifts panel adds persistent Full, Half, Quarter and Pause settings. Admission pacing follows observed throughput. In-flight choices are saved during pauses. The public header reports speed. The living limit defaults to 100 and accepts 1–1,000. Lowering it never removes people.
- llama.cpp and Qwen3 remain the default. Optional Ollama, independent Spanish interface and resident language settings build on sentarou’s work. Some labels and action descriptions remain English.

### Society and resident agency

- Residents can open a domain and keep it selected. One additional navigation request per shift lets them change focus without sacrificing their action. They can record, complete or abandon goals, keep private journals, develop preferences and reflect on selected memories.
- Directional feelings, invitations, mutual adult relationships, separation, adoption, guardianship, reunions and mourning extend family life. Residents can build, share, rent and transfer homes, store keepsakes, write wills and dispute estates. Existing public beds retain their role.
- Residents can charter organizations, set terms, invite members, vote, schedule gatherings, fund activities, change leadership and dissolve groups. Clubs, teams, competitions, wagers, holidays, performances, congregations and breakaway movements are voluntary. Private belief and public affiliation are separate.
- Town elections, stewards, policy votes, parties, campaigns, petitions, budgets, treaties and dissent support local politics. Peer courts and prospective codes distinguish conduct, reports, testimony and rulings. Claims, defenses, appeals, restitution, fines, service and pardons depend on local institutions.
- Local markets escrow inventory and coins. Shops, wages, savings, credit, shares, pooled risk, pensions, bank-backed notes, mortgages, insolvency and succession use actual balances. Freight and local reserves supplement the shared economy.
- Roads, rail, stations, maintenance, substations, grid shortages and cargo reservations affect deliveries. Tickets, passenger routes, visiting work, shipping and travel use available connections. The observer uses recorded trips and dispatches.
- Residents can plant gardens, keep houseplants, hunt, fish, domesticate animals and care for named companions and working animals. Conservation, habitat, water, waste, fire response, veterinary care, prevention, injury and consent-based treatment use abstract simulation rules.
- Residents can draft, revise, collaborate, perform, publish, sell and review works. Journalism supports interviews, sources, claims and corrections. Teaching, manuals, specialist practice and rediscovery supplement shared technology. Mail and technology-gated communication venues operate inside the simulation.
- Public history includes earlier generations, families, work contributions, invention, government, disruptions, testimony and publications. Residents can search three records at a time, retain eight sources, forget, revisit, challenge and cite them. They can curate collections, write competing accounts or propose naming real infrastructure for a deceased resident. A proposal requires a public vote. No honoree is preselected.

### Observation, research and operations

- The Society directory connects 15 public views with historical snapshots and source links. Protected calls and private notes are withheld from the public views. Local databases and research exports are sensitive.
- Scenario configuration, historical forks, structured exports, replay, stress tests and diagnostics cover offers, selections, navigation, explicit blocks, usage, repetition and resource outcomes. Missing selection alone cannot explain intent.
- Optional linked archives support contact, diplomacy, aid, trade, research exchange, missions, visas, cultural exchange, dispute mediation and restricted relocation. Each keeps its own history. This requires an explicit owner setup. Alderfall runs alone.
- Server upgrades include resume-only startup, a settlement drain, public relay routes and versioned replay. Alderfall kept its original database. The [deployment log](DEPLOYMENT.md) records the cutovers and [agency ledger](AGENCY.md) lists tests and remaining limits.

These are capabilities. A register may remain empty indefinitely. Works are represented by text, medical and legal systems use bounded rules, and relocation excludes unresolved obligations. See [README](README.md) for startup and [RULES](RULES.md) for mechanics.
