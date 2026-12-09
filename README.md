# Aveiro by Bus (unofficial)

A free, open-source, **unofficial** website that helps students use Aveirobus, the city buses and ferry of Aveiro, Portugal: a trip planner, line timetables, stop pages and the University of Aveiro campus buildings, over a map. English and Portuguese, light and dark.

It is not affiliated with Aveirobus, Transdev, the Câmara Municipal de Aveiro or the University of Aveiro. The official source is <https://www.aveirobus.pt/>.

It covers the 13 bus lines that have a timetable (1 to 8, 10, 11, 12, Azul, Verde) and the São Jacinto ferry. Every time and every stop comes from the official timetable PDFs. `data/REPORT.md` lists everything that was corrected, approximated or unclear.

## Publish it on GitHub Pages

The site is live at <https://pronilabh.github.io/aveiro-by-bus/>.

To publish a change, run these three commands in the folder (Command Prompt on Windows):

```
git add -A
git commit -m "Describe the change"
git push
```

GitHub Pages republishes by itself, usually within a minute or two. A browser may keep showing the old files for a few minutes; a hard reload (Ctrl+F5) shows the new ones at once.

To set it up from scratch in a new repository:

1. On GitHub, create a new, empty, public repository.
2. In the folder run `git init`, `git add -A`, `git commit -m "First version"`, `git branch -M main`, `git remote add origin https://github.com/YOUR-USERNAME/REPO-NAME.git`, `git push -u origin main`.
3. On GitHub: **Settings → Pages → Deploy from a branch →** branch `main`, folder `/ (root)` **→ Save**.
4. After a minute the site is at `https://YOUR-USERNAME.github.io/REPO-NAME/`.

Notes:

- Uploading in the browser (**Add file → Upload files**) also works, but GitHub takes at most 100 files per upload and the site has 101, so it needs two batches. Drag the *contents* of the folder, not the folder itself.
- The empty file `.nojekyll` tells GitHub not to process the files. Git includes it automatically. In a browser upload, create it with **Add file → Create new file**, name `.nojekyll`, leave it empty.
- Every address in the site is relative, so it also works from another folder, for example `nilabhpandey.com/aveiro-by-bus/`.

## Settings you may want to change

They are all in one small file, `js/config.js`:

| Setting | What it does |
|---|---|
| `FEEDBACK_URL` | The feedback form (a Google Form). Linked under the planner on the first screen and on the About page. Set it to `''` to hide both links. |
| `AUTHOR_URL` | Optional. Your own page. When set, the words "a master's student at the University of Aveiro" in the credit become a link to it. Empty by default: the credit is plain text and no name appears on any page. (The `LICENSE` file names the copyright holder of the code.) |
| `REPO_URL` | Optional. The GitHub repository. When set, the About page shows "Source code on GitHub". Empty by default: no GitHub link is shown. |

## Try it on your own computer

Browsers block a page opened straight from the disk from loading its data, so start a small local server in the unzipped folder:

```
python3 -m http.server 8000
```

Then open <http://localhost:8000/>.

## What is in the folder

| Path | What it is |
|---|---|
| `index.html`, `css/`, `js/` | The website. Plain HTML, CSS and JavaScript; nothing to build. |
| `js/config.js` | The feedback form address and two optional links (see above). |
| `vendor/` | Leaflet (the map library), the leaflet-rotate plugin (turning the map) and the Barlow font, all stored here so no other site is contacted except the map tiles. |
| `data/network.json`, `data/lines/*.json`, `data/places.json` | What the website loads. Generated; do not edit by hand. |
| `data/alerts.json` | Service alerts. **You edit this one by hand** (see below). |
| `data/gtfs/` | GTFS-style files generated from the transcriptions: `agency`, `routes`, `stops`, `trips`, `stop_times`, `calendar`, `calendar_dates`, `shapes`, `feed_info`, plus `calendar_attributes` (which day type and footnote each service is). The operator has its own `agency_id`, so another operator can be added. |
| `data/source/lines/` | One transcription per timetable PDF. The source of every time on the site. |
| `data/source/` (other files) | `calendar.json`, the official stop list, `places.json`, stop positions and route paths, the placement log, and `ocr_readings.json` (the two machine readings of every cell of the image timetables). |
| `data/REPORT.md` | Every name correction, uncertain cell, approximate stop and mismatch. |
| `scripts/` | Python scripts (standard library only) that turn `data/source/` into `data/gtfs/` and the website JSON, and check the result. |
| `tools/place-stops.html` | Map page for confirming or fixing stop and building positions. |
| `sw.js`, `manifest.webmanifest`, `icons/` | Lets phones install the site as an app and open it offline. |

## Fix stop and building positions

