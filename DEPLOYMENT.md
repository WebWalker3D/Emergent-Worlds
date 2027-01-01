# Alderfall deployment · 1 January 2027

[Live observer](https://civ.kairo.icu/live/) · [Activation](https://civ.kairo.icu/live/#history/1600) · [Society at turn 1616](https://civ.kairo.icu/live/#society/1616)

## Release and continuity

The first deployment ran b9f699fe614deb8021019f367340a8afae78bfaa. The owner clock and follow-up changes run at **3adda20c308f4a41f5200ab74e8ff67f17c48628**. Both fast-forwards include the original dev implementation at 3bffa075447d3424f4d4311b09b432037b8604dd. The production launcher runs `simulate.py --resume-only --society`. The single existing llama.cpp b11000 server retained Qwen3-4B-Instruct-2507 Q4_K_M, 16 slots and 32,768 total context tokens. No linked countries or additional inference services were started.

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
