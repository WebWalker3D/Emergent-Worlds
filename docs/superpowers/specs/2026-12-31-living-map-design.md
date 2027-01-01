# A bigger, living Alderfall

Status: approved and built on 2026-12-31. Live on the public site the same day. Not committed.

## Why

The owner likes the pixel-art style but feels "there could be more". Today's map is a detailed
still picture. It is repainted once per turn, everyone stands in the same pose, and what the
simulation records about people and supplies only appears as text.

**It works if** someone watching for a minute can see what people are doing, how the town is
faring and that time is passing, without opening another tab.

**It fails if** the map invents activity, slows the AI model down, or stops looking like Alderfall.

## What was decided

- Keep the pixel-art style.
- Build the larger world, not just movement on top of the current map.
- Deliver the movement first, so work can stop after any stage.
- Show only what the simulation recorded.

Everything below is a proposal until this document is approved.

## Approaches considered

| Approach | Trade-off | Outcome |
| --- | --- | --- |
| Movement on top of the current map | Smallest job. Same town, same size, no new detail. | Becomes stage 1 |
| Bigger living world, same style | Redraws most of the map. Current screenshots go out of date. | **Chosen** |
| 3D or GPU lighting | Competes with the AI model for the player's graphics card. | Ruled out |

## The stages

Each stage leaves a complete, working map.

### 1. Movement, on the current map

- **Scenery:** flowing water, drifting smoke, a turning windmill and waterwheels, rocking boats,
  swaying trees. Vehicles, trains and turbines move in the later eras.
- **Weather and light:** falling rain and snow, storm flashes no more than once every 8 seconds,
  wind and cloud shadows. Light eases to the new time of day when a turn settles, and lamps come on.
- **Residents walk** along roads and bridges to their new place when a turn settles, arriving
  within about 8 seconds. They never cross water or walk through buildings. On first load they
  start in place. Someone who changed towns leaves or arrives at the map edge.
- **Residents act out their last settled action:**

| Recorded action | What you see |
| --- | --- |
| harvest, forage, tend, restore | Bending and picking, or working with the town's local product |
| fish | Casting from a pier or the bank |
| log, mine | Swinging an axe or a pick |
| build, develop, found, craft, apply, smelt, fabricate, assemble, generate, launch | Hammering or working at a bench |
| talk, seek, visit, call, share, trade, steal | Facing someone, with a speech, gift, coin or theft mark |
| vote, propose, support, oppose, rename | Raising a ballot |
| study, explore, learn, survey | Reading or looking through a spyglass |
| rest | Sitting or asleep |
| raise | Standing with a child |
| Anything else | Standing |

- **New decisions pop up as they arrive.** When a resident's next choice is accepted, a small icon
  for it appears over their head for a few seconds. They act on it only after the turn settles.

### 2. A bigger Alderfall

- The town grows from 560×320 to **1120×640** art pixels, four times the area.
- Buildings and residents are drawn about half again as large, with yards, gardens, washing lines,
  animals and shop signs. The extra space is mostly room for crowds and new districts.
- All current landmarks stay in the same relative positions: river, two bridges, orchards, fields,
  windmill, market, town hall, quarry, harbor and lighthouse. All seven eras are redrawn.
- **The map opens on the town center** at about today's scale. Drag, scroll, pinch or use the
  buttons and arrow keys to explore. Zooming out shows the whole town.
- Labels for places outside the view sit at the nearest edge. Selecting one moves the view there.
  Labels in view open the residents list, as they do now.
- On phones the opening view is tighter, so residents are at least 12 screen pixels wide.
- Page scrolling still works. The map takes the scroll wheel only with Ctrl held or in the
  expanded view. On touch, one finger scrolls the page and two fingers move the map, except in the
  expanded view.

### 3. A visible story

| Recorded fact | On the map |
| --- | --- |
| Shared food against pantry capacity | Granary fills and empties in five steps |
| Timber and stone | Stockpiles grow and shrink |
| Fruit left in the orchards | More or less fruit on the trees |
| Hungry, malnourished, ill, critical | A mark overhead, with paler color when ill or critical. The action pose stays. |
| Children | Smaller figures |
| Great people | A small gold star |
| Birth this turn | Ribbon and cradle beside the family |
| Death | A marker in a small memorial garden, up to 60, with the full list in the Memorial tab |
| Public works | A site while in progress, a landmark at level 1, larger at levels 3 and 6 |
| Pollution and poor soil | Haze and browner fields |

### 4. A place of its own for every town

Every town keeps the six locations residents can be in, because the simulation needs them.

| Town | Layout |
| --- | --- |
| Sunreach (Plains) | Wide fields around a slow, looping river |
| Pinewatch (Forest) | Clearings and walkways around a woodland lake |
| Stonecross (Mountains) | Terraces climbing a gorge, with a waterfall |
| Cinder Bay (Volcano) | Black shore, lava channels, ash terraces |
| Frostmere (Snow) | Frozen lake with fishing huts for a harbor |
| Highwater (Coast) | Islands joined by causeways |

Growth from level 1 to 6 still adds buildings. The region map and orbital station keep their
current art and gain light movement, such as water, clouds and blinking lights.

## Limits

- **Light on the machine.** The model may be running on the same CPU or graphics card. The first
  target was 12 frames a second in at most 5% of one CPU core. On the development machine an empty
  canvas at that rate already costs about 6%, so the map draws about 7 frames a second at rest, 5
  when zoomed far out and 16 while residents walk. Measured cost over 30 seconds at rest: about 5%
  of a core at the opening view, 6% zoomed out and 8% zoomed out on a rainy night. It stops when
  the tab is hidden or the map is off screen. Painting a new season or era must not freeze the page
  for more than 50 ms (28 ms measured).
- **Reduced motion.** People who ask their system for less motion get a still, complete map.
- **Access.** Every resident stays selectable by mouse, touch and keyboard, with their name announced.
- **Plain JavaScript.** No libraries, image files or build step. Any new file must be added to the
  allowlist in `observer.py`, the copy list in `public/build.py`, `test_public.py` and
  `web/index.html`, with a version tag so browsers don't keep the old one.
- **Older saves** without health, families, towns or great people still draw correctly.
- **The homepage preview** calls `drawVillage` from a background worker and places residents itself
  (`public/site/settlement.js`). It must keep working and show a 560×320 still of the town center.
- **No simulation changes.** The rules, prompts, saved data and API stay as they are.
- **Uncommitted work** in `web/app.js`, `web/index.html` and `web/style.css` is kept.

## Not included

- Sound, 3D or player control over residents.
- New portraits, or changes to the other tabs.
- Replacing the README and homepage archive pictures. They record the original run on day 12.
- Publishing to the live site, committing or making a release. Those need a separate request.

## How it will be checked

- The existing Python tests pass. A new test confirms that every action has a pose or is
  deliberately left standing, and that all six locations exist in all seven land layouts.
- Rendered sheets covering every era, season, weather, time of day, biome and town level are
  reviewed by eye.
- A browser run against a copy of a real world covers a turn settling, walking, panning, selecting
  a resident, a phone-sized screen, reduced motion and frame cost.

## Left to the builder

File structure, how layers are cached, how walking routes are stored, exact palettes, building
designs, and the timing of individual animations.