Of the 548 stops, 427 were found in OpenStreetMap by name. The rest are flagged: 45 sit on an OpenStreetMap stop point that has no matching name ("to confirm"), 74 were placed by an approximation rule, and 2 have no position (R. Direita do Carregal A and B). On the campus, 10 places have an approximate position and 1 has none. The site draws these with a dashed outline and says so on their pages.

To fix them:

1. Open `tools/place-stops.html` on the published site (or locally). It lists everything that needs a position or a check. It works on a phone, so it can be used standing at the stop.
2. Pick an item. Then do one of three things: tap the map where the stop pole or the building entrance is; press **Use my location** when you are standing there; or press **Position is right: confirm it**.
3. Press **Download positions**. It saves a file called `manual_positions.json`. Send me the file, or merge it yourself:
   - save it as `data/source/manual_positions.json`;
   - run `python3 scripts/place_stops.py --stops osm_stops_routes.geojson --streets osm_buildings_places_streets.geojson` (the two OpenStreetMap files are in the project kit; this step redraws the routes through the new positions and takes about five minutes);
   - run `python3 scripts/build.py`.

   Without the kit files, skip the middle step: `build.py` alone already uses the positions you set, only the drawn route is not refitted.

**Load positions** reads a file you downloaded earlier, so you can continue where you stopped. The tool stores nothing in the browser and sends nothing anywhere; "Use my location" reads the phone's position only when pressed.

## Update a timetable

1. Open the line's file in `data/source/lines/`, for example `11.json`.
2. Each table has `rows`: a stop name and its times, in the same order as the columns of the PDF. Change the times. `-` means the bus does not call there. Keep the number of times in every row equal to `columns`.
   - A lower-case letter straight after a time is a footnote: `e` school days, `j` until 30 June, `q` school Wednesdays and Fridays, `t` school Mondays, Tuesdays and Thursdays. Example: `07:45j`.
   - A `?` after a time marks it as uncertain; the site then shows the `?`.
3. If the edition changed, update `pdf.validity_text`, `pdf.edition` and `pdf.valid_from`.
4. If stops were added or removed, edit the `stops` list of that direction (full stop order, official spellings, zone).
5. Run `python3 scripts/build.py`. It rebuilds `data/gtfs/`, the website JSON and `data/REPORT.md`, then runs the checks. Fix anything it reports under ERRORS. Add `--pdf-dir FOLDER` to also re-read the text PDFs and compare them with the transcriptions.
6. Upload the changed files in `data/` to GitHub.

Less common fields in a line file:

- `"timed_only": true` on a stop: the stop is served only by trips that print a time for it (Line 10 has two).
- `not_served` on a direction: stops that some trips skip. `when_trip_serves` / `when_trip_lacks` name the stop that tells those trips apart; `"Name#2"` means the second time that name appears in the direction.
- `column_marks` on a table: columns the PDF marks as connecting with another line (the dots on Lines 5 and 7).

New or moved stops need a position: use the tool above.

## Edit alerts

`data/alerts.json` needs no script: edit it and upload it. Each alert has:

- `from` and `until`: dates as `YYYY-MM-DD`. Use `null` for `until` when no end date is known. Outside these dates the alert hides itself.
- `lines`: the line ids, as in the address bar (`"11"`, `"azul"`).
- `stops`: official stop names, exactly as on the stop pages, with the A or B.
- `stops_not_served`: for each line, the stops it skips while the alert lasts. The planner and stop pages then stop offering that line at those stops.
- `title` and `text` in both `en` and `pt`, and an optional `source` link.

The alert appears as a yellow banner on those line and stop pages, as one line on the list of lines, and on trip plans that use those lines. The Line 11 detour (Aveirobus notice of 2 December 2026) is in the file.

## Each summer: the calendar

`data/source/calendar.json` holds the dates that decide which timetable applies on which day: the feed window, public holidays, school terms and the Sunday-evening season of Line 11. The data currently covers **1 December 2026 to 31 August 2027**; outside that window the site says it has no data. Each summer, add the next school year and holidays, move `feed_end`, and run `python3 scripts/build.py`. The script checks the holiday list against the dates it computes itself (13 national holidays plus 12 May).

## How the data was made

- **Timetables.** The PDFs decide which lines exist, the stop order, the times, the day types and the validity dates.
  - *Text PDFs* (Line 11, Azul, Verde, ferry) were read from their text layer and compared with a rendering of the page. `scripts/validate.py --pdf-dir` reads them again independently, day-type headings included.
  - *Image PDFs* (Lines 1 to 8, 10, 12) were rendered at their native 300 to 430 dpi. Every time was read by two unrelated methods: Tesseract OCR on each row, and a reader that learns the digit shapes from the page itself. Across 5,408 cells they disagreed on one time (Line 10: 20:51, which the OCR read as 20:54) and on ten dashes that the OCR read as stray characters; each was settled by looking at the image. Then every table was laid out with the reading printed under each cell and compared with the image by eye, cell by cell, and every stop diagram was compared label by label. No cell is marked uncertain.
