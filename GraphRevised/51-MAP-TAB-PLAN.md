---
status: draft
date: 2026-11-25
author: Claude Code (graph1-05), for the curator
---

# 51 — The Map Tab: a Plan

**Status:** M1 and M2 built (2026-11-28, D-186); M3–M4 planned. It touches no fact and no story, so D-182 does not hold it. The questions are in §6.

## 1. Where it stands

The Map tab (D-103) is the stage mode least developed. [explorer/wireframes/template.html](explorer/wireframes/template.html), `renderMap`:

- **No basemap.**
  - A grey placeholder ("Base map goes here") and a 5° graticule.
  - A fixed window of 2°W–40°E and 28°–47°N, centred on Actium whatever you stand on.
  - Zoom only, about that one point: no pan.
- **Places only.**
  - 28 of the graph's 32 Places have a point, all from Pleiades.
  - Four have none, and the map does not say which. The tray shown in the Animation is missing here.
  - A pin is dark when the Place is near where you stand and faint otherwise. Nothing on the map says *what* happened there.
- **No time.** The caption says "the time slider drives it too". It does not: `renderMap` never reads the slider.
- **None of what we already hold is shown.**
  - 65 `occurredAt` facts, 10 `bornAt`, 9 `diedAt`, 1 `producedAt`.
  - The scenes' legs and routes.
  - The coastline and hillshade basemap the Animation already carries (`DATA.basemaps`).

Meanwhile the Animation has a real basemap, geographic zoom and drawn movement. The Map is behind the view built after it.

## 2. What the Map is for

The Animation tells one stretch of time as a story. The Map answers different questions, from wherever you stand:

1. **Where did this happen?** An event, its phases and its places.
2. **Where was this person?** Born, died, fought, held office, all dated.
3. **What happened here?** A place's events in time order.
4. **What else was happening then?** The world synchronism of the product direction: everything held for a span of years, across the map.
5. **What don't we know?** Places with no point, and events with no place.

Every mark is still a fact with its voices. A pin's card names its gazetteer, and a line says whether it is sourced or drawn (D-172).

## 2a. Use cases (curator and Claude, 2026-11-25)

**A. Where it happened**
1. Where an event happened: its phases and places.
2. Where a person was over a life, in date order.
3. What happened at a place, over time.

**B. Context**
4. What else was happening then (world synchronism).
5. Who came from where: a coalition drawn as a geography.
6. Who controlled what: provinces and spheres. Not held; no borders the sources don't give.

**C. Historical thinking**
7. Where the sources disagree about place: readings side by side.
8. Where the writers were: the writer's vantage point in place and time.
9. Where the event was remembered: monuments, games, mints (doc 49).

**D. Things at the place** (curator, 2026-11-25)
10. **What survives or has been made there.**
    - *Artifacts.* An object has two places: where it was found and where it is now. Wikidata holds the first as P189 (location of discovery) and the second as P276 (location) or P195 (collection). The map shows both, joined. The Nicopolis victory monument and its museum are the first Actium case.
    - *Reconstructions.* Modern drawings, 3D models and videos of the place are links only, never stored (D-180).
    - The Commons images already classed "place today" (D-114) belong here too.
11. **Then and now.** Where the place is today: a modern view of the site, with its modern name (Actium at Preveza and Aktio). It also shows how the site has changed, for example a coast that has moved, *where a source says so*.

**E. Exploring and curating**
12. From a place into the graph: a walk such as purple dye from Tyre, murex, the toga's stripe (doc 45).
13. What is missing: points, places and objects, each gap with an agent's proposed fix for the curator to veto.

**Not for:** ship positions or roads as fact; borders we don't hold; travel times while ORBIS is pinned; storytelling, which is the Animation's.

### The modern view (case 11): three ways, cheapest first

| Way | What the reader gets | Cost and terms |
|---|---|---|
| **Link out** | "Open in Google Earth" or Google Maps at the Place's Pleiades point | No key, no cost. The point is ours (Pleiades), so nothing is stored from the provider (20 §4a) |
| **Imagery toggle** | A satellite layer under the ancient map, at the same zoom | Needs an imagery source whose terms allow it, read first (rule 17): for example the Sentinel-2 cloudless mosaic (EOX, CC BY for the 2016 release) |
| **3D globe** | Google photorealistic 3D tiles: fly to the site in the React port (D-103) | A Map Tiles API key, billed per use; Google's terms forbid caching or storing the tiles |

