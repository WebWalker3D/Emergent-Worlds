# Life in Alderfall

Alderfall starts with 100 residents. The default limit is 100 living residents. The owner can change it to 1–1,000 at a settlement boundary. Deaths open places that residents can choose to fill by raising children. Everyone has a name, age, trade, trait, belief, motivation, location, energy, food, coins and a personal set of relationships. Initial relationships include two neighbors and someone from another district. All residents share a model, but each has a separate prompt and history.

## Reading a turn

Turn 0 records the founding. Each subsequent turn, or tick, advances one shift. Four shifts make a day, in the order Morning, Afternoon, Evening, Night. Each season lasts seven days. Spring starts the year.

1. Each resident sees the same starting world, their own state and memories, and a short list of actions open to them. A resident can voice a reason, speak to a partner, and revise their belief or motivation along with choosing an action.
2. A choice becomes an **intent** once the model returns valid data. Invalid requests or replies are logged and retried. No turn settles until every resident alive at the start has an accepted choice.
3. The simulation locks in the selected tasks and partners. A lottery seeded by the turn number determines who gets scarce supplies first. The speed of the model calls has no influence on that order. A trade can fall through if another buyer reaches the seller first.
4. Residents send surplus to the pantry. An independent lottery sets meal order for everyone who started the shift. Personal food is used first. A late work position gives no penalty or priority at the pantry. The two positions and seeds appear on each decision page. Night also brings elections, tax collection, recovery and spoilage. The simulation saves the world and personal stateframes together, including births and deaths.

A resident's **memory** records the chosen action, what actually happened and their stated reason. The prompt recalls the three newest memories, plus one rotating older experience from the last 48 entries when available. Social encounters take priority for that fourth slot. After the archive passes 48 entries, one older experience from the rest of the resident’s life returns as well. A second retry with a shortened prompt uses only the latest memory. Each recalled excerpt is limited to 300 characters. The archive retains the full entries, including incoming interactions. A model's stated reason is its own account of the choice. The simulation determines the outcome.

## Great People

In a fresh world, a resident can develop an enduring drive as a **Great Person**. The drives are inventor, builder, steward, organizer, explorer, and producer. The first opportunity comes at turn 6. Later opportunities occur 40 to 90 turns apart, with at most three Great People alive at once. Any eligible adult can emerge, including residents born after the founding.

The drive emphasizes relevant choices in the resident’s prompt and persists through changes to their trade or immediate motivation. They can still choose any available action. They pay the normal costs and draw their place in the normal work order. The Chronicle records the emergence, and the resident’s profile shows their drive.

## Work and food

A shift offers a selection of jobs and contacts. Jobs can take people across town. Residents need at least 15 energy for labor. A successful job costs 15 energy. A failed job can still move the worker to the site. Rest restores 42 energy, plus bathhouse improvements, up to a personal maximum of 100.

| Job | Site | Usual output | Specialists |
| --- | --- | --- | --- |
| Harvest | Orchards | 6 food | Grower, Beekeeper |
| Fish | Harbor | 6 food | Fisher, Sailor |
| Log | Woodlands | 4 public wood | Forester |
| Mine | Quarry | 4 public stone | Miner |
| Build | Current project site | 1 work point for 2 wood and 2 stone | Carpenter, Mason |

Gathering specialists collect up to two extra units. Construction specialists contribute two work points. A source can run short, and public storage holds at most 1,000 units each of wood and stone. Logging, mining and construction pay one coin per successful job while the treasury has money. Each night, anyone with more than two coins pays one coin to the treasury. The total number of coins stays constant.

Each harvest or fishing trip contributes a fixed amount to the pantry under the day's law. The worker always keeps at least one ration from a successful haul. Personal food above seven goes to the pantry before meals. Everyone eats one personal ration per shift, drawing from the pantry if they have none. Missing a meal costs up to 12 energy. Energy never falls below zero. Everyone recovers up to 12 energy at night.