- **Stop names.** Spelled as in `official_stop_names.txt`. Where the PDF abbreviates ("T. Rodoviário", "R. João G. Neto") or the OCR slipped ("Fomo" for "Forno"), the official spelling is used and the difference is listed in `data/REPORT.md`.
- **Stops with no printed time.** They stay in the stop sequence. Their times are interpolated between the printed times before and after, in proportion to distance along the route, rounded down, marked `timepoint=0` in GTFS and shown with **≈**.
- **A dash in a timetable row** means that trip does not call at that stop. No time is estimated for it.
- **Zones** are read from the Z1/Z2 markers on each stop diagram (ZF for the ferry).
- **Stop positions.** Names are normalised (accents, R./Rua, Av./Avenida, Qtª/Quinta …) and matched to OpenStreetMap stop points. The A/B letter is never taken from OpenStreetMap: each direction's path is traced on the road network and the stop on the right-hand side of travel gets that direction's letter. Stops not found by name are handled as described under "Fix stop and building positions".
- **Campus.** All 55 entries of the campus map legend. 41 sit on the OpenStreetMap building with the same number, letter or name; the others are placed from the campus drawing, fitted to those 41 (median error 10 m), and flagged. ESTGA, ESAN and ECOMARE are outside Aveiro and have no position.
- **Day types.** As printed: "Dias úteis", "Dias úteis (exceto agosto)", "Fim-de-semana e feriados", "Domingos ou 2.ª feira se feriado". Holidays are Portugal's 13 mandatory national holidays plus Aveiro's municipal holiday (12 May). See section 5 of `data/REPORT.md`.
- **Walking time** = straight-line distance × 1.3 ÷ 80 m per minute, rounded up, always shown with "~".

## Decisions made while building

Timetable data:

- **Empty columns.** Seven tables end their weekday block with one or two columns of dashes only. They hold no trips and are left out.
- **Line 4, the Eixo loop.** The PDF says services that start or end at R. Direita do Carregal skip the stops between R. do Forno and R. José Estevão. Applied as printed. The second "Igreja de Eixo A" of the diagram is also left out of those trips; the PDF does not say, see the report.
- **Line 6, Granja.** Three trips with a dash at Granja - Bica take 2 minutes where the loop takes 7, so the loop stops are left out of them. A deduction from the times, see the report.
- **Line 10, Quintãs.** Two timetable rows are missing from the stop diagrams ("Igreja Quintãs B" one way, "Escola EB23 de Aradas" the other). They are served only by the trips that print a time for them. See the report for the stops skipped by the trips that continue to Verba.
- **Odd printed times kept as printed.** Line 2 (15:39 then 15:52), Line 6 (08:52 then 09:05) and Line 10 (20:33 then 20:50) show a jump that looks like a misprint. They are not changed.
- **Lines 5 and 7.** The dots under some columns ("these departures connect with line 7 / 5") are shown as ● in the column header.
- **Validity dates** are shown exactly as printed, including Lines 2, 6 and 8 ("1.ª edição de fevereiro de 2026. Em vigor a partir de 1 de junho de 2025") and the ferry ("março de 2025 … 1 de maio de 2024").
- **School calendar.** "Escolar" trips run on the 2026/27 school-term days in `calendar.json` (11 September to 15 December, 4 January to 19 March without Carnival, 5 April to 11 June). "Até 30 de junho" trips run on weekdays from 11 September to 30 June, school breaks included. Please check these against how Aveirobus actually runs them.
- **"Domingos ou 2.ª feira se feriado"** (Line 11) is read as: Sunday evenings in the season, moved to Monday when that Monday is a public holiday.
- **A one-day notice** about Line 10 on 5 December 2026 (Botafogo closed) is not in `alerts.json`, because it has already passed.

Website:

