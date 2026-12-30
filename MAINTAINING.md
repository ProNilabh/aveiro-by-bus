# Maintaining Aveiro by Bus

Notes for whoever updates the site or its data. The short description of the project and the patch notes are in `README.md`.

## Releases and version numbers

The site uses semantic versioning, MAJOR.MINOR.PATCH.

- **PATCH** (0.1.0 → 0.1.1): bug fixes or small corrections only, nothing new for users.
- **MINOR** (0.1.1 → 0.2.0): a new feature or a noticeable improvement.
- **MAJOR** (0.x → 1.0.0): reserved for the official public launch, and later for a complete redesign or rewrite. Never bumped without the owner's say-so.

For every release:

1. Set the number and the date in `version.json`. This is the only place the number is typed for the data: the build copies it into `data/gtfs/feed_info.txt` and `data/network.json`, and the About page shows it.
2. Put the same number in the cache name at the top of `sw.js` (`aveiro-by-bus-0.1.0`). A new name makes phones fetch the new files.
3. In `README.md`, move the current "Patch notes" section to the top of "Previous patch notes" (as a `### vX.Y.Z (date)` heading) and write the new one at the top (`## Patch notes — vX.Y.Z (date)`, 3 to 6 short bullets). Old patch notes are never deleted.
4. Run `python3 scripts/build.py`. Its last check fails if the number is not the same in all of these places or if the README headings are missing.

## What is in the folder

| Path | What it is |
|---|---|
| `index.html`, `css/`, `js/` | The website. Plain HTML, CSS and JavaScript; nothing to build. |
| `js/config.js` | The feedback form address and two optional links (see "Settings"). |
| `version.json` | The release number and date. |
| `vendor/` | Leaflet (the map library), the leaflet-rotate plugin (turning the map) and the Barlow font, all stored here so no other site is contacted except the map tiles. |
| `data/network.json`, `data/lines/*.json`, `data/places.json`, `data/fares.json` | What the website loads. Generated; do not edit by hand. Line files of BusWay start with `bw` (`bw36.json`). |
| `data/alerts.json` | Service alerts. **Edited by hand** (see "Edit alerts"). |
| `data/gtfs/` | GTFS-style files generated from the transcriptions: `agency`, `routes`, `stops`, `trips`, `stop_times`, `calendar`, `calendar_dates`, `shapes`, `feed_info`, plus `calendar_attributes` (which day type and footnote each service is). Extra columns say where a value comes from: `position_source` in `stops.txt`, `time_source` in `stop_times.txt`. |
| `data/source/lines/` | One transcription per timetable PDF. The record of every printed time on the site. |
| `data/source/feed/` | What the site takes from the operator's GTFS export: stop codes and positions, route lines, times between the printed ones, and a log of the comparison. The export itself is not in the repository. |
| `data/source/` (other files) | `calendar.json`, the official stop list, `places.json`, the OpenStreetMap stop positions and traced paths (the fallback), the placement log, and `ocr_readings.json` (the two machine readings of every cell of the image timetables). `zones.json`: fare zones that the timetables do not settle (see "Fare zones on the map"). |
| `data/source/busway/`, `busway_lines.json`, `busway_stops.json`, `busway_log.json` | BusWay, the second operator: what `import_busway.py` took from BusWay's public data, which lines the site carries, decisions about shared stops taken by hand, and the log of what the build decided (see "BusWay"). The raw file is not in the repository. |
| `data/source/fares.json` | The two operators' fare tables, **copied by hand** (see "Fares"). |
| `data/REPORT.md` | Every name correction, uncertain cell, approximate stop and mismatch, and the full comparison with the operator's export (section 6). |
| `scripts/` | Python scripts (standard library only) that turn `data/source/` into `data/gtfs/` and the website JSON, and check the result. |
| `tools/place-stops.html` | Map page for confirming or fixing stop and building positions. |
| `sw.js`, `manifest.webmanifest`, `icons/` | Lets phones install the site as an app and open it offline. |

To look at the site on a computer, start a small server in the folder (`python3 -m http.server 8000`) and open <http://localhost:8000/>. A page opened straight from the disk cannot load its data.

## Settings

All in one small file, `js/config.js`:

| Setting | What it does |
|---|---|
| `FEEDBACK_URL` | The feedback form (a Google Form). Linked on the About page, under "Found a mistake?". Set it to `''` to hide the link. |
| `AUTHOR_URL` | Optional. When set, the words "a master's student at the University of Aveiro" in the credit become a link to it. Empty by default: the credit is plain text and no name appears on any page. (The `LICENSE` file names the copyright holder of the code.) |
| `REPO_URL` | Optional. The GitHub repository. When set, the About page shows "Source code on GitHub". Empty by default: no GitHub link is shown. |
| `REALTIME` | The two addresses of the live feed (GTFS-Realtime: vehicle positions and trip updates) and how often they are read, in seconds. Set it to `null` to switch live buses off. |

## Which source decides what

1. **The timetable PDFs** published by Aveirobus decide which lines exist, the times, the day types and the validity dates. Always. A printed time is never changed.
2. **`official_stop_names.txt`** decides how a stop name is spelled.
3. **The operator's GTFS export**, shared by the Câmara Municipal de Aveiro, decides which stop of a pair a line calls at (A, B or no letter), where a stop is, the route between two stops, and the time at a stop for which the PDF prints none. It covers 18 August to 2 September 2026 only (school holidays), has no Line 12, and has Line 11, Azul and Verde as they were before their current timetables, so it cannot replace the PDFs.
4. **OpenStreetMap** provides the map, the campus buildings, and the stops and routes the export does not have.
5. **BusWay's public timetable data** (GTFS) decides everything about the BusWay lines: stops, names, positions, times, days and route lines. Nothing in it is changed or filled in.
6. **The two fare tables** (Aveirobus "Gama Tarifária", BusWay "Tarifas") decide every price. The Aveirobus **network map** decides a stop's fare zone where it differs from the line timetable (two stop pairs on Line 3, see "Fare zones on the map").