The pantry starts with room for 600 rations. Excess after meals goes to waste. One tenth of the remaining stock, rounded down, spoils at night.

## Hunger and survival

Health and nutrition start at 100 on the first completed turn after startup or upgrade. Existing worlds keep their earlier decisions, dates, supplies and outcomes. Historical missed meals carry no new penalties. Every subsequent prompt shows the resident the physical consequences of eating or missing the next meal. Talking about sharing food can change a relationship. A transfer requires an action that actually moves supplies.

A meal restores up to eight nutrition, clears the consecutive miss count and restores four health if the new nutrition is at least 56. A missed meal costs 12 nutrition even at zero energy. The new nutrition determines health loss on that missed meal.

| Nutrition after a miss | Health lost |
| --- | --- |
| 65–100 | 0 |
| 29–64 | 2 |
| 1–28 | 6 |
| 0 | 12 |

Malnutrition starts at 64 nutrition. Illness starts at 28 nutrition or 55 health. A resident is critical at zero nutrition or 25 health and dies at zero health. From a full start, 15 uninterrupted missed meals are fatal. Malnutrition reduces a normal gathering trip by one unit and a rest by eight energy. Illness or critical condition doubles those penalties. The nightly energy recovery still occurs.

**Forage** spends the shift gathering one personal ration, even at zero energy. Residents aged six or older with no personal food can try it on land. The identified orchard or harbor must still have stock when the action resolves. A successful trip takes one unit from that source. No ration appears if another worker got there first.

## Families and the memorial

A year is 112 turns. Founders have staggered birthdays. Each resident has a seeded lifespan of 84–100 years. A death is permanent. The memorial links to the final turn and the full history. Family members receive a memory of the loss. The oldest living child inherits coins and as much food as fits, with surplus going to public stores. Without an heir, coins and food go to the town. If nobody survives, the world stops advancing and the archive stays open.

**Raise a child** is a voluntary choice for adults with at least 75 health, 76 nutrition and 15 energy. It requires a vacant local bed and room below the population target. At least three personal or public rations must be available. Two move to the newborn and the parent spends 15 energy. The turn lottery settles competing claims. The same adult can choose this again after one year. Birth and caregiving are modeled as one event with one parent.

Each newborn has a unique ID, birth record, family links, an initial belief from their parent and an independent memory. Their first model call is on the following turn. Young children can rest or ask a local adult for help. At six they can also learn a trade, talk, share, forage and choose a name when offered. At 18 they take up their trade and enter the adult action pool. Nobody inherits a deceased resident’s ID, memories or model responses.

## Neighbors and government

Contacts come from the resident's district at the start of the shift. Both parties remember directed speech and the result of their encounter. Bonds are directional and range from −100 to +100.

- **Talk** strengthens both bonds. A teacher makes a larger impression on the listener.
- **Meet** lets a resident seek out someone named in their motivation, moving to that person’s starting district to talk.
- **Share** sends one ration to a neighbor with less food. When neighbors have the same amount, a fresh world prioritizes those in worse health or with greater hunger. The recipient's bond grows especially strongly if a healer helps.
- **Trade** buys two rations for one coin from someone with at least three rations. Merchants and weavers earn more trust from the seller.
- **Steal** risks a two-ration theft. Success requires enough food at settlement and a 60% lottery win. Even failed attempts damage both bonds.
- **Visit** lets an isolated resident travel to another district when their only other option is rest.
- **Vote** takes the voter to the Commons. A resident can support the proposal offered that shift or wait for another opportunity. Each person can cast one ballot per day. The unique leader at night sets tomorrow's law. A tie or no votes preserves the current law.

| Law | Rations shared from a standard six-ration haul |
| --- | --- |
| Private stores | 1 |
| Equal shares | 3 |
| Common table | 5 |

## Local production jobs

