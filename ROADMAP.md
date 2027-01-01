# Emergent Worlds development roadmap

The [live deployment](DEPLOYMENT.md) uses civic rules. Launch a separate save with
`python3 go.py --society --data ~/civic-world`. Activation happens after settlement.
Once activated the rules travel with the save, including across restarts.
Use the same code version for a running experiment. See IMPLEMENTATION_STATUS.md
for what has been exercised and what still needs live validation.

| Milestone | Goal |
| --- | --- |
| 1.3 | Organizations, voluntary agreements, notices, memory and accountability |
| 1.4 | Property, enterprises, work, prices and credit |
| 1.5 | Local stocks, freight, utilities and buildings |
| 1.6 | Political institutions and justice |
| 1.7 | Education, culture, relationships and information |
| 1.8 | History, statistics, following and observer storytelling |
| 1.9 | Research, exports, branchable worlds and scenarios |
| 2.0 | Independent polities and diplomacy |

A proposal only counts as implemented when its rules can affect actual settlement
or a user can exercise it in the observer or command line. Validate behavior separately
from testing whether a mechanism is reachable.