**Curator, 2026-11-25:** the first build stays with what the graph already holds. Objects and reconstructions (case 10) come later, after a Wikidata pass for objects found at our places or held from them.

Recommended: build the link-out with M1. Add the imagery toggle with the React port. Then decide on 3D once the port exists.

## 3. The plan, in four steps

Each step is usable on its own, and none needs a model call.

### M1. A real map (the base)

- **Basemap.**
  - Coastlines and land from Natural Earth (public domain), 1:10m, clipped to the Mediterranean and the Near East. It is cut once by a script and held in the page like the Animation's basemap.
  - The Animation's own coastline and hillshade are used where they cover the view (Actium), so the two views match.
- **Extent and movement.**
  - The view fits what is shown, not Actium.
  - Pan by dragging, zoom by wheel and pinch, and a "fit" button.
  - Label and pin sizes are counter-scaled as in the Animation (`u()`).
- **Labels.**
  - Place labels collide-free, with the minor places dropped at low zoom.
  - Ancient names, as the graph holds them (Corcyra, not Corfu).
- **The missing places.** A "Not on the map" tray lists the Places with no point, the same tray as the Animation's.
- **Caption.** The one that claims the slider until M3 makes it true.

### M2. What happened where (facts on the map)

- **Pins carry their facts.**
  - Size by the number of events held at the place.
  - A ring for births and deaths, and a mark for events whose place is only proposed (dashed, as on the Graph).
- **A place's card on the map.**
  - Click a pin: its events in time order, the people born or died there, and its gazetteer record (Pleiades id *with its name*).
  - Each row opens the fact's card.
- **Standing on a person shows their life geography.**
  - The places of birth, death, office, battles and travels, numbered in date order and joined by a thin dotted line.
  - The line is drawn, never sourced: the caption says so.
- **Standing on an event** shows its phases' places, lit as the Animation lights them. "Play it" opens the Animation if a scene exists.

### M3. Time (the slider drives the map)

- **The slider filters the map.** Outside the window a mark fades; inside it, the mark shows its date on hover. Undated facts stay, as on the Timeline.
- **Then and there.** A "what else, then" switch shows every event held in the window, not only those near you: the world-synchronism view. Events that sit outside the focus's lens are marked as such.
- **A play button steps the window year by year,** or by phase inside one event.

### M4. Movement and gaps

- **Routes from the scenes.** Standing on an event with a scene, its legs are drawn faintly, sourced and inferred styled apart. The disagreements (routes) show as alternatives, as in the scene. This reuses `DATA.sceneSets`; no new data.
- **Gaps as leads.**
  - The tray grows into a gap list: places with no point, events with no place, and places named in passages but held as no Place.
  - For the curator, it is a list to veto, not to work through: each row proposes a `SOURCE_PLAN` or `REGISTER` item for the orchestrator. An agent then proposes the Pleiades match, and the curator reviews it (minimal curator work).
- **Distance and travel time (ORBIS)** stay out while ORBIS is pinned.

## 4. The renderer

D-103 left the choice open: MapLibre with terrain tiles (`explorer/experiments/map-terrain.html`), or Google 3D tiles.

**My recommendation:**
- **The wireframe stays inline SVG.** It works offline, holds one file, and matches the Animation's code (zoom, counter-scaling, basemap). With 28 points, SVG is far from its limits.
- **MapLibre comes with the React port of the Explorer.** It suits many more points, real tiles, terrain and an ancient-world tile set. That set is the Ancient World Mapping Center's (AWMC, CC BY 4.0). It is attribution-only, so it comes after public-domain Natural Earth, per public-domain-first.

The data contract is the same for both. `coordinates` are already in shape 26 §4, and M2–M4 need only what `DATA` already carries, plus three derived lists:
- `occurredAt`, `bornAt` and `diedAt` facts per Place, with their years;
- a person's dated places;
- the gap list.

## 5. Cost and order

| Step | Work | Model spend | Needs |
|---|---|---|---|
| M1 | basemap cut script, pan/zoom, labels, tray | none | Natural Earth download (public domain) |
| M2 | pins with facts, place card, life geography, event lighting | none | none |
| M3 | slider filter, then-and-there, play | none | none |
| M4 | scene legs on the map, gap list into plan items | none (the plan items it proposes cost when approved) | graph1-1a for the item shape |