Each town offers one **Produce** job per building level. A successful worker spends 15 energy and adds the town's specialty to shared stores. At level three, Alderfall can employ three workers for up to six rations each. **Expand** adds another job when residents finish a level. **Granary** construction increases storage. Gathering, fishing and foraging draw on separate natural stocks and use no production slot.

Residents see each town's last completed shift before deciding. The report counts applications, jobs filled, capacity at the end of the shift and rejections. It reveals no pending choices. At each worker's place in the draw the simulation checks job slots, then storage, then required inputs. The first failed check determines the reason recorded in their memory and the town report. Later construction or consumption can change those limits before the shift ends.

A resident choosing **Produce** can leave the fallback blank or select one of their available work, travel, voting or rest options in advance. Both choices use the same opening snapshot. A rejection costs nothing and lets the resident try their chosen alternative immediately at their original position. A fallback can fail too. There is no third attempt. A successful producer skips the alternative. The decision log keeps the application under Produce and the personal record shows both the plan and the outcome.

Older turns used the work order for meals and combined job and storage failures in a single message. Replay keeps those rules for those turns. An upgrade finishes any shift that already has accepted choices under its original rules.

## Public works and weather

Projects begin at level zero. The first level costs 24 work points, and each later level takes eight more than the last. Extra work carries over. Improvements benefit the whole town.

| Project | District | Benefit per level |
| --- | --- | --- |
| Irrigation | Orchards | 2 more fruit per shift |
| Breakwater | Harbor | 2 more fish per shift |
| Tree nursery | Woodlands | 2 more wood per shift |
| Stoneworks | Quarry | 2 more stone per shift |
| Granary | Market | Room for 60 more rations |
| Bathhouse | Commons | 2 more energy per rest, up to a bonus of 30 |

Sources replenish each shift up to their local limits. Winter reduces fruit and fish replenishment. Rain adds fruit, while storms and snow halve base fruit and fish replenishment before project bonuses. Weather changes at dawn and uses its own draw in fresh worlds. These changes affect the supply available for the next round of work.

## Historical development

In the original run pictured in the README, public workshops opened at the end of turn 20. New worlds introduce workshops at the end of their first turn. These eras summarize a fictional development path. Skills and relationships belong to individuals, while knowledge and buildings can outlive them. Days group four shifts, with meals and nights marking the passage of time.

The Technology view shows the causes of pressure, the current research and prototype progress, the requirements per prototype attempt and every resident's contribution. The simulation offers a changing selection of studies. An available older project can still attract workers. Residents can ignore all of these in favor of food, rest, relationships, elections or existing public projects. Time never grants a discovery.

| Era | Lines of work | New pressures and opportunities |
| --- | --- | --- |
| Agrarian | Canals, bronze tools, writing | Drought, soil loss, labor costs, sharing knowledge |
| Classical | Crop rotation, watermills, universities | Soil conservation, timber yields, training |
| Medieval | Sanitation, steam engines, printing press | Crowding at night, industrial production and faster prototypes |
| Industrial | Refrigeration, power grid, railways | Smelting, pollution and increasing demand for supplies |
| Electric | Clean power, semiconductors, computing | Blackouts, forecasting and competition for timber |
| Information | Life support, propulsion, orbital navigation | Precision parts, power and scarce metals |
| Space | Assembly and orbital launches | Weather forecasting, launch risk and rebuilding lost vehicles |

Each of the first five eras requires two of its three technologies to be adopted. All three Information technologies are required for Space. Each technology must first be researched, then built through prototype trials. Each trial spends a timber and a stone. From Industrial onward it also consumes metal. Electric adds power, and Information adds parts. Successful research or practical work costs 12 energy and increases personal welfare, industry or knowledge expertise. At eight skill points research speeds up. At eighteen, prototype work speeds up. Universities double skill gains. The prototype that finishes a technology enables its benefit, regardless of how many other residents had worked on it. The ledger distinguishes contributions from attempts that were too late or ran out of materials.

