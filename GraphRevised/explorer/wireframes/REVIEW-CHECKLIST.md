# Wireframe review: keep, change or drop

**What this is for.** One walk through every part of the wireframe before it moves into the React app. Each verdict decides what happens to that part in the move:

- **K (keep):** it moves across as it is.
- **C (change):** say what should change. I fix it in the wireframe first, or during the move if that is easier.
- **D (drop):** it is not moved.

**How to use it.**
1. Open `GraphRevised/exports/wireframe.html` in the browser. If it is stale, rebuild it with `python GraphRevised/explorer/wireframes/build.py`.
2. Go through the sections in any order. Put **K**, **C** or **D** in the verdict column and anything you notice in the notes.
3. Leave a row blank if you have no view yet. A blank is not a verdict.
4. Tell me when a section is done. I can make small fixes as you go, so you are not judging something broken.

Rows marked *mock* are designed but not built; judge the idea, not the content.

---

## A. Getting around (every view)

| # | Part | How to reach it, what to try | K/C/D | Notes |
|---|---|---|---|---|
| A1 | The stage tabs | Card · Graph · Timeline · Map · Chart · Animation · Account · Plan · Storyboard, along the top | | |
| A2 | "Standing on …" | Top left: where you stand and how many things are near it | | |
| A3 | The one box | The bottom drawer: search, jump and commands. Try `why Mark Antony and Julius Caesar`, `elsewhere 31 BC`, `help`. An empty box offers lives and recent places | | |
| A4 | Results and Citations | The two buttons right of the box: results pop-up; the citations you collected | | |
| A5 | Breadcrumbs and Back | Bottom left of the drawer; ← or Alt+← | | |
| A6 | The time slider | Under the drawer: 100 BCE to 20 CE, two handles; "Undated n" at the right | | |
| A7 | The filter chips | History · Interpretations · Fiction off, under the tabs | | |
| A8 | Filters and Navigator panels | The edge tabs, left and right; each floats, docks or hides | | |
| A9 | The lens chooser | "any lens" beside the tabs; try Military | | |
| A10 | Personas | Scholar · Student · Browsing | | |
| A11 | Layout, theme, full screen | Layout ▾ (panels, theme; `t` changes theme) · ⛶ Full screen | | |
| A12 | The Tour | Tour: a walk through the screens with captions | | |

## B. Card

| # | Part | How to reach it, what to try | K/C/D | Notes |
|---|---|---|---|---|
| B1 | The heading | Kind, status, "you are here", the name, the picture and its credit | | |
| B2 | Pictures | The gallery: from their time, later imaginings, maps; "All n pictures" | | |
| B3 | How it is read | The readings with their quotations and who shares them | | |
| B4 | Sources | Each source with its count of facts; a click opens them | | |
| B5 | Passages of note | The chips (interpretation, detail, motive…) and "Show the notes on the stage" | | |
| B6 | Elsewhere and libraries | Records in other networks; "per Wikidata" against "checked there" | | |
| B7 | A fact in place | Click a date on the card: the fact with every source's words, passages and kinds of evidence | | |
| B8 | Account and Wikipedia buttons | "Read Chrystallum's account", "Read on Wikipedia" | | |
| B9 | A place's card | Stand on a place (e.g. Actium promontory): its site today, its gazetteer | | |
| B10 | Read more (D-188, mock) | Actium card, then switch Scholar, Student, Browsing: the picks change (scholarship first; one of each kind; something to read or watch). "All n works, by kind"; Read free, Open Library; Copy BibTeX or RIS (Scholar, Student). "Example" entries are hand-picked; Buy waits on Bookshop.org's terms | | |
| B11 | How far each source is harvested | Actium card: the small circle by each source and each Read more entry (green read through, amber in part, ring indexed, dot cited but not measured, empty held, dashed found only); hover for the numbers. Ferrero, Orosius, Holmes, Eutropius show as waiting | | |
| B12 | Reader demand (doc 58) | Layout ▾ → Reader demand: open and expand a few entities, then the count on "Save counts" goes up; Save gives reader-demand.json (counts per entity id, no personal data) for exports/; Clear empties it. Kept on this device only | | |

## C. Graph

