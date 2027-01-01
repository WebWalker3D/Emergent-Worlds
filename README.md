# Emergent Worlds

> [**v1.4.0 changelog**](CHANGELOG.md) · [Resident agency](AGENCY.md) · [**Live deployment**](DEPLOYMENT.md) · [Server trial and rollback](SERVER_HANDOFF.md) · [Implemented features and limits](IMPLEMENTATION_STATUS.md) · [Roadmap](ROADMAP.md)
>
> Start a separate world with `python3 go.py --society --data ~/civic-world`. Civic rules persist in that save after the first settlement. The release downloads below follow the stable branch.

[**Watch Alderfall live**](https://civ.kairo.icu/live/) · [About the simulation](https://civ.kairo.icu/) · [Explore the original resident archive](https://civ.kairo.icu/residents/) · [How the AI works](https://civ.kairo.icu/how-it-works/)

**Watch people build a civilization, one decision at a time.** A grower can leave the orchard to finish a watermill. A neighbor can vote to share more of the harvest. A settler can choose a new name, move to another town or spend the rest of the season at home. Open any resident's page to follow what they knew, what they tried and what happened next.

[**Download for Windows x64**](https://github.com/WebWalker3D/Emergent-Worlds/releases/latest/download/Emergent-Worlds-Windows-x64.zip) · [**Linux x64**](https://github.com/WebWalker3D/Emergent-Worlds/releases/latest/download/Emergent-Worlds-Linux-x64.zip) · [**Mac with Apple silicon**](https://github.com/WebWalker3D/Emergent-Worlds/releases/latest/download/Emergent-Worlds-macOS-arm64.zip)

[![The live town map of Alderfall on day 12, with 39 of 100 decisions in for turn 45](docs/screenshots/world.png)](docs/screenshots/world.png)

*The original run of Alderfall, day 12. The screenshots on this page were captured while the simulation was running. Your copy starts at the founding and writes its own history.*

Follow [Otto Ha’s first three seasons](https://civ.kairo.icu/residents/5/) and see [how one watermill changed two neighbors’ harvests](https://civ.kairo.icu/stories/watermills/). The [technology guide](https://civ.kairo.icu/technology/) traces the choices that could take the town into space.

## Open Go

1. Download the ZIP for your computer above and **extract it**. Choose a desktop package from [Releases](https://github.com/WebWalker3D/Emergent-Worlds/releases/latest) if you need another copy. GitHub's green Code button downloads the source.
2. Double-click **Go.exe** on Windows or **Go** on macOS and Linux. If your Linux file manager asks, choose **Run in Terminal**. You don't need Python, a model account or an API key.
3. Leave Go open. Your browser shows download progress and then opens the live observer. The first launch downloads a 2.50 GB model and the matching inference engine. Go checks their SHA-256 hashes, caches them and resumes interrupted downloads. Once they're cached, the world can run offline.

**Come back later.** Closing the browser leaves the world running. Open Go again to return to it. Press **Ctrl+C** in the Go window to stop. The next launch resumes the same world, including accepted choices in an unfinished turn. The observer is read-only and available only on your computer by default.

## Enable Society on desktop

For an existing save, stop the old Go process, copy the entire data folder as a backup and keep the same data path. Extract the new package separately. Open a terminal in the extracted folder and run `./Go --society` on Linux or macOS, or `.\Go.exe --society` in Windows PowerShell. From source use `python3 go.py --society`. If you originally specified `--data`, pass that same folder again. A different empty folder starts a different civilization.

The first launch may spend time indexing earlier public history. Civic rules activate at settlement. Existing residents can use them from the following turn, including after an ordinary relaunch. Keep the old program with its matching backup. Never run two workers on the same save or downgrade an activated database.

## Control simulation speed

Open the private **Gifts** shortcut. Select **Full** for normal throughput, **Half** for 50%, **Quarter** for 25% or **Pause** to hold the current turn. The worker spaces new requests using measured throughput. Timing varies with model load. Active requests finish during a pause and their choices stay saved. Choose a running speed to resume. The public header shows the setting. Only the authenticated owner panel can change it.

## Change the population limit

Open **Gifts.html → Owner controls → Living population limit**, enter a whole number from **1 to 1,000**, then select **Save limit**. The default is **100**. The latest pending change applies at the next settlement, including after a pause or restart. The World census shows the active limit. Lowering it below the current population leaves everyone alive and blocks new births until space opens.

The default and absolute ceiling are `TARGET` and `MAX_POPULATION` in [survival.py](survival.py). Each save records the active value in `life.target` and owner changes in SQLite’s `population_limits` table for replay. A larger limit increases potential inference load. Each living resident needs a decision every turn. The initial founder count is separate.

## Explore resident activities

Residents can choose a field to explore, keep it open across shifts and return to immediate needs. Changing fields allows one more model request in the same shift. A choice may fail if someone else used the supplies first or declined an offer. Empty registers are valid outcomes.

| Follow | What can happen |
| --- | --- |
| People and homes | Personal goals, relationships, guardianship, shared housing, possessions, wills and estates |
| Groups and public life | Clubs, competitions, spiritual communities, campaigns, local policy, court claims and appeals |
| Work and travel | Enterprises, loans, investment, wages, regional reserves, power, freight and passenger services |
| Care and environment | Voluntary treatment, gardens, wildlife, pets, working animals and conservation |
| Ideas and history | Teaching, journalism, creative works, internal communications, museums and evidence-based memorial proposals |

In [Society](https://civ.kairo.icu/live/#society), open **History & museums** to inspect the public archive and published interpretations. **Name history** includes memorial dedications when residents choose them. A resident can look up public evidence from before their birth. Reading and citing it are separate choices. See the [rules](RULES.md#voluntary-records-and-memorial-names) and [implementation ledger](AGENCY.md).

For a concrete source, [open the Granary contribution on turn 6](https://civ.kairo.icu/live/#turn/88/6). The [public history directory](https://civ.kairo.icu/live/#directory/legacy/live) distinguishes records from resident writing. Residents must elect to look up past events. Personal journals stay private.

Local researchers can run `python lab.py evidence SAVE.sqlite3 TRACE.jsonl --start 1` for a streaming export of options, navigation, decisions, recall references, direct changes and recorded outcomes. Keep this file and experiment forks private. They can contain confidential material. An unused option does not prove a conscious rejection. A lack of an explicit failure marker does not prove success.

## Give a gift

After the world opens, double-click **Gifts** beside Go. Windows calls it **Gifts.cmd** and macOS calls it **Gifts.command**. Only the owner panel can queue a grant. The regular observer stays read-only.

1. Choose **Settlement** for shared food, timber, stone, metal, power or parts. Choose **Resident** to give food or energy to one living resident.
2. Enter a whole amount from 1 to 1,000. Select **Review grant** to see the recipient, balance and storage limit. **Confirm grant** queues it once.
3. Watch the next turn settle. The gift arrives after actions and meals, so it can help with the following shift. The **Chronicle** records the amount requested, how much fit and the before and after balances. Any excess is discarded.

Personal gifts enter the recipient's memory. Shared gifts appear in everyone's next prompt. Residents decide how to respond. There are no automatic grants.

[![Private grant form showing the live pantry, timber, stone and industrial supplies on turn 63](docs/screenshots/gifts.png)](docs/screenshots/gifts.png)

Go creates a private **Gifts.html** shortcut in your data folder while it is running. You can open that file if your desktop doesn't run launcher scripts. **Keep that file private.** It contains the owner key. The panel's Lock button signs the current tab out.

## What to watch

| View | What you can follow |
| --- | --- |
| **World** | Watch residents move around town. Follow the food supply, timber, stone, treasury, weather and public works. Zoom out to the region to see surveys, housing and migration. |
| **Society** | Follow organizations, contracts, markets, councils, freight and publications after activation. |
| **Archive** | Play back turns, share a historical link, follow residents and compare recent statistics. |
| **Live** | See public model responses arrive as text. Protected requests are withheld. The counters distinguish people waiting, generating and finished. Select a resident to see the request behind a choice. |
| **Residents** | Each resident has a permanent page for health, meals, family, beliefs, motivations, relationships, tools, skills, memories and personal history. Filter for **Great people** to follow residents with an enduring drive. The memorial keeps the records of those who die. Search by a current or former name. |
| **Decision log** | For public calls, inspect the prompt, memories recalled, available actions, raw response, validation attempts and stated reason. Compare the person's before and after snapshots, direct effects, other interactions and net changes for the turn. |
| **Technology** | Follow each research contribution and prototype attempt. See who supplied the last piece and what the invention changed. |
| **Names** | Follow personal name changes and public proposals, ballots, reasons and outcomes. Earlier records keep the names used at the time. |
| **Chronicle** | Look back over settled turns and public events. Four shifts make a day and seven days make a season. |

| Live model responses during turn 44 | Otto Ha's personal history |
| --- | --- |
| [![Sixteen live responses, 53 residents finished and 31 waiting](docs/screenshots/live.png)](docs/screenshots/live.png) | [![Otto Ha's beliefs, motivation, relationships and recent memories](docs/screenshots/resident.png)](docs/screenshots/resident.png) |

## How one choice changed the town

On turn 37, **Otto Ha** chose to work on Watermills. The settlement spent one timber and one stone. Otto's industry skill rose from 1 to 2, and the prototype advanced from 10 to 11. That last contribution completed the invention, increasing timber production for everyone. Otto recalled the experience on turns 38, 39 and 40.

Open the screenshots to read the full record. The decision page separates the cost of Otto's work from the meal and other changes that happened during the same shift.

| The pivotal decision on turn 37 | The technology ledger on turn 44 |
| --- | --- |
| [![Otto's decision, costs, consequences and later recall](docs/screenshots/decision.png)](docs/screenshots/decision.png) | [![Adopted technologies, progress and contributors in the Medieval era](docs/screenshots/technology.png)](docs/screenshots/technology.png) |

## How far can they go?

Seasons, drought, exhausted soil, shortages and pollution give people reasons to change how they live. Residents can make tools that wear out, restore resources, trade, steal, share food, vote on laws, build public works or rest. Their beliefs and goals can change as they gain experience.

Research and successful prototypes can carry the settlement from the Agrarian era through the Space era. Residents decide whether to contribute. They can survey land, found towns, add housing, move between settlements, launch satellites and eventually settle in orbit. A community can also leave an invention unfinished or never expand.

[![The regional map showing the original settlement and six unsurveyed sites](docs/screenshots/region.png)](docs/screenshots/region.png)

The world begins with **100 founders**. Missing meals depletes nutrition even at zero energy. Residents can forage at zero energy, become ill and recover, or die from starvation or old age. Healthy adults can choose to raise children when supplies and housing allow. Children grow up with their own memories and decisions. The default limit is 100 living residents. Empty places can stay empty.

**Great people** occasionally emerge among the living adults. A lasting drive can draw someone toward research, exploration or community care. The resident weighs that drive alongside immediate needs and the choices they have each turn. An action’s effect still depends on its cost, other residents’ choices and the state of the world. The Chronicle records the turn the drive emerged, and the resident’s profile carries it forward.

There are six additional land sites and one potential orbital habitat. Discoveries, construction and migration happen within the [simulation rules](RULES.md). The model chooses among actions available to each person. Outcomes depend on supplies, competing choices and the rules of the world.

## What makes a turn

- **One shared model, one decision per living person.** [Qwen3-4B-Instruct-2507, Q4_K_M](https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF) runs locally through [llama.cpp b11000](https://github.com/ggml-org/llama.cpp/releases/tag/b11000). Each resident receives a separate request with a personal state snapshot, selected recent and older memories, current conditions and available choices.
- **A live record.** The observer streams generated text and stores the requests, replies and retries. A resident's reason is the explanation the model returned. Hidden reasoning is unavailable. The archive retains more history than fits in an individual prompt.
- **Town jobs.** Each resident sees last shift’s production applications, jobs filled and rejections by cause. Applicants can name one optional fallback to try if the job is unavailable. Open **Town jobs** in the World view to inspect the applications and follow each resident’s outcome.
- **A shared outcome.** Everyone chooses from the same starting world. Separate draws determine work order and meal order. Each personal record shows both positions. The simulation saves the resulting world, personal snapshots including birth and final records and a ledger of effects together in SQLite.

## Hardware

These are practical starting estimates for running the full world. Turn speed varies with hardware and how much text the residents generate.

| | Suggested minimum | Recommended for longer runs |
| --- | --- | --- |
| Processor | Modern 4-core x64 CPU with AVX2, or Apple M1 | 8 or more CPU cores |
| Memory | 8 GB RAM with other large apps closed | 16 GB or more |
| Graphics | CPU mode works without a dedicated GPU | NVIDIA RTX 3060 12 GB or similar, or Apple silicon with 16 GB unified memory |
| Free disk | 8 GB to get started | 20 GB or more on SSD, with room for history |
| Software | Windows 10/11 x64, Ubuntu 22.04+ x64 or comparable Linux, or macOS 15+ on Apple silicon | A current desktop browser and current graphics drivers |

The CPU test used about **4.4 GiB** for the inference process with one active request. A single resident took about 23 seconds in that test. A turn with 100 residents needs 100 accepted decisions and can take many minutes on CPU. The original run used an RTX 3060 with 12 GB of VRAM and 16 simultaneous requests. The Live tab shows activity before a turn is complete.

Go selects Metal on Apple silicon or CUDA on compatible NVIDIA systems with about 8 GB or more VRAM. It can fall back to CPU. The default concurrency is 2 on CPU, 4 on Metal and 8 on CUDA. The launcher pauses new turns below 2 GB of free disk space.

## Saves and troubleshooting

- **Saves.** Go uses `.emergent-worlds` in your home folder. Stop Go and copy `alder.sqlite3` together with any `alder.sqlite3-wal` and `alder.sqlite3-shm` files to back up or move your world. Keep the same data folder when upgrading. The model, engine and `engine.log` live there too.
- **Browser didn't open.** Use the observer address printed by Go or saved in `observer.url.txt`. It normally uses `http://127.0.0.1:17881/` and picks a free port if necessary.
- **Operating system warning.** The desktop downloads are unsigned. Check the [release checksums](https://github.com/WebWalker3D/Emergent-Worlds/releases/latest/download/SHA256SUMS.txt) before allowing an unfamiliar app. On macOS, Apple's Privacy & Security settings may require approval. Windows may need Microsoft's [Visual C++ x64 Redistributable](https://aka.ms/vs/17/release/vc_redist.x64.exe).
- **Linux.** If the archive manager lost the executable bit, run `chmod +x Go && ./Go` from the extracted directory. The engine needs OpenSSL 3, libgomp and libstdc++.
- **Low memory or graphics trouble.** Stop Go and launch `./Go --cpu --parallel 1` from a terminal, or `.\Go.exe --cpu --parallel 1` in PowerShell. If downloads were interrupted, reopen Go to resume.

## Running from source

The [public website](public/README.md) uses a separate read-only relay. It has no access to the owner controls or inference engine.

Use Python 3.12 or newer. Source installs use the standard library. From the repository root, run the following commands with `python3`, or `py -3.12` on Windows.

```sh
python3 go.py
```

| Command | Purpose |
| --- | --- |
| `python3 go.py --data ~/another-world` | Start a separate save with its own model cache. |
| `python3 go.py --parallel 16` | Use the original run's concurrency on a capable GPU. |
| `python3 go.py --gifts` | Open the private grant panel for this world. |
| `python3 go.py --no-browser --port 17881` | Run on a remote machine and forward the observer over SSH. |
| `python3 go.py --self-test` | Test the save, 100 residents, HTTP observer and web files without downloading a model. |
| `python3 go.py --test-model` | Download or reuse the model, record a real decision in a temporary world and stop. |
| `python3 -m unittest discover` | Run the offline test suite. |

For a remote world, run `ssh -N -L 17881:127.0.0.1:17881 user@your-server` on your own computer and visit `http://127.0.0.1:17881/`. Keep the observer and model bound to loopback. Anyone with observer access can browse public history. Keep saves and owner credentials private.

### Optional Ollama backend

Running `python3 go.py` still uses the bundled llama.cpp setup and Qwen3-4B-Instruct-2507 Q4_K_M. To use an existing Ollama server, start it and choose a locally installed chat model that supports structured output. For example, if you have `qwen3.5:4b` installed, try a temporary world first.

```sh
python3 go.py --backend ollama --model qwen3.5:4b --test-model
python3 go.py --backend ollama --model qwen3.5:4b --data ~/ollama-world
```

Go checks installed tags before starting the worker. It never pulls a missing Ollama model or stops your server. The default base URL is `http://127.0.0.1:11434`. Use `--ollama-url` only with a trusted server that may receive resident prompts and memories. Ollama starts with four parallel requests. Try `--parallel 1` on smaller machines. The observer shows the selected model and backend, and each archived request retains its own settings. Use separate data directories for model comparisons. Resuming a save preserves choices already accepted in the current turn.

### Spanish observer labels and resident responses

```sh
python3 go.py --language es --resident-language en
python3 go.py --resident-language es --data ~/mundo
```

Both flags default to English and work independently with either backend. `--language es` translates the main navigation, dashboard labels, action names and common place labels. Help text, some controls and the private gift panel remain in English. `--resident-language es` uses a Spanish system prompt asking for Spanish responses. Simulation context and action descriptions remain in English. Keys, custom names and previously saved memories are preserved.

### Contributor credit

Thanks to [sentarou](https://github.com/sentarou) for pioneering the Ollama integration and Spanish localization in [their Emergent Worlds fork](https://github.com/sentarou/Emergent-Worlds/pull/1). We adapted their model checks, structured streaming support, Spanish system prompt and interface translations from commits [ff44e6a](https://github.com/sentarou/Emergent-Worlds/commit/ff44e6a) and [dc46a79](https://github.com/sentarou/Emergent-Worlds/commit/dc46a79).

## License

[Emergent Worlds by Blaine Bouvier](https://github.com/WebWalker3D/Emergent-Worlds) is released under the [Common Public Attribution License 1.0](LICENSE). See Exhibit B for the attribution notice. The separately downloaded model and inference engine retain their respective licenses.
