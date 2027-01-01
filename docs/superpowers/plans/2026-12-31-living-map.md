# Living Map Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Turn the still map into a larger, animated town that shows what the simulation recorded.

**Architecture:** A pure planner turns a layout and world state into terrain masks, props and walking
routes. A painter bakes those into one backdrop in short slices. A 12 fps loop draws the visible window
at art-pixel resolution, adds moving things in depth order, then redraws whatever stands in front of them.

**Tech Stack:** Plain browser JavaScript, Canvas 2D, Python `unittest`, Node (tests only, skipped if absent).

**Spec:** `docs/superpowers/specs/2026-12-31-living-map-design.md`

## Global Constraints

- No libraries, image files or build step. No changes to rules, prompts, saved data or the API.
- World 1120×640 for land towns. Region map and Orbit stay 560×320.
- About 12 fps, at most 5% of one CPU core (changed while building: see the spec's limits), stopped when hidden. No paint slice above 50 ms.
- Reduced motion gets a still, complete map.
- Older saves without `life`, `civ`, `lands`, `great` or `condition` still draw.
- `drawVillage(canvas, world, town, people)` stays callable from a worker and yields a 560×320 still.
- Keep the uncommitted edits in `web/`. Do not commit or deploy. The owner has not asked for either.

## Review Focus

- A "Produce" applicant who was turned away: waits, or acts out the recorded fallback. Never shown producing.
- 100 residents in one place: everyone gets a separate, reachable spot.
- The page changes or the tab hides while a scene is being painted: work stops, no errors.
- Names containing HTML or quotes: shown as text in tooltips and links.
- A resident dies, is born or changes town between polls: no ghost and no crash.

## Files

| File | Responsibility |
| --- | --- |
| `web/pixels.js` (new) | `Pixels`: random numbers, noise, pixel pen, sprite sheet |
| `web/kit.js` (new) | `Kit(pen, style)`: painters for buildings, nature and objects |
| `web/layouts.js` (new) | `Layouts`: seven towns as data. `planTown(world, town)`: masks, props, spots, routes. No canvas |
| `web/actors.js` (new) | `Actors`: outcome reading, poses, resident sprites, icons, spot assignment |
| `web/map.js` (rewrite) | `paintTown`, frame drawing, `drawVillage`, `MapView` (camera, input, loop) |
| `web/portraits.js` | Expose `look(person)`. Portrait output must stay identical |
| `web/atlas.js` | Unchanged art. Expose the water mask for glints |
| `web/app.js`, `style.css`, `index.html` | Mount `MapView`, labels, tooltips, script tags |
| `public/site/settlement.js`, `public/build.py`, `public/civ.conf`, `observer.py`, `test_public.py` | Ship the new files |
| `test_map.py` (new) | Runs the pure modules in Node |

---

### Task 1: Pixels, outcomes and poses

**Produces:** `Pixels.random(seed)`, `Pixels.noise(x,y,n)`, `Pixels.pen(ctx)`, `Pixels.Sheet`,
`Actors.outcome(person) -> {action, worked, partner}`, `Actors.pose(action, worked) -> string`, `look(person)`.

- [x] Write `test_map.py`: `outcome({action:'tend', effect:'Alderfall: all 6/6 jobs taken. No energy spent. No fallback chosen.'})` gives `worked:false`. `'… Fallback forage: Foraged 1…'` gives `action:'forage'`. `'Fern Lin spoke to Omar Moss. …'` gives `partner:'Omar Moss'`.
- [x] Test that every action from `society.GATHER`, `frontier.ACTIONS`, `progress.ACTIONS`, `survival.ACTIONS`, `naming.ACTIONS` and the social actions has a pose.
- [x] Run and see it fail, implement, run and see it pass.
- [x] Compare all 100 portrait images before and after the `look` change. Expect identical bytes.

### Task 2: Layouts and planner

**Produces:** `Layouts[biome]`, `planTown(world, town) -> {w, h, water, road, solid, props, places, lots, key}`,
`route(plan, from, to) -> [x,y,…]`, `spots(plan, place, kind, n) -> [[x,y,face]…]`.

- [x] Tests, for all seven layouts, levels 1 to 6 and eras 0 to 6: six places exist. 100 spots per place are distinct and walkable. Routes exist between all place pairs, and no step is on water or a solid cell.
- [x] Implement until they pass.

### Task 3: Kit and town painter

**Consumes:** Task 2's plan. **Produces:** `paintTown(plan, world)` as a generator that yields between slices
and returns `{backdrop, sheet, props, movers, smoke, lamps, waterMask}`, plus `drawVillage`.

- [x] Port the existing painters, enlarge by about 1.5, add yard detail, and keep all seven eras.
- [x] Render sheets for every era, season, biome and level. Review by eye and fix.
- [x] Measure slices. Expect none above 50 ms.

### Task 4: Residents and motion

**Consumes:** Tasks 1 to 3. **Produces:** `drawFrame(ctx, scene, window, time, state)`.

- [x] Resident sprites with walking, working, talking, voting, reading, resting and waiting poses.
- [x] Water, smoke, windmill, wheels, boats, flags, vehicles, swaying trees, rain, snow, wind, storm flashes at least 8 seconds apart, and light that eases between times of day.
- [x] Walking after a settled turn, finished within 8 seconds. Icons when `status` becomes `accepted`.
- [x] Review frame sequences by eye.

### Task 5: MapView in the app

**Produces:** `new MapView(root, {label, open})`, `.update(state, target)`, `.zoom(step)`, `.destroy()`.

- [x] Replace `drawPeople`, `adjustZoom` and the canvas calls in `dashboard()`. Opening scale is `max(width/560, 1.05)`.
- [x] Mouse drag, Ctrl+wheel, arrow keys, two-finger touch, edge labels, tooltips, focusable resident links.
- [x] Browser test for the behaviors above, reduced motion, a phone size and the Review Focus cases.

### Task 6: Visible story

- [x] Granary, stockpiles, fruit, health marks, children, great people, births, memorial garden, public works, haze and poor soil, each driven by the field named in the spec.
- [x] Render a sheet of low, middle and high values for each and check that they differ.

### Task 7: Region, Orbit and public site

- [x] Light movement on both, through `MapView`.
- [x] Update every allowlist and the homepage worker. Run a public build and view the homepage preview.

### Task 8: Final check

- [x] Full Python suite, all render sheets, and a browser run on a copy of real world data with a turn settling.
- [x] Measure CPU use over 30 seconds and compare with the 5% limit.
- [x] Re-read the spec line by line against the result. Report anything missing.