| # | Part | How to reach it, what to try | K/C/D | Notes |
|---|---|---|---|---|
| C1 | The hub laid out by meaning: an event | Graph on the Battle of Actium: part of at the top, sides, before and after, phases strip, places (D-187, mock) | | |
| C2 | The hub laid out by meaning: a person | Stand on Mark Antony, Graph: family, allies and opponents, the life band | | |
| C3 | The old ring | The "Ring" button: compare with C1 and C2 | | |
| C4 | Colour by kind | The "Colour" button: people blue, events magenta, places green | | |
| C5 | A group as the new centre | Click any group header or "+n more" | | |
| C6 | The order of battle | Actium → Participants; the "Poster" button | | |
| C7 | Moments of the battle | Actium → Moments: the eleven phases as a spine; click a phase | | |
| C8 | A big group, split | Antony → Battles and events: split by battle, phase, source | | |
| C9 | The family tree | Antony → the family tree icon beside the centre | | |
| C10 | Lines and nodes | Hover a line for its label; click a line for its fact; double-click a node to stand on it; the Key | | |

## D. Timeline and Chart

| # | Part | How to reach it, what to try | K/C/D | Notes |
|---|---|---|---|---|
| D1 | Timeline | Every dated fact along the years, then the eleven phases inside 31 BCE | | |
| D2 | Chart | Moments per phase, statements by kind, who says it; each bar opens what it counts | | |

## E. Map

| # | Part | How to reach it, what to try | K/C/D | Notes |
|---|---|---|---|---|
| E1 | The base map and movement | Drag, wheel, pinch, + − ⤢; today's coastline; scale bar | | |
| E2 | Pins that carry facts | Size by events; a ring for births and deaths; dashed when only proposed facts give the place | | |
| E3 | A place's card on the map | Click a pin: what happened there by date, born or died there, site today, Stand here | | |
| E4 | A person's places by date | Stand on Antony, Map: numbered stops, the dotted line, the Line button | | |
| E5 | An event's places by phase | Stand on Actium, Map: "phase 3", "where it happened", ▶ Play it | | |
| E6 | Not on the map | The tray, bottom left: places with no gazetteer point | | |

## F. Animation

| # | Part | How to reach it, what to try | K/C/D | Notes |
|---|---|---|---|---|
| F1 | Phases mode | Animation → Phases: the battle phase by phase on a small map | | |
| F2 | The hand-built scene | Scene → "Campaign and battle (hand-built)": 13 steps | | |
| F3 | The generated scene | Scene → "From the break to the blockade (generated)" | | |
| F4 | Captions and Sound | The narration under the map, line by line; the voice (Daniel) | | |
| F5 | The poster style | Poster on: red and blue sides, medallions, gold frame | | |
| F6 | The evidence beside it | The side panel: each statement, its basis, quotations, disputes, corrections | | |
| F7 | Playing and stepping | ▶ Play, ‹ ›, the strip of steps | | |

## G. Reading views

| # | Part | How to reach it, what to try | K/C/D | Notes |
|---|---|---|---|---|
| G1 | Chrystallum's account | Account tab (Actium): the account, each citation opens its passage | | |
| G2 | Notes as a book | Card → "Show the notes on the stage": two columns a page, ‹ › or arrow keys | | |

## H. Curating views

| # | Part | How to reach it, what to try | K/C/D | Notes |
|---|---|---|---|---|
| H1 | Plan | Plan tab: the front door's plan items, approve, reject or defer, the budget bar | | |
| H2 | Storyboard | Storyboard tab: the segments and their forms, approve per segment | | |

## I. Across everything

| # | Question | Your view |
|---|---|---|
| I1 | Is the chrome quiet enough? Too many buttons anywhere? | |
| I2 | Type size: readable, too small anywhere? | |
| I3 | Light and dark: anything that fails in one theme? | |
| I4 | Anything you looked for and could not find? | |
| I5 | Anything that should not be in a reader's app at all (curator-only)? | |

---

## Open questions you can answer while you are here

These are waiting for you elsewhere; answering them during the walk is enough.

- **Story mode** (doc 50 §5): Story by default with Evidence as a toggle? Name sources aloud only where they disagree? May the narrator voice our own causal readings? Military and political arcs first?
- **Map, then and there** (doc 51 §6, question 4): show everything in the time window, or only the lens you read through?
- **Scaling** (doc 53 §7, questions 1–6): the second event, the safe review lane, depth tiers, order, D-182 outside flagships, sides as entities.

## When you are done

I turn the verdicts into the move's specification:
- **K** rows move as they are;
- **C** rows get their change first;
- **D** rows are left behind.

The wireframe is then frozen as the reference, and new UI work happens in the React app.