A two-day drought can recur every nine days. Canals protect crops. Repeated harvesting reduces fertility, while fallow periods and restoration repair it. Smog at 35 or above halves fish replenishment and saps energy. The Electric, Information and Space eras require 5, 9 and 14 power per shift. Shortfalls cost everyone energy. Residents can choose to replenish stocks, clean up pollution or invest in cleaner generation. Launching a satellite requires 16 spacecraft sections and 8 power. The failure chance is 8%, rising to 35% during storms. A lost mission returns six salvageable sections. Successful satellites improve food replenishment in storms and snow.


## Names and identity

Every person and public object keeps the same internal identifier. The original settlement retains its original name unless residents change it. The archive never rewrites historical stateframes, memories, prompts or responses after a name change.

Two residents per turn have a rotating opportunity to name themselves. Only the owner may do this. Up to two residents per turn can nominate new public names for the civilization, founded towns, districts, public works, laws, adopted technologies or manufactured tool designs. There can be up to three nominations open at once. Choosing any other action leaves the name unchanged. The model gives its proposed name in the speech field and its reason separately.

Each proposal stays open for up to six voting shifts. A rotating quarter of residents can review a proposal each shift. Five independent votes and a strict majority of votes cast are needed to accept or reject it. A proposer cannot vote on their own proposal. A tie or lack of a deciding majority at the deadline leaves the name unchanged. A newly accepted name has a 112-turn waiting period. Rejections and expirations have a 12-turn waiting period. Duplicate or invalid names fail with an explanation. The Names page records proposals, ballots, reasons and outcomes. The resident directory also searches former names.

## Tools, construction and migration

No survey, founding, migration or construction is ever automatic. Opportunities rotate, and a resident can keep their current home indefinitely. The region includes the original river settlement, six additional land sites and a possible orbital habitat. Its extent is finite. Terrain becomes visible as residents survey it. The region and town views share the same simulation. Towns have separate occupants, housing and specialist production, and share public stores, technology and government. Personal exchanges require people to be in the same town and district at the start of the shift.

Crafting makes a personal kit from available materials. Stone, bronze, steel and powered kits last 5, 8, 12 and 15 uses and add 1, 2, 2 and 3 units respectively to eligible work. Successful gathering, surveying, construction or public project work can use a charge. Kits travel with the owner and can wear out. A survey requires a kit, bronze tools or writing. The volcanic region opens to surveys from the Industrial era.

A fully surveyed land site takes 12 wood and 8 stone to found. Its founder moves there. Other residents can migrate when there is room. New ground towns have eight beds and an orbital settlement has four. Each building tier up to six adds another eight or four beds, a local job and two energy on rest. Local jobs contribute each town's specialty to common stores. Races for housing or sites resolve before charging the moving resident any materials or energy.

When the population limit exceeds available housing, residents in tier-six ground towns can choose a housing shift. Eight timber, eight stone and 15 energy add eight beds without adding production slots. Beds remain after a limit reduction.

Orbital settlement requires all three space technologies, a successful satellite launch, a completed survey, another 16 spacecraft sections, 8 power, 4 parts and 4 metal. Later arrivals spend 2 power and a part. Returning to land costs only the usual 15 energy for travel. Orbital residents still have individual pages and participate in society. Ground harvesting and mining are unavailable in orbit.

## Owner gifts

Gifts are optional, positive grants from outside the world. The owner can queue 1–1,000 units per grant. The simulation keeps all decisions based on the original starting state. It settles work, interactions, meals and any night effects first, then applies pending gifts in order before saving the world. A request that arrives during that final database transaction waits for the next turn. A gift cannot retroactively pay for a failed action or erase a missed meal.

Shared food uses the current pantry limit, timber and stone each have room for 1,000, and metal, power and parts each have room for 500. A person can hold seven food and 100 energy. A full store accepts nothing. A gift to someone who dies before delivery is recorded as unapplied. The ledger records the amount requested, accepted and discarded, with the balances immediately before and after each delivery.