- **Trip planner.** Direct trips first, then trips with one change. A change is allowed between stops up to a 300 m walk apart. A change with less than 5 minutes to spare (after the walk) is marked "tight" and shows the next connection after it. Options that leave earlier and arrive later than another option are dropped. When the same bus can be caught at several stops, the one with the least walking is offered. With three or more direct trips, a trip with a change is listed only if it leaves in the same stretch of time. A "walk all the way" option appears under 2.5 km.
- **Around a chosen stop** the planner also looks at other stops within about 350 m, so it can still find a trip when your stop is closed by an alert. Around a place or your location it uses stops within 800 m (the nearest four if there are fewer).
- **Alerts and the planner.** A stop listed under `stops_not_served` is removed from that line's trips while the alert lasts, so the planner never tells you to board there.
- **Stops without a position** (two, on Line 4) keep their timetable and stop page but are not on the map and cannot be reached on foot by the planner until they are placed.
- **Google Maps button.** Destination is the stop or place you chose; origin is left out for "My location" so Google starts from the phone's own position. The caption says "same stop" for a stop and "same place" for a place.
- **Dates and times** always use Aveiro local time (Europe/Lisbon), whatever the phone's time zone.
- **After midnight.** A printed time before 03:30 at the end of a table belongs to the previous service day.
- **Line colours** are this site's own and deliberately differ from the official map. All pass WCAG AA with white text.
- **Font.** Barlow (SIL Open Font License), stored in `vendor/fonts/`, with tabular figures for times.
- **Timetable rows** are 44 px tall on touch screens so every stop is a full-size tap target; on a mouse they are 30 px to keep the table dense. Long stop names wrap onto a second line.
- **Privacy.** No cookies, no analytics. `localStorage` holds only language, theme and favourite stops, always inside `try/catch`. Location is read only when "My location" is tapped and never leaves the device.
- **Map tiles** come from OpenStreetMap's standard tile server with attribution, loaded only as the map is moved. The offline cache (`sw.js`) never stores tiles. On phones the "© OpenStreetMap contributors" credit sits in the top-left corner of the map, because the panel covers the bottom.
- **Touch targets.** Everything tappable is at least 44 px in both directions on a touch screen, checked by script on every screen. Where a control looks smaller (the language switch, the panel grip), its touch area extends past its outline.
- **Accessibility check.** Every screen was run through axe-core (WCAG 2.1 A and AA rules) in both themes at phone and desktop size, with no failures.
- **Dark map.** The same tiles with a colour filter, so no second tile provider is needed.
- **Route drawing.** The street file in the kit has named streets only, so roundabouts and unnamed links are missing. Loose street ends within 75 m are joined so routes can be traced; a drawn route can therefore cut a corner at a roundabout.
- **Turning the map.** Two fingers on a phone; the two buttons at the top left of the map (turn 45° clockwise, and north up); Shift + mouse wheel on a computer. Leaflet cannot turn a map by itself, so this uses the leaflet-rotate plugin. Three things were added on top of it: the map only starts turning once the fingers have twisted 12°, so pinching to zoom does not tilt it; letting go within 10° of north straightens it; and the buttons turn it around the middle of the part of the map that is not under the panel. A line, a trip or a stop is framed correctly while the map is turned. Street names turn with the map, because the map tiles are pictures. Tilting and the phone's compass are switched off.
- **First screen.** The map opens on the campus, the centre and the station (the places list), not on the whole region. The Lines and Stops lists still show the whole network.
- **Credit and feedback.** Under the planner on the first screen: "Made by a master's student at the University of Aveiro" and a "Give feedback" button for the Google Form. No name is shown. The About page links the same form under "Found a mistake?". The form opens in a new tab and no referrer is sent to it.
- **Very large windows.** The map is capped at 8000 × 4400 px. Page-capture robots use windows tens of thousands of pixels tall, and an uncapped map would ask the tile server for thousands of tiles at once.
- **Updates.** Once the offline copy (`sw.js`) is installed, the site re-checks every file with the server on each load, so nobody runs a mix of old and new files after an update.

## Name ideas

Working title: **Aveiro by Bus (unofficial)**. Three short alternatives that do not use "Aveirobus":

1. **Próxima** ("next": next bus, next stop)
2. **Paragem** ("stop")
3. **Em Linha** ("on the line")

## Credits and licences

- Code: MIT (see `LICENSE`).
- Stop coordinates, building coordinates and route shapes: derived from OpenStreetMap, **© OpenStreetMap contributors**, published under the **ODbL**. Anyone reusing them must keep the credit and the licence.
- Map: © OpenStreetMap contributors. Map library: Leaflet (BSD-2-Clause). Font: Barlow (OFL 1.1).
- Turning the map: leaflet-rotate 0.6.2, under the **GPL-3.0**, which is stricter than MIT. It is a separate, optional component: this site's own code stays MIT, but a copy of the site that includes the plugin has to follow the GPL for the plugin. To have a copy without it, delete `vendor/leaflet-rotate/` and its `<script>` line in `index.html`; the map then stays north-up and everything else works. See `vendor/leaflet-rotate/README.txt`.
- Timetable facts: transcribed from the PDFs published by Aveirobus. Campus building list: University of Aveiro campus map.

## Not built yet

- Live bus positions. They need GTFS-Realtime data, which has to be requested from the Câmara Municipal de Aveiro as the transport authority.
- BusWay lines. The operator is kept separate in the data (`agency_id`), so they can be added.
- Street names that stay upright while the map is turned. That needs vector map tiles instead of pictures.
- Moving the site to `nilabhpandey.com/aveiro-by-bus` (it already works from any folder).