## Update a timetable

1. Open the line's file in `data/source/lines/`, for example `11.json`.
2. Each table has `rows`: a stop name and its times, in the same order as the columns of the PDF. Change the times. `-` means the bus does not call there. Keep the number of times in every row equal to `columns`.
   - A lower-case letter straight after a time is a footnote: `e` school days, `j` until 30 June, `q` school Wednesdays and Fridays, `t` school Mondays, Tuesdays and Thursdays. Example: `07:45j`.
   - A `?` after a time marks it as uncertain; the site then shows the `?`.
3. If the edition changed, update `pdf.validity_text`, `pdf.edition` and `pdf.valid_from`.
4. If stops were added or removed, edit the `stops` list of that direction (full stop order, official spellings, zone).
5. Run `python3 scripts/build.py`. It rebuilds `data/gtfs/`, the website JSON and `data/REPORT.md`, then runs the checks. Fix anything it reports under ERRORS. Add `--pdf-dir FOLDER` to also re-read the text PDFs and compare them with the transcriptions.
6. Publish the changed files as a new release.

Less common fields in a line file:

- `"timed_only": true` on a stop: the stop is served only by trips that print a time for it (Line 10 has two).
- `"added_from"` on a stop: the PDF diagram for that direction does not show the stop; it says where the stop comes from (Lines 6 and 10 have four from the operator's export).
- `not_served` on a direction: stops that some trips skip. `when_trip_serves` / `when_trip_lacks` name the stop that tells those trips apart; `"Name#2"` means the second time that name appears in the direction.
- `column_marks` on a table: columns the PDF marks as connecting with another line (the dots on Lines 5 and 7).
- `report_notes`: free text that is copied into section 4.5 of `data/REPORT.md`.

When a timetable changes, the times taken from the export for that line may no longer fit. The build only uses an export time between two printed times that the export has at the same minute, so a changed trip falls back to estimates by itself; run the import again (next section) to refresh the comparison.

## The operator's GTFS export

The Câmara Municipal de Aveiro sent a GTFS export of the network in December 2026. The raw files are **not** kept in the repository, because the terms for republishing them have not been agreed. To import an export (a new one, or the same one again after a timetable change):

1. Unzip it into a new, empty folder outside the site folder.
2. Run `python3 -I scripts/import_feed.py FOLDER`.
3. Run `python3 scripts/build.py`.

The import compares every transcribed trip with the export and writes only what the site uses to `data/source/feed/`: `about.json` (which export), `stops.json` (official code, name, position), `positions.json` (which official stop each stop of each line is), `times.json` (times between the printed ones), `segments.json` (route lines between consecutive stops) and `log.json` (everything it found: printed times that are not in the export, stops that differ, what was left out). It never writes to `data/source/lines/`. The build then applies it, and section 6 of `data/REPORT.md` shows the result.

Without `data/source/feed/` the build still works, from the PDFs and OpenStreetMap alone, as it did before version 0.1.0.

Things to ask the Câmara for when there is a chance: an export that covers school days, Line 12, and the current Line 11, Azul and Verde; the terms for publishing data derived from it; GTFS-Realtime for live positions.

## BusWay

Since version 0.7.0 the site carries the BusWay lines that serve Aveiro (16, 17, 18, 19, 20, 25, 32, 33, 34, 35, 36, 37): the lines of BusWay's own "Aveiro" booklet, which are exactly the BusWay lines with a stop in the city. The Câmara Municipal de Aveiro asked for them on 19 December 2026 and gave the address of BusWay's public data.

**To update** (do it at least before each school term, and whenever BusWay changes a timetable):

1. Download <https://gtfs.itbusway.eu/GTFS_CIRA.zip> and unpack it into a new, empty folder **outside** the repository. The zip and the unpacked files are never committed.
2. Run `python3 -I scripts/import_busway.py FOLDER` (the `-I` keeps Python from picking up anything in that folder as code). It rewrites `data/source/busway/`: the twelve lines only, every trip and time as BusWay has them, thinned route lines. It stops with a message if the file is not as expected (a time with seconds, a trip with no route line, an unknown season code).
3. Run `python3 scripts/build.py`, read section 7 of `data/REPORT.md` (new shared stops, stops left on their own, the calendar) and the warnings of check 15, then publish as a new release.

To add or drop a line, edit `data/source/busway_lines.json` and import again.

What the build decides (`scripts/lib_busway.py`), and how to overrule it:

- **Shared stops.** Inside Aveiro both operators use the same poles, with their own stop lists. A BusWay stop becomes the same stop as an Aveirobus one when they are within 35 m and buses of both pass in the same direction (so the two sides of a road are not mixed up), or within 70 m when they also have the same name and side letter. The site then shows the Aveirobus name, and BusWay's name on the stop page where it differs. `data/source/busway_stops.json` overrules this by hand: `same`, `different`, `group`. One entry so far: BusWay's single stop for the bus terminal is not merged into an Aveirobus quay (Cais 1, Cais 2), because BusWay's data does not say which quay its buses use.
- **Places people look for.** BusWay's stop list gives a stop a name and a street, never a town, so nobody finds "Costa Nova" by typing it. `also_called` in `data/source/busway_stops.json` gives a stop the name its place is known by, with where that name is printed (so far the two beach ends of lines 35 and 36, named as in BusWay's timetable booklet). `names` are shown under the stop's name and searched; `find` are words such as "beach" that are searched and never shown. Check 15 fails if the stop has gone or changed its name.
- **Stop pairs.** A BusWay stop that is not an Aveirobus stop joins the Aveirobus pair of the same name when one is within 150 m (often the other side of the road, where Aveirobus stops on one side only); otherwise stops with the same name within 300 m form a pair. BusWay's names are shown exactly as in its data, capitals included.
- **Day types.** BusWay's services become three day types, the columns of its booklet. The season codes (PE, FE, C, D, E, EA) become footnotes; their wording is in `js/i18n.js` and `js/lang/*.js` (`bw.s.*`).
- **Public holidays.** Where the data has a one-day timetable for a holiday, that is used. On a national public holiday it has no entry for, the Sunday and public-holiday timetable runs, as the booklet says and as the data itself does for the holidays it covers. Check 15 proves the second part on every build and lists the days the rule was applied to.
- **School period.** The data has dates for school-period trips for the current term only. When BusWay announces the next term before its data has it, add the term to `busway_school_periods` in `data/source/calendar.json`, with its source (since version 0.11.1; now 4 January to 5 February 2027). The build stops and asks for the entry to be deleted once the data covers it. After its last day the site keeps the all-year trips and warns, on trip plans and stop pages, that some BusWay buses may be missing. Import again as soon as BusWay publishes the next term.
- **No live positions.** The live feed is Aveirobus's. BusWay lines and stops say "timetable only".
- **Look.** BusWay publishes no line colours. Its badges are outlined and carry a small "BW" (`.badge--o` in `css/app.css`), its lines are drawn in one neutral colour (`COLOR` in `lib_busway.py`), and stops only BusWay uses are small pale-grey dots with no fare zone. Aveirobus always comes first: in the list of lines, on stop pages and in the list of stops, where the stops outside the city network stay folded until opened.