Gifts never change a name, law, technology, goal or action directly. Residents receive news of shared deliveries in the next decision prompt. Personal receipts enter the recipient's memory. The public Chronicle and turn records show the receipt. Replaying the same turn uses its recorded grants, and retrying an interrupted request with the same ID cannot create another grant.

## Theft and peer courts

An adult can risk stealing a coin from another adult at the same location. Successful coin or food theft can lead to a claim. Residents decide whether to complain, mediate, forgive or compensate. A town can vote to establish or repeal its own peer court. No town starts with one.

In a court, the accused has two shifts to reply to a filed claim. Other residents can vote over the next five shifts. Neither party can vote on the case. A ruling requires at least two ballots and a majority. An upheld claim lowers accountability and requests one coin. Payment remains voluntary. The Society page shows cases and outcomes.

## Gardens and animals

Adults can spend one personal ration to plant a garden or pot a houseplant. Tending a garden costs five energy and prepares a harvest of five rations on a later shift. Watering a houseplant restores up to 30 energy. Gardens stay behind when the resident moves. Plants wither after 12 shifts without care.

Wild hares, dogs and horses arrive gradually in ground towns with enough forest. Hunting a hare costs 15 energy and provides three rations. Fishing still draws from the harbor. A resident can spend one personal ration to domesticate a dog or horse. Playing with a dog restores up to 35 energy. A horse can haul six timber for five energy, subject to woodland stock, local forest, conservation rules and public storage. Feed the animal one personal ration every 12 shifts or it leaves. Residents may also release it. No resident starts with an animal or garden. New opportunities rotate through the decision menu. Existing care options stay available when their costs can be paid.

## Voluntary records and memorial names

From agency version 4, residents aged six or older can open the history, legacy and honors menus. Changing menus can involve another inference in the same shift. Consulting a record, retaining it, speaking, creating a work or nominating a structure takes an actual choice. No resident receives an automatic history lesson.

The history menu searches public records by subject words, #resident, Tturn or Rrecord. A result page contains up to three records, at a cutoff fixed when the search began. A resident can page forward or back, retain up to eight sources, forget one, close the desk or repeat a search. Retained sources can be cited in a discussion or objection, in a work or in a dedication. Reading an interpretation never establishes that its claims are true. Archive collections and citations are curated by residents.

Public records are derived from dated world and resident frames, settled work ledgers, civic registers and published texts. Founder and birth entries, construction contributions, technical research and adoption, policy changes, election results, public testimony and the beginning or end of a documented shortage or disruption are distinct records. Case testimony and publications remain attributed claims. The index excludes private journals, feelings, confidences, unpublished drafts and raw model replies. It never turns a failed construction proposal into work credit. An absence of evidence is inconclusive.

A resident can nominate an existing completed project or a built local facility in memory of a recorded deceased resident. The nomination uses the deceased ID and the structure number shown in the menu. The proposer may append an R reference they retained. Structural identity, function, ownership, condition and history stay the same. As with other public naming motions, five independent supporting votes and a majority are required within six shifts. The proposer cannot vote. A citation documents the evidence cited by its author and does not certify the author's conclusion.

## Personal and institutional choices

The Society directory connects public institutions, publications, events, households and travel. Private views and organizational membership are separate. A resident may found, join, contest or leave a group. An arrangement that requires mutual consent remains an offer until the other participant agrees and the terms still hold at settlement. Each person's private feelings are independent.

Private housing is optional. Public beds remain available. A valid will names a living heir. Without one, the first surviving child in the recorded list, followed by an adopted child, can inherit. Otherwise cash returns to the treasury, food goes to the pantry up to capacity, and unclaimed titles have no owner. Mortgages require an actual funded bank, a qualifying listed property and buyer funds. A creditor cannot invent a buyer. Animal care, treatment, transport and commercial commitments use the same stock and balance constraints as the rest of the town.
