# Alderfall deployment · 1 January 2027

[Live observer](https://civ.kairo.icu/live/) · [Activation](https://civ.kairo.icu/live/#history/1600) · [Society at turn 1616](https://civ.kairo.icu/live/#society/1616)

## Release and continuity

The first deployment ran b9f699fe614deb8021019f367340a8afae78bfaa. The owner clock and follow-up changes ran at **3adda20c308f4a41f5200ab74e8ff67f17c48628**. Both fast-forwards include the original dev implementation at 3bffa075447d3424f4d4311b09b432037b8604dd. The production launcher runs `simulate.py --resume-only --society`. The single existing llama.cpp b11000 server retained Qwen3-4B-Instruct-2507 Q4_K_M, 16 slots and 32,768 total context tokens. No linked countries or additional inference services were started.

| Checkpoint | Settled turn | Living | Memorial |
| --- | ---: | ---: | ---: |
| Original worker drained, year 15 day 400 | 1599 | 100 | 4 |
| Civic register opened | 1600 | 100 | 4 |
| First choices with Society | 1601 | 100 | 4 |
| Clock upgrade drained | 1613 | 99 | 5 |
| Clock release resumed | 1614 | 99 | 5 |
| Live pause and speed test | 1615 | 99 | 5 |
| Year 15 day 405 | 1616 | 99 | 5 |

The original SQLite file stayed in place through both deployments. The founding state SHA-256 was `7375ecb480c2f033b01887cc29d00f1c2c15c85488444cd00fff577dde988988`. Online backups passed integrity checks. Both drained boundaries had zero outstanding attempts and zero pending grants. Comparisons against the backups found zero modified rows in worlds, frames, attempts, names, ledger or gifts through each boundary. At turn 1599 there were 159,464 accepted decisions and 159,568 frames. At 1616 there were 161,150 accepted decisions.

All 104 identities, names, birth and family links matched between 1599 and 1614, including the final records. All 2,806 prior directed relationship pairs remained. [Finn Bauer](https://civ.kairo.icu/live/#resident/2) died of old age at 95 on turn 1602. All seven founding dates survived. The pantry held 2,400 at both checkpoints. Wood went from 988 to 998, stone from 984 to 993 and treasury from 0 to 12. Clean power and computing increased adopted technologies from 12 to 14.

## Inference measurements

| Metric | Turns 1577–1586 | Turns 1601–1612 |
| --- | ---: | ---: |
| Mean seconds per settlement | 45.43 | 39.00 |
| Accepted requests | 1,000 | 1,190 |
| Failed requests | 0 | 0 |
| Prompt tokens p95 / max | 1,600 / 1,701 | 1,250 / 1,321 |
| Minimum spare context after reply allowance | 107 | 487 |
| Exact repeats / adjacent reasons | 90 / 900 | 6 / 1,090 |
| Blackout shifts | 10 | 0 |
| Missed meals | 0 | 0 |
| Production applications / filled | 111 / 57 | 390 / 196 |

These are observations over short windows. Some later turns shared the model with bounded validation calls. Generation initially overshot demand and caused smog. Shared food remained plentiful, yet foraging continued. Job limits and storage blocked 133 and 61 applications respectively in the second window. Long-term economic balance, freight use and the effect of publications on choices remain open.

## Owner operation

Open the private Gifts shortcut and select **Full**, **Half**, **Quarter** or **Pause**. The public observer shows the current setting. The clock lives outside historical frames in the same SQLite file. It defaults to Full and persists across service restarts. Full retains the existing concurrency. Slower modes use measured Full throughput and the usual four-second interval between turns to space admissions. Hardware, contention and response time affect realized speed.

Pause blocks new admissions and settlement. In-flight replies can finish. Pending gifts wait for settlement. Choose a running speed to resume. In the live test, 83 of 99 choices remained accepted during Pause. Quarter, Half and Full then appeared publicly and all 99 choices settled exactly once. On a copy of turn 1609, requests started about 1.48 seconds apart at Quarter and 0.73 seconds apart at Half. The copy resumed after two paused worker restarts and verified through 1610.

For maintenance with the server launcher, create the archive's adjacent `alder.drain` file and wait for the worker heartbeat to report drained. If the owner has paused mid-turn, coordinate resumption before draining. Stop the worker and private grant service, verify the lock is free, take an online backup, and preserve matching code and configuration. Remove the drain file before restarting. Never point pre-civic code at the active save. Preserve later turns and use forward fixes whenever possible.

## Population, peer courts and ecology · 2027-01-01

Production code and public assets ran [5e649c1](https://github.com/WebWalker3D/Emergent-Worlds/commit/5e649c1e194e5e9a81092f76699fc5960b74a943). The private Gifts page now accepts a living population limit from 1 to 1,000. Alderfall retained both its setting of 100 and its Full clock speed. See [the owner instructions](README.md#change-the-population-limit) and [the rules](RULES.md#theft-and-peer-courts).

The isolated backup completed T1658 on the same model. A separate 120-turn synthetic replay exercised 17,843 decisions. All 135 tests passed. The live writer drained after T1662 with 99 living residents and five memorials. The online backup passed SQLite integrity checking. After restart we compared every prior row in worlds, frames, attempts, names, ledger and gifts against the backup. No prior row changed, including 165,808 resident frames and 165,704 accepted decisions.

The original database settled T1663 with the same 99 living IDs. The court and wildlife registers opened on settlement. The first new options followed on T1664. No resident received an assigned garden, animal or office. The public Society observer showed the new registers at desktop and mobile widths, with T1662 still showing its original state. The public route for population changes returned 404 for GET and 405 for POST.

T1663–1665 replayed successfully. The same Qwen3-4B model made 297 accepted decisions with no retries, missed meals or blackouts. Mean elapsed time from first request to last reply was 35.45 seconds per turn compared with 35.82 seconds on T1660–1662. These short windows do not establish a speedup. T1665 included 84 hunting offers and three horse-taming offers. None was selected that turn. The trial and live runs used existing capacity.

## Resident agency and history

Production runs [04d97f16f3fdadc12a553fe2e8aba1a9d9d00b5e](https://github.com/WebWalker3D/Emergent-Worlds/commit/04d97f16f3fdadc12a553fe2e8aba1a9d9d00b5e) on the original database with Society, Full speed and a living limit of 100. The desktop release adds documentation and packaging. The single Qwen server and its 16 slots remained in service. No new GPU or linked world was added.

| Executable | Copy trial | Production boundary | Living before → after |
|---|---|---|---|
|fd93208|1673 → 1674|1677 → 1678|99 → 99|
|a20e786|1684 → 1685|1687 → 1688|99 → 99|
|04d97f1|1700 → 1701|1703 → 1704|99 → 98|

Each deployment used an isolated online copy, the existing model, a settled drain, a final SQLite online backup and preserved code and service settings. The final rehearsal retained 86 accepted choices. Five additional real samples used 933–1,420 prompt tokens. The public index initially covered 8,933 records. Full replay passed through T1704.

The final boundary advanced from year 16 day 426 Night to day 427 Morning. Gwen Bauer (8) died of old age at 91, bringing the memorial count to six. All 98 surviving identities, family references and earlier ties persisted. Seven towns and 14 technologies remained. Food changed from 1,661 to 1,556 and treasury from 59 to 64. Wood and stone stayed at 1,000 each.

Integrity checking passed. Comparison through T1703 found no changed rows across 1,704 world snapshots, 169,867 frames, 169,774 inference records, 169,763 ledger entries, names or gifts. There were no duplicate accepted decisions. The [public archive](https://civ.kairo.icu/live/#directory/legacy/live) and original source links worked at 390 and 1,380 pixels.

| Window | Mean first request to last reply | Mean / max prompt tokens | Reply tokens/s | Compressed inference bytes per turn |
|---|---:|---:|---:|---:|
|1675–1677|39.06 s|1,203 / 1,439|187.10|802,136|
|1678–1687|38.49 s|1,224 / 1,462|193.23|838,054|
|1688–1703|40.57 s|1,303 / 1,540|187.23|900,208|
|1704–1706|39.80 s|1,315 / 1,513|187.62|897,566|

In T1704–1706, 295 replies were accepted without retries. There were 12 exact reason repeats in 196 pairs, no missed meals and no blackouts. The file grew from 2,081,476,608 bytes at backup to 2,088,345,600 at T1706, including indexing and current activity. These short windows cannot establish steady-state cost. See [the agency ledger](AGENCY.md) for scope and the isolated historical nomination rehearsal.