Suggested order: M1 → M2 → M3, with M4 after the lens runs (more places and events will exist by then).

## 6. Questions for the curator

1. **Renderer:** keep SVG in the wireframe and use MapLibre in the React port (my recommendation)? Or move the wireframe to MapLibre now?
2. **Basemap:** plain coastlines and land (Natural Earth, public domain), or with terrain shading? The shading would come from the Animation's hillshade where it covers the view, and elsewhere from a public-domain elevation model (NASA SRTM, cut once).
3. **Life geography:** join a person's places with a dotted line in date order? Or show numbered pins only, with no line, since no source gives the road between?
4. **Then and there:** should the synchronism switch show everything in the time window, or only events of the lens you are reading through?

## 7. Built: M1 (2026-11-28, D-186)

The curator said "go ahead and build the map, M1 first", so the §6 questions were taken as recommended. Questions 3 and 4 wait for M2 and M3.

- **Land.**
  - `explorer/wireframes/cut_basemap.py` cuts Natural Earth's 1:10m land (public domain) to 10°W–50°E and 22°–50°N.
  - It clamps each ring to the box (a clamped ring fills the same points inside the box), simplifies to 0.005° (about 500 m) and rounds to 0.001°. The result is 293 rings, 13,542 points, 208 KB.
  - The file `explorer/basemaps/mediterranean.json` is git-ignored data. `build.py` carries it as `DATA.mapBase`.
  - The map is equirectangular, true in scale at 38°N.
- **Movement.**
  - The view fits the places near where you stand.
  - Drag pans: the picture moves at once and the labels are laid out again on release.
  - Wheel and pinch zoom about the pointer. The + and − buttons zoom about the chosen place, and ⤢ fits again.
- **Marks.**
  - Labels are placed greedily, most important first (the chosen place, then nearby places, then by number of facts), in four positions; none overlaps a label or a pin.
  - A scale bar; a "Not on the map" tray (4 places); a credit for Natural Earth and Pleiades.
- **The site today.** A Place's card links to Google Earth and Google Maps satellite at its Pleiades point, and to the Pleiades record.
- **Tests.** `tests/test_cut_basemap.py` covers clamping, simplifying and dropping slivers.

**Seen while building:**
- At high zoom the 1:10m coast is coarse (the Actium narrows are about 500 m across). A finer cut for small areas can come with M2.
- The graph labels Corcyra as "Corfu", against the names-of-the-time rule. That is a graph label to fix, not a map one.
- "Ionian Sea" is a point that pulls the fit westward.

## 8. Built: M2 (2026-11-28)

The curator said "go ahead with map M2". Question 3 (life geography) was taken as M2 is written above: a dotted line in date order, with a button to hide it.

- **Pins carry their facts.**
  - A pin's size grows with the events held at the place.
  - A ring marks births or deaths there.
  - A dashed pin is a place that only proposed facts give.
  - Lit pins take the place colour of the kind palette (D-187).
- **The place card on the map.**
  - A click on a pin opens a panel with the gazetteer record (Pleiades id with the place's name).
  - It lists what happened there in date order, then who was born or died there, then the site-today links and "Stand here".
  - An event's year is its own, or the year of the event it is part of, said so ("31 BCE in Battle of Actium").
  - Each row opens its fact's card.
- **Standing on a person: places by date.**
  - Birth, events with a year of their own, and death are numbered and joined by a dotted line, labelled as drawn, not a route. For Antony: Rome 83 BCE, Actium and the Ionian Sea 31 BCE, Alexandria 30 BCE.
  - The places of events with no year of their own are lit but not numbered.
- **Standing on an event: its places by phase.**
  - The event's own places say "where it happened". Its phases' places are labelled "phase 3" or "phases 1, 8, 10".
  - "Play it" opens the Animation when a scene exists.
- **The fit** fits what is lit and leaves room for the panel and the tabs.

**Seen while building:**
- Most of Antony's 180 events have no year of their own, so his numbered places are few. Dating moments by their phase would add more; that needs the phase years in the graph.
- "Ionian Sea" is a point, so his line zigzags through it in 31 BCE.