## Fares

Since version 0.7.0: a Fares tab (tickets and passes of both operators) and a fare box under every planned trip.

- **Where the prices are.** `data/source/fares.json`, copied by hand from the two official tables. Each product has an `id`, its official Portuguese name (`pt`, shown under the translated label) and its price in cents. When a table changes: replace the prices and the `in_force` date, read the file against the table twice, run `python3 scripts/build.py`. A new product also needs a label `fare.<id>` in all six languages; check 13 says which are missing.
- **What the fare box works out**, and nothing more: one ticket from the driver for each bus or boat, added up; for an Aveirobus bus, the zone a pre-bought ticket or pass needs (Zone 2 when the ride starts or ends at a Zone 2 stop, otherwise Zone 1); for BusWay line 36 followed or preceded by the ferry, the combined ticket instead of two tickets.
- **What it does not claim.** The Aveirobus table does not say that one ticket covers a change of bus, so two Aveirobus buses count as two tickets and the box says why. A trip on both operators needs a ticket from each, and the trip list marks it ("2 tickets").
- **Age.** Reduced fares depend on age, so the fare box asks "How old is the traveller?" (four bands that fit both tables). The answer lives in a variable of the page: it is never written to `localStorage`, and reloading the page forgets it. The owner's rule (17 December 2026): nothing about the user is stored except language, theme and favourite stops.
- **One pass for both operators** (since version 0.11.0). `busway.both` in `fares.json`: the monthly pass for BusWay and Aveirobus, and the add-on. Aveirobus's own "Passe Intermodal" is something else (an add-on for Transdev passes) and is only mentioned.
- **BusWay 2027.** Its new table is in force from 1 January 2027 with the same prices. On that date put its title, address and date in `busway.doc` and remove `next` and `_next`.
- **Left out**: the vehicle fares of the ferry. The Fares page links to the official table.
- **Where to buy.** `data/sales.json` is edited by hand; the build does not touch it and check 18 reads it. It holds the bus station's hours, BusWay's agents and the shops that load Aveirobus passes. `special` lists days with other hours, which disappear from the site once they are past. The bus station's place page shows the same hours.
- BusWay's GTFS file also has fares; they contradict its fare table and are not used (section 7.4 of the report).

## Settings and accessibility

Since version 0.8.0. `js/settings.js` holds the settings, `js/views/settings.js` the page. They describe what the site does ("less walking"), never the person, and no text asks about a disability.

- **Stored keys** (all `abb:`): `cb` colour-blind friendly, `hc` high contrast (follows the device's own "more contrast" setting until it is chosen), `fs` text size, `speed` walking speed, `direct` and `less` the two switches under the trip search, `signal` and `ahead` the get-off alert.
- **Display settings** are attributes on `<html>` (`data-cb`, `data-hc`, `data-fs`); their styles are at the end of `css/app.css`. Text size uses CSS `zoom` on the panel, because the stylesheet is in pixels.
- **Colour-blind friendly.** Zone 1 is round and orange, Zone 2 square and dark blue, the ferry a white diamond (`CB_FILL`, `CB_SHAPE` in `js/mapview.js`). On a planned trip each bus carries its number on the route, and the second bus has a white stripe. The line colours themselves stay: fourteen colours cannot all be told apart, so the number carries the meaning.
- **Walking speed**: 80, 55 or 40 m per minute (`SPEEDS`). It replaces the speed in `data/network.json` when the page starts.
- **Less walking** keeps the trips with at most 400 m on foot in total or, when that is more, up to 200 m more than the shortest walk found in the next three hours (`LESS_WALK_*` in `js/planner.js`).
- **Get-off alert** (`js/views/ride.js`). It places the phone's position on the route of the planned bus and counts the stops ahead. It says "get ready" one or two stops before, and "get off here" within 250 m of the stop. Without a usable position it falls back on the planned time and says that it is only the timetable. A website cannot run with the screen off, so the page keeps the screen on where the browser allows it and says so where it does not. iPhones do not let websites vibrate.

## Wheelchair access

Since version 0.9.0. `data/source/accessibility.json` says, for each operator, whether wheelchair access is confirmed (`yes`) or not (`unknown`), who said so and when. The build puts it in the site data (`agencies[..].wheel`) and in GTFS (`wheelchair_accessible`: 1 confirmed, 0 no information); check 17 compares them.

- **Only official answers count.** A wrong "accessible" can leave someone stranded. Aveirobus, the ferry and its piers were confirmed by the Câmara on 22 December 2026. BusWay was not: the question is still open.
- **When BusWay answers**: if all its buses are accessible, set `wheelchair` to `yes` with the new source and date, and build. If only some are, the file and the planner need a value per line or per trip first. The texts `access.*`, `plan.wheel.note` and `plan.none.wheel` name the operators, so change them in all six languages as well.
- **The switch "Wheelchair accessible"** in the trip search (stored key `wheel`) leaves out every operator that is not confirmed. It does not check walking routes or stops, and says so.

## Fix stop and building positions

Of the 549 Aveirobus stops, 539 are on the official position from the export. One of those (Av. 5 de Outubro A) is in the export under an older name and is flagged "to confirm". Eight stops that only Line 12 uses come from OpenStreetMap by name, and two are placed by an approximation rule (Av. 5 de Outubro B and Escola EB23 de Aradas). On the campus, 10 places have an approximate position and 1 has none. The site draws the flagged ones with a dashed outline and says so on their pages.

To fix them:

1. Open `tools/place-stops.html` on the published site (or locally). It lists everything that needs a position or a check. It works on a phone, so it can be used standing at the stop.
2. Pick an item. Then do one of three things: tap the map where the stop pole or the building entrance is; press **Use my location** when you are standing there; or press **Position is right: confirm it**.
3. Press **Download positions**. It saves a file called `manual_positions.json`. Save it as `data/source/manual_positions.json` and run `python3 scripts/build.py`. A position set by hand wins over every other source.

The 681 stops that only BusWay uses are not in the tool: their positions are BusWay's own and are replaced by each import.

**Load positions** reads a file you downloaded earlier, so you can continue where you stopped. The tool stores nothing in the browser and sends nothing anywhere; "Use my location" reads the phone's position only when pressed.

### Routes traced on OpenStreetMap

Line 12, the city-centre part of Line 11 and the detour of Line 10 to Escola EB23 de Aradas are not in the export, so their route is traced on the OpenStreetMap road network. Tracing needs the two OpenStreetMap files of the project kit, which are not in the repository because they are large.

- After a stop of Line 11 has moved, trace its path again through the positions the site uses: `python3 scripts/place_stops.py --stops osm_stops_routes.geojson --streets osm_buildings_places_streets.geojson --paths-only 11`, then `python3 scripts/build.py`.
- Without `--paths-only` the script does its full job: it looks every stop up in OpenStreetMap again, recomputes the fallback positions and traces every line (about five minutes). An entry of `data/source/stop_positions.json` marked `"keep": true` is left alone, and Line 11 is traced through the positions the site uses again at the end. Run it after stops were added to or removed from a line file, so the fallback stays in step.
- Line 12 is deliberately **not** traced through the official Gândara stops: see the note on Line 12 in section 4.5 of `data/REPORT.md`.

## Live buses (GTFS-Realtime)

Since version 0.3.0 the site shows where the buses are and how late they are running. All of it is in `js/realtime.js`; the addresses are in `js/config.js` (`REALTIME`).

- Each visitor's browser reads the feed straight from the operator's data service (Optibus). There is no server of ours in between, and nothing is stored. The requests are made only while the page is open and visible: positions and delays about every 20 seconds, on every page since version 0.12.0.
- The feed is in the protocol-buffer format. `js/realtime.js` has a small reader for the few fields the site uses, so no library is loaded.
- Lines are matched by the operator's route names: `L01` to `L11` are lines 1 to 11, `L15 A` is Azul and `L15 B` is Verde. Line 12 and the ferry were not in the feed on 16 December 2026.
- Stops are matched by the operator's stop code, which every stop taken from the operator's export carries in `data/network.json` (field `c`).
- A delay is shown beside a departure only when exactly one trip in the feed has the same line, the same date and the same first departure time, calls at that stop, and (when the feed says where it starts) starts at the same stop. Otherwise nothing is shown, and the timetable time stands as before. The planner plans by the timetable and shows the delays beside it; it also lists late buses that can still be caught (up to 30 minutes back) and warns when a change no longer works out.
- Pages show delays through `liveSlots()` in `js/ui.js`: small places that are filled in at every reading of the feed without drawing the page again.
- A bus position older than 3 minutes is not drawn. A feed older than 15 minutes, or one that cannot be read, is treated as not available.
- The trip planner, the line timetables and everything offline work without the feed.
- Terms: the addresses were given to this project for the site. Whether there is a limit on how often they may be read, and whether the `uid` in them is meant to be public, has not been confirmed in writing; ask the Câmara. To stop using the feed, set `REALTIME` to `null`.

## The visitor's position

`js/position.js` follows the phone with the browser's `watchPosition`, from the moment the visitor asks for a position until "Stop following me", a reload or the page is closed. It pauses in the background. The get-off alert has its own watch in `js/views/ride.js`. Nothing is stored or sent.

## Other names for places (search)

Since version 0.4.0 a place can be found by more than its Portuguese and English names. Both lists are in `data/source/places.json`, on the place itself:

- `names`: what the place is called in Spanish, Italian, French and German. These are shown on the page and searched. Only the four key places have them; campus buildings keep their Portuguese and English names.
- `aka`: other words people type, in any language ("train station", "Bahnhof", "DETI"). They are searched and never shown.

To add a word, add it to the place's `aka` list and run `python3 scripts/build.py`. Stop names are not translated: a stop is found by its Portuguese name, and on the Stops page also through a key place next to it. A BusWay stop can be given the name of its place as well (see "BusWay", places people look for).

The short forms of departments and schools (DETI, DEMaC, DEGEIT and so on) are the ones the University of Aveiro uses for itself. DETI, DeCA, DMat, ESSUA, ESTGA, ESAN and ISCA-UA were checked against university documents on 17 December 2026; the others were entered from the university's usual abbreviations and are worth a look by someone on campus.

All three search boxes use the same rule (`matchScore` in `js/store.js`): the whole name first, then names that start with what was typed, then every typed word starting a word of the name. "Aveiro" and small words such as "de" or "the" are ignored when something else was typed. Since version 0.7.0 a whole word also finds the short form stop names use: "São Jacinto" finds "S. Jacinto", "Rua" finds "R.", "Avenida" finds "Av." (the list is `SHORT`, next to `matchScore`).

## Fare zones on the map

Since version 0.6.0 every stop on the map has the colour of its fare zone, with a key in a corner of the map. The colours are at the top of `js/mapview.js` (`ZONE_FILL`).

- **A stop's zone** is the one printed on the stop diagram of its line timetable: the `zone` of each stop in `data/source/lines/*.json` (Z1, Z2, or ZF for the ferry). The stop page and the line timetables show it too.
- **Where the official sources disagree.** `data/source/zones.json` records, for every place where a line passes from one zone to the other, what the official network map (1st edition, October 2026) shows there. On Line 3 the map draws R. Fontainhas / Serviços Urbanos CMA and R. Vale do Covo in Zone 2 while the Line 3 timetable (June 2025) prints Zone 1. Version 0.6.0 showed them as "Zone 1 or 2". Since version 0.7.0 they are **Zone 2**: the owner sent the map again on 19 December 2026 and decided that it settles the question. They are listed under `corrected`: the transcription of the timetable stays as printed, the build puts Zone 2 in the site data and in GTFS (`zone_id`) with the printed zone beside it (`zone_timetable`), and the stop page and the Line 3 legend say which document says what. `unclear` is the list for a future case where nothing has been decided: such a stop shows as "Zone 1 or 2" and is drawn grey.
- **BusWay has no zones.** Stops that only BusWay uses have no zone, are drawn pale grey, and take no part in the dotted line.
- **The dotted line** between Zone 1 and Zone 2 is drawn by this site, not by Aveirobus, which publishes no map of the zones with real coordinates. It runs halfway between the nearest Zone 1 stop and the nearest Zone 2 stop (`scripts/lib_zones.py`), so every stop is on its own side, and only where both zones have a stop within 1.2 km. Stops whose zone is not clear are left out of it. The key on the map calls it approximate and the About page explains it. The build works it out again from the stops each time.
- **Checks.** Check 14 of `scripts/validate.py` fails when a line changes zone at a place not listed in `zones.json` (look it up on the network map and add it), when the line in `data/network.json` is not the one the stops give, or when the line does not pass between a Zone 1 stop and a Zone 2 stop less than 1 km apart. Section 4.7 of `data/REPORT.md` lists the comparison with the network map.
- **Zoomed out** (below zoom 16), the two sides of a stop (A and B) are drawn as one dot; zoomed in, one dot per side.

## Languages

The site has six languages, in the order of the menu: English, Portuguese, Spanish, Italian, French and German.

- English and Portuguese texts are in `js/i18n.js`. Each other language is one file in `js/lang/` with the same keys. A text missing in a language is shown in English.
- A new text needs a line in `js/i18n.js` (English and Portuguese) and in each file of `js/lang/`.
- To add a language: copy a file in `js/lang/`, translate it, then add it to the imports and to `LANGS` at the top of `js/i18n.js`, to the preload lines in `index.html` and to the file list in `sw.js`.
- Day types, timetable footnotes and public holidays come from the data in Portuguese and English. The other languages have them in their own file (keys starting with `g.`, `n.` and `hol.`).
- BusWay's season footnotes (`bw.s.*`) and the labels of the fare products (`fare.*`) are ordinary texts in all six languages: the site puts a footnote together from the season and, where a trip runs on some weekdays only, the weekday names of the language. Check 13 of the build names any text the data needs and a language lacks.
- Stop names and line names are never translated, BusWay's included. Fare products keep their official Portuguese name under the translated label. Campus buildings have a Portuguese and an English name only.
- The translations were written without a native speaker. Anyone who spots odd wording can correct the file for their language.

## Days changed by a notice (Christmas, New Year, strikes)

When Aveirobus announces a day with a different service, add it to `special_days` in `data/source/calendar.json` and run `python3 scripts/build.py`. A notice has rules, each for one or more dates:

- `no_service`: kinds of line that do not run at all (`"bus"`, `"ferry"`).
- `only_between`: on the named lines, only departures between two times run.
- `last_departures`: for each line and direction, the stop and time of the last trip as the notice prints it. Trips of that line and direction that start later do not run. The build reports a problem if a time matches no trip or more than one, or if a line that runs that day is not named.

The cancelled trips stay in the line timetables. In the GTFS files they move to a service without those days (`WD_S1` and so on), so the trip planner and the stop pages leave them out on those days only. Section 5.1 of `data/REPORT.md` lists every trip concerned. Add an alert as well (next section), with `general` and `dates`, so that people are told why.

## Edit alerts

`data/alerts.json` needs no script: edit it and publish it. Each alert has:

- `from` and `until`: dates as `YYYY-MM-DD`. Use `null` for `until` when no end date is known. Outside these dates the alert hides itself.
- `lines`: the line ids, as in the address bar (`"11"`, `"azul"`).
- `general`: `true` for an alert about the whole network. It shows on the list of lines and on every line page while it is active. With `dates` (a list of days) it also shows on trip plans and stop pages, but only for those days.
- `stops`: official stop names, exactly as on the stop pages, with the A or B.
- `stops_not_served`: for each line, the stops it skips while the alert lasts. The planner and stop pages then stop offering that line at those stops.
- `title` and `text` in `en` and `pt` at least; `es`, `it`, `fr` and `de` are optional and fall back to English. An optional `source` link.

The alert appears as a yellow banner on those line and stop pages, as one line on the list of lines, and on trip plans that use those lines. The Line 11 detour (Aveirobus notice of 2 December 2026, ended: `until` is 17 December 2026, so it no longer shows) and the Christmas and New Year service (notice of 3 December 2026) are in the file. An alert that has ended can stay in the file as a record; give it an `until` date instead of deleting it.

## Each summer: the calendar

`data/source/calendar.json` holds the dates that decide which timetable applies on which day: the feed window, public holidays, school terms and the Sunday-evening season of Line 11. The data currently covers **1 December 2026 to 31 August 2027**; outside that window the site says it has no data. Each summer, add the next school year and holidays, move `feed_end`, and run `python3 scripts/build.py`. The script checks the holiday list against the dates it computes itself (13 national holidays plus 12 May).

## How the data was made

- **Timetables.**
  - *Text PDFs* (Line 11, Azul, Verde, ferry) were read from their text layer and compared with a rendering of the page. `scripts/validate.py --pdf-dir` reads them again independently, day-type headings included.
  - *Image PDFs* (Lines 1 to 8, 10, 12) were rendered at their native 300 to 430 dpi. Every time was read by two unrelated methods: Tesseract OCR on each row, and a reader that learns the digit shapes from the page itself. Across 5,408 cells they disagreed on one time (Line 10: 20:51, which the OCR read as 20:54) and on ten dashes that the OCR read as stray characters; each was settled by looking at the image. Then every table was laid out with the reading printed under each cell and compared with the image by eye, cell by cell, and every stop diagram was compared label by label. No cell is marked uncertain.
  - *Checked against the export.* On the 375 trips that exist in both, 4,792 printed times were compared with the operator's export: 4,742 are the same minute. The other 50 were read again in the PDF images; the site shows what is printed, and keeps it.
- **Stop names.** Spelled as in `official_stop_names.txt`. Where the PDF abbreviates ("T. Rodoviário", "R. João G. Neto") or the OCR slipped ("Fomo" for "Forno"), the official spelling is used and the difference is listed in `data/REPORT.md`.
- **Which stop of a pair.** Where the export names a different stop of a pair (A, B or no letter) from the one the PDF diagram prints, the site follows the export, because the export assigns stops trip by trip from the operator's own system. Seven places; listed in section 6.2 of the report.
- **One name, two stops.** Patela A and Patela B are each two different stops, about 550 m apart: one pair on Line 6 and one on Line 7. The site shows them as "Patela A (Linha 6)" and "Patela A (Linha 7)".
- **Stops with no printed time.** They stay in the stop sequence. Their time comes from the export when the trip exists there and the printed times around it agree; otherwise it is interpolated between the printed times before and after, in proportion to distance along the route, and rounded down. Both kinds are marked `timepoint=0` in GTFS and shown with **≈**.
- **A dash in a timetable row** means that trip does not call at that stop. No time is estimated for it.
- **End-of-line loops.** On Lines 2, 6, 8 and 10 the PDF prints the loop at the end of the line twice: at the end of the outward table and at the start of the return table. Both trips are kept as printed and linked (`continues_as`, `block_id`), and a stop page lists that bus once.
- **Zones** are read from the Z1/Z2 markers on each stop diagram (ZF for the ferry), and the places where a line changes zone were compared with the official network map (see "Fare zones on the map").
- **Stop positions.** The official position from the export, by stop code. For the stops the export does not have: names are normalised (accents, R./Rua, Av./Avenida, Qtª/Quinta …) and matched to OpenStreetMap stop points; the A/B letter is never taken from OpenStreetMap.
- **Route lines.** Cut from the export's route shape between each pair of consecutive stops. Line 11 is in the export on an earlier route, so only the stretches whose two stops directly follow each other in the export too (the university part) are taken from it. Everything else is traced on OpenStreetMap.
- **Campus.** All 55 entries of the campus map legend. 41 sit on the OpenStreetMap building with the same number, letter or name; the others are placed from the campus drawing, fitted to those 41 (median error 10 m), and flagged. ESTGA, ESAN and ECOMARE are outside Aveiro and have no position.
- **Day types.** As printed: "Dias úteis", "Dias úteis (exceto agosto)", "Fim-de-semana e feriados", "Domingos ou 2.ª feira se feriado". Holidays are Portugal's 13 mandatory national holidays plus Aveiro's municipal holiday (12 May). See section 5 of `data/REPORT.md`.
- **Walking time** = straight-line distance × 1.3 ÷ 80 m per minute, rounded up, always shown with "~".

## Decisions made while building

Timetable data:

- **Empty columns.** Seven tables end their weekday block with one or two columns of dashes only. They hold no trips and are left out.
- **Line 4, the Eixo loop.** The PDF says services that start or end at R. Direita do Carregal skip the stops between R. do Forno and R. José Estevão. Applied as printed. The second "Igreja de Eixo A" of the diagram is also left out of those trips; the PDF does not say, see the report.
- **Line 6, Granja.** Three trips with a dash at Granja - Bica take 2 minutes where the loop takes 7, so the loop stops are left out of them. The export confirms it and shows those trips calling at Largo da Feira B, which was added for them.
- **Line 10, Quintãs.** Two timetable rows are missing from the stop diagrams ("Igreja Quintãs B" one way, "Escola EB23 de Aradas" the other). They are served only by the trips that print a time for them. The trips that start at Igreja Quintãs B also call at three more stops the diagram does not show; they come from the export.
- **Line 12, Gândara.** Not settled: the official stops of that name are the ones Line 8 uses, and Line 12 may have its own pair nearby. See section 4.5 of the report.
- **Odd printed times kept as printed.** Line 2 (15:39 then 15:52), Line 6 (08:52 then 09:05) and Line 10 (20:33 then 20:50) show a jump that looks like a misprint. They are not changed. Line 3 has 43 printed times that differ from the export by one or two minutes; they are kept as printed too.
- **Lines 5 and 7.** The dots under some columns ("these departures connect with line 7 / 5") are shown as ● in the column header.
- **Validity dates** are shown exactly as printed, including Lines 2, 6 and 8 ("1.ª edição de fevereiro de 2026. Em vigor a partir de 1 de junho de 2025") and the ferry ("março de 2025 … 1 de maio de 2024").
- **School calendar.** "Escolar" trips run on the 2026/27 school-term days in `calendar.json` (11 September to 15 December, 4 January to 19 March without Carnival, 5 April to 11 June). "Até 30 de junho" trips run on weekdays from 11 September to 30 June, school breaks included. Still to be checked against how Aveirobus actually runs them: the export has no school days.
- **"Domingos ou 2.ª feira se feriado"** (Line 11) is read as: Sunday evenings in the season, moved to Monday when that Monday is a public holiday.

Website:

- **Trip planner.** Since version 0.5.0: one list, in the order the buses leave, eight trips at a time ("Later trips" shows the next ones). Every bus is offered, also one that is slower than another bus or than walking. Three things are left out because they add nothing: the same bus listed twice (a terminal loop is printed in both tables); a trip with a change when a direct bus leaves no earlier and arrives no later; and, of several first buses that all catch the same last bus, every one but the latest. The trip that arrives first has the "Arrives first" tag (on a tie, the direct bus, then the one that leaves later). Walking all the way is offered up to 2.5 km in a straight line, as a small line under the buses. A change is allowed between stops up to a 300 m walk apart. A change with less than 5 minutes to spare (after the walk) is marked "tight" and shows the next connection after it. When the same bus can be caught at several stops, the one with the least walking is offered. The rule for what is listed is in `plan()` in `js/planner.js`.
- **Changes between buses.** Since version 0.6.0 a change is a step of its own in the trip: "Get off at …", then one of "Stay at this stop", "Cross the road to … (the other side, A or B, of the same stop)" or "Walk to …: ~N min, about M m", then the wait ("Wait about N min": the minutes to spare after the walk, or "No time to wait"), and for a tight change the next way on if the bus is missed. The trip list shows the walk between the two buses and says where to change. On the map, the stop where you get off and the stop where you board are ringed and named on hover or tap.
- **Around a chosen stop** the planner also looks at other stops within about 350 m, so it can still find a trip when your stop is closed by an alert. Around a place or your location it uses stops within 800 m (the nearest four if there are fewer).
- **Alerts and the planner.** A stop listed under `stops_not_served` is removed from that line's trips while the alert lasts, so the planner never tells you to board there.
- **Google Maps button.** Destination is the stop or place you chose; origin is left out for "My location" so Google starts from the phone's own position. The caption says "same stop" for a stop and "same place" for a place.
- **Dates and times** always use Aveiro local time (Europe/Lisbon), whatever the phone's time zone.
- **After midnight.** A printed time before 03:30 at the end of a table belongs to the previous service day.
- **Line colours** are this site's own and deliberately differ from the official map. All pass WCAG AA with white text.
- **Font.** Barlow (SIL Open Font License), stored in `vendor/fonts/`, with tabular figures for times.
- **Timetable rows** are 44 px tall on touch screens so every stop is a full-size tap target; on a mouse they are 30 px to keep the table dense. Long stop names wrap onto a second line.
- **Privacy.** No cookies, no analytics. `localStorage` holds only language, theme, favourite stops and the settings listed under "Settings and accessibility", always inside `try/catch`. Location is read only when "My location" or the map's location button is tapped, stays in the page's memory and never leaves the device. The age asked for the fares is not stored either. Nothing else about the user is kept: reloading the page forgets it.
- **Two operators.** Since version 0.7.0. Aveirobus is always listed first and BusWay below. The planner mixes them freely, and a change from one to the other says that another ticket is needed. Notices (`data/alerts.json`) are Aveirobus's: a general one shows on Aveirobus lines and stops only, and its title should start with "Aveirobus".
- **Stops and places** share one tab since version 0.7.0: one search box for both, and a switch between the two lists when nothing is typed. Old links to `#/places` open the places list.
- **Stops near me.** The button under the zoom buttons on the map (a ring with a plus) asks the phone for its position, marks it with the same ring, and lists the five nearest stops with walking times; dotted lines lead to the two closest. Nothing happens until it is pressed.
- **Favourites after the Patela split.** A favourite saved as "Patela" before version 0.1.0 no longer matches a stop and has to be saved again.
- **Map tiles** come from OpenStreetMap's standard tile server with attribution, loaded only as the map is moved. The offline cache (`sw.js`) never stores tiles. On phones the "© OpenStreetMap contributors" credit sits in the top-left corner of the map, because the panel covers the bottom.
- **Touch targets.** Everything tappable is at least 44 px in both directions on a touch screen, checked by script on every screen. Where a control looks smaller (the language switch, the panel grip), its touch area extends past its outline.
- **Accessibility check.** Before each release so far, every screen was run through axe-core (WCAG 2.1 A and AA rules) in both themes at phone and desktop size, with no failures.
- **Dark map.** The same tiles with a colour filter, so no second tile provider is needed. The filter is off for the satellite pictures.
- **Choosing the map.** Since version 0.11.0. `MAPS` and `baseLayer` in `js/mapview.js`. Streets is OpenStreetMap. Satellite is the 2025 aerial survey (25 cm, taken from a plane) by Direção-Geral do Território, open data under CC BY 4.0, read from its public WMS address. Cycling is CyclOSM, hosted by OpenStreetMap France for fair use; if the site ever has heavy traffic, ask them or remove it. A map is only contacted when it is chosen. If one does not answer at all, the site goes back to the streets and says so.
- **Two views of the same data.** Stop pages list departures by time or by line, and line pages show one bus stop by stop or the full timetable. Classic starts with the older view of each and New with the newer; a choice made on the page is remembered (`stopview`, `lineview`).
- **Routes traced on OpenStreetMap.** The street file in the kit has named streets only, so roundabouts and unnamed links are missing. Loose street ends within 75 m are joined so routes can be traced; a traced route can therefore cut a corner at a roundabout. A terminus that is not on that street network (the bus terminal) is joined to the route by a straight line.
- **Turning the map.** Two fingers on a phone; the two buttons at the top left of the map (turn 45° clockwise, and north up); Shift + mouse wheel on a computer. Leaflet cannot turn a map by itself, so this uses the leaflet-rotate plugin. Three things were added on top of it: the map only starts turning once the fingers have twisted 12°, so pinching to zoom does not tilt it; letting go within 10° of north straightens it; and the buttons turn it around the middle of the part of the map that is not under the panel. A line, a trip or a stop is framed correctly while the map is turned. Street names turn with the map, because the map tiles are pictures. Tilting and the phone's compass are switched off.
- **First screen.** Since version 0.6.0 it is the planner form and the map, nothing else. "Choose where you are leaving from and where you are going" appears only when Find trips is pressed with a field empty. The note "Scheduled times from the official timetables…" is under every list of trips and on the About page. The map opens on the campus, the centre and the station (the places list), not on the whole region. The Lines and Stops lists still show the whole network.
- **Credit and feedback.** On the About page: "Made by a master's student at the University of Aveiro" at the top (no name is shown), and "Found a mistake?" with the Google Form right after it. Until version 0.5.1 both were also on the first screen. The form opens in a new tab and no referrer is sent to it.
- **Very large windows.** The map is capped at 8000 × 4400 px. Page-capture robots use windows tens of thousands of pixels tall, and an uncapped map would ask the tile server for thousands of tiles at once.
- **Updates.** Once the offline copy (`sw.js`) is installed, the site re-checks every file with the server on each load, so nobody runs a mix of old and new files after an update. A tab that was already open when a release is published keeps its old code until it is reloaded.

## Credits and licences

The full terms are in `LICENSE`. In short:

- Code: MIT.
- Stop positions, route lines and times taken from the operator's GTFS export: shared with this project by the Câmara Municipal de Aveiro; no licence was stated, so ask the Câmara before reusing them.
- Data derived from OpenStreetMap (building positions, the remaining stop positions and traced routes): **© OpenStreetMap contributors**, under the **ODbL**. Anyone reusing them must keep the credit and the licence.
- Map: © OpenStreetMap contributors. Satellite pictures: © Direção-Geral do Território, 2025, CC BY 4.0. Cycling map: CyclOSM, hosted by OpenStreetMap France. Map library: Leaflet (BSD-2-Clause). Font: Barlow (OFL 1.1).
- Turning the map: leaflet-rotate 0.6.2, under the **GPL-3.0**, which is stricter than MIT. It is a separate, optional component: this site's own code stays MIT, but a copy of the site that includes the plugin has to follow the GPL for the plugin. To have a copy without it, delete `vendor/leaflet-rotate/` and its `<script>` line in `index.html`; the map then stays north-up and everything else works. See `vendor/leaflet-rotate/README.txt`.
- Timetable facts: transcribed from the PDFs published by Aveirobus. Campus building list: University of Aveiro campus map.
- BusWay lines, stops, times and route lines: from BusWay's public timetable data (GTFS), at the address the Câmara Municipal de Aveiro gave; no licence is stated in the file, so ask BusWay before reusing them. Fares: from the two operators' published fare tables.

## Not built yet

- Live data for Line 12 and the ferry (not in the feed).
- Line 12, the current Line 11 and school-day trips from official data. The export received so far does not have them.
- Accessibility of stops: no list of raised kerbs, benches or tactile paving exists. The Câmara knows which stops have a shelter; that list has been asked for.
- A simple one-step-at-a-time view, and a card to show the driver.
- Trips with two changes (for example a city bus, then BusWay line 36, then the ferry). The planner offers direct trips and trips with one change.
- Live positions for BusWay buses: the live feed is Aveirobus's.
- Street names that stay upright while the map is turned. That needs vector map tiles instead of pictures.
- Moving the site to `nilabhpandey.com/aveiro-by-bus` (it already works from any folder).

## Holiday notices

Both operators publish a notice before Christmas and New Year, and sometimes for other days. Two places need it:

- `data/source/calendar.json`: `special_days` for Aveirobus, `busway_special_days` for BusWay. The notes in the file explain the fields. The build stops, or check 12 or 15 fails, when a time in the notice matches no trip.
- `data/alerts.json`: a general notice with `dates`, and `"operator": "BUSWAY"` when it is BusWay's.

Look at <https://www.aveirobus.pt/> and <https://busway-cira.pt/avisos/> for both operators every time.

## The two interfaces

Since version 0.10.0. `setting.ui()` (`js/settings.js`, stored as `abb:ui`) is `classic` or `new`, and puts `data-ui="new"` on the page. `css/new.css` holds everything for New, scoped to that attribute; it is loaded before `app.css` so that the high-contrast and colour-blind settings win. `js/views/look.js` has the question of the first visit and the cards in Settings. The New search form and trip rows are the parts of `js/views/plan.js` that test `setting.ui()`.

- To make New the default: change the fallback `'classic'` in `setting.ui()`, in `askLook()` and in the small script at the top of `index.html`.
- To end the trial and keep Classic: remove `css/new.css`, `js/views/look.js` and the places that mention them.
- New is this site's own design, in the spirit of railway apps. It must not use another operator's logo, typeface or drawings.
