# Aveiro by Bus (unofficial)

A free, open-source website that helps students in Aveiro, Portugal, get around by bus: the Aveirobus city buses and ferry, and the BusWay regional buses.

## Patch notes — v0.12.0 (30 December 2026)

- Live delays are now shown everywhere, not only on stop pages: in the trip list and its steps, on line pages (stop by stop and in the full timetable), in the list of lines, on the buses on the map and in the get-off alert.
- Trip search also lists buses that should have left already but are late enough to catch, and warns when the delays of the moment break a change.
- Line pages list the buses on the road now, with their next stop and delay. Press one to follow it stop by stop.
- Your position on the map now moves with you, and so does the list of stops near you. "Stop following me" ends it. It still never leaves your device.
- As before, delays are Aveirobus only and appear only when the live data names the bus with certainty. BusWay, Line 12 and the ferry have no live data.

## About

[Aveiro by Bus](https://pronilabh.github.io/aveiro-by-bus/) is a trip planner, line timetables, fares, stop pages and a map of the University of Aveiro campus for the buses of Aveiro: Aveirobus (city buses and ferry) and the BusWay regional lines that serve the city. It is made for students, above all those who are new to the city, and works on a phone in English, Portuguese, Spanish, Italian, French and German. It is **unofficial**: it is not affiliated with Aveirobus, BusWay, Transdev, the Câmara Municipal de Aveiro or the University of Aveiro, and the official sources are always <https://www.aveirobus.pt/> and <https://busway-cira.pt/>. Every line, stop, time and price on it comes from the operators' own timetables, data and fare tables.

## How it works

- The official Aveirobus timetable PDFs (13 bus lines and the ferry) are transcribed into data files, with each stop's fare zone, and every time is checked against the PDF. The 12 BusWay lines come unchanged from BusWay's public GTFS data; fares are copied from the two operators' fare tables.
- Python scripts turn those files into GTFS and into the small JSON files the site loads. The browser draws the map, the timetables and the trip planner: no server, no accounts, no tracking.
- Stop positions and route lines come from the operators' GTFS data (Aveirobus's was shared by the Câmara Municipal de Aveiro). OpenStreetMap (© OpenStreetMap contributors) provides the map, the campus buildings and the few stops and routes that data does not cover.
- Live bus positions and delays come from the Aveirobus real-time feed (GTFS-Realtime), which the browser reads directly. They are shown next to the timetable and never replace it.
- The get-off alert compares the phone's position with the route of the planned bus, on the phone itself. Nothing is sent anywhere.
- Corrections and open questions are listed in `data/REPORT.md`. Maintenance notes are in `MAINTAINING.md`, licences in `LICENSE`.

## Tech stack

- HTML, CSS and JavaScript (ES modules): no framework, no build step
- Leaflet 1.9.4 with OpenStreetMap tiles, aerial photographs by Direção-Geral do Território (CC BY 4.0) and the CyclOSM cycling map, and leaflet-rotate 0.6.2 for turning the map
- GTFS-Realtime (protocol buffers), decoded in the browser by a small reader written for the site
- Python 3, standard library only, for the data: timetable PDFs and BusWay GTFS → GTFS → JSON
- Service worker and web app manifest: works offline and can be installed on a phone
- Barlow font, stored with the site
- GitHub Pages for hosting

## Previous patch notes

### v0.11.2 (24 December 2026)

- Trip search works again. Since 0.11.0 most searches ended with "The timetable data could not be loaded", in both Classic and New. The timetable was fine: drawing the walking part of a trip on the map failed.
- If the map ever fails to draw a trip, the list of trips now stays on the page.

### v0.11.1 (24 December 2026)

- BusWay's school buses no longer disappear from the trip planner and the stop pages on 4 January 2027. BusWay has announced that its school timetable returns that day, but its data file has no dates for it yet.
- They are shown until 5 February 2027, the last school day before Carnival. After that, the site warns that some BusWay buses may be missing, as it did before.
- BusWay's data file was downloaded again: it has not changed since the last import.

### v0.11.0 (24 December 2026)

- Every page now has a New version, not only the planner: lines, stops, fares, places, settings and About. Classic stays, and both have the same information and the same new features.
- Choose the map: streets, satellite (aerial photos of 2025) or a cycling map, from a button on the map or in Settings.
- Stop pages can list the next buses in the order they leave, all lines together, or line by line as before.
- Line pages can follow one bus from stop to stop, with buttons for the earlier and later ones, or show the full timetable as before.
- Fares has the monthly pass for both operators (€20) and a new part, Where to buy: ticket offices, BusWay agents and 67 top-up shops.
- The bus station's opening hours are on its place page, with the Christmas and New Year hours.

### v0.10.0 (24 December 2026)

- Two interfaces to choose from: Classic, the site as it was, and New, a trial. The site asks once, on the first visit, and the choice can be changed in Settings at any time.
- New is red and black: a larger map, a search panel that floats on it, and each trip drawn as a line from door to door, with the walking and the buses in proportion to their minutes.
- New also has quick destinations on the first screen, with your favourite stops first, and folds the date, the time and the trip options away until they are needed.
- Both show the same buses, times and fares, in six languages, in light and dark, and with every display setting.

### v0.9.1 (24 December 2026)

- Christmas and New Year: BusWay's reduced service on 24, 25 and 31 December and 1 January is now in the trip planner and on the stop pages. Until now the site showed normal BusWay timetables on those days.
- A BusWay notice explains these days on trip plans, line pages and stop pages. On trip plans and stop pages, holiday notices now show only the title until tapped, so the buses stay in view.
- Fares: corrected the note about disability. People with a certified disability of 60% or more can get 50% off monthly passes from both operators (Passe Circula PT).

### v0.9.0 (22 December 2026)

- Wheelchair access, as confirmed by the Câmara Municipal de Aveiro: all Aveirobus buses, the São Jacinto ferry and its piers are accessible, and the driver helps with the ramp. Line pages, planned trips and the About page say so.
- BusWay: access is not confirmed and many of its buses are coaches, so its lines carry a warning to ask before travelling.
- New trip search option "Wheelchair accessible": only confirmed buses and boats are used.
- The Fares page says that there are no reduced fares for people with disabilities or their companions.

### v0.8.0 (22 December 2026)

- New Settings page (the sliders button at the top): colour-blind friendly colours, high contrast, larger text and walking speed. Settings stay in the browser.
- Colour-blind friendly: each fare zone has its own shape on the map (round, square, diamond) as well as a colour, blue and orange replace green and red, and the line number is written on the route of a planned trip.
- The trip search has two new options: "No changes" and "Less walking".
- Get-off alert: open a trip for today and press "Alert me before my stop". The site counts the stops on the way and alerts you on screen, with vibration and sound where the phone allows it, before your stop and at it. It works while the page is open, and the position stays on the device.
- A slower walking speed changes every walking time and leaves more time to change buses.

### v0.7.0 (19 December 2026)

- BusWay is on the site: the 12 regional lines that serve Aveiro, from BusWay's public timetable data. Lines and stops list Aveirobus first and BusWay below; BusWay badges are outlined and marked "BW". Live positions are Aveirobus only, and the pages say so.
- The planner uses both operators, and says when a change is onto the other operator and needs another ticket.
- Fares: a new Fares tab with the tickets and passes of both operators, and a fare box under every planned trip (the zone needed, the price from the driver, cheaper tickets, the combined ticket for line 36 with the ferry). The age for reduced fares is asked each time and never stored.
- Stops and Places are one tab with one search box. Search also finds a stop by the whole word its name shortens ("São Jacinto" finds "S. Jacinto"), and Costa Nova and Praia da Barra by name.
- A new button on the map shows where you are and the five nearest stops. The position stays on the device.
- R. Fontainhas / Serviços Urbanos CMA and R. Vale do Covo (Line 3) are now Zone 2, as on the Aveirobus network map.

### v0.6.0 (19 December 2026)

- Changing buses is clearer. A trip with a change now has a step of its own: where to get off, whether to stay at the stop, cross the road to the other side (A or B) or walk to another stop (minutes and metres), how long the wait is, and the next way on if the change is tight.
- The trip list shows the walk between the two buses and where to change, for example "Change at Glicínias A, walk to Eucalipto A".
- The first page shows only the planner. Who made the site, the feedback form and the note about scheduled times are on the About page.
- Stops on the map are coloured by fare zone (Zone 1, Zone 2, ferry), with a key and a dotted line between the two zones. Zoomed out, the two sides of a stop are one dot.
- R. Fontainhas / Serviços Urbanos CMA and R. Vale do Covo (Line 3) show as "Zone 1 or 2": the Line 3 timetable and the newer network map disagree.

### v0.5.1 (18 December 2026)

- Line 11 is back on its normal route: the detour alert that had been showing since 3 December has ended.
- The stops Universidade - Santiago A and B are offered on Line 11 again, in the trip planner and on their stop pages.
- Nothing else changed.

### v0.5.0 (18 December 2026)

- The trip planner now lists every bus in the order the buses leave, in one list, instead of direct trips first and changes after.
- A bus is offered even when it is slower than another bus or than walking: sitting on a bus for 20 minutes can beat a 12-minute walk in the rain.
- The trip that gets you there first carries a small "Arrives first" tag, wherever it is in the list.
- For a search from now, each trip says when to set off ("Leave in 5 min").
- Walking all the way is a small line under the buses; it is the main answer only when no bus fits.

### v0.4.0 (17 December 2026)

- Search by the name you know: "Aveiro train station", "bus terminal", "Bahnhof", "gare", "stazione" or "estación" all find Estação de Aveiro and the bus terminal. The Portuguese names keep working in every language.
- Short forms of the university's departments and schools: typing DETI, DMat, DeCA, ISCA and the like finds the building. "Library", "canteen", "Mensa" and "residences" work too.
- A place found by its exact name or short form is listed first, with its Portuguese name underneath, as it is written on signs.
- The station, the bus terminal and the two shopping centres are named in all six languages.
- The search boxes on the Plan, Stops and Places pages now match the same way: several words in any order, with or without "Aveiro".

### v0.3.0 (16 December 2026)

- Live buses on the map: every bus that is running shows as a round marker with its line number and an arrow for the way it is heading. Tap one to open its line.
- Live delays on stop pages: beside each of the next departures, "+3 min", "−2 min" or "on time". The time shown stays the timetable time, and a bus that is running late stays in the list until it has really gone.
- A line's page shows only that line's buses and says how many are out now.
- The live data is the Aveirobus real-time feed (GTFS-Realtime), read by your browser about every 20 seconds while the site is open. When it cannot be reached, the site works from the timetable as before.

### v0.2.0 (13 December 2026)

- Four more languages: Spanish, Italian, French and German, next to English and Portuguese. The language menu is at the top right, and the site starts in your browser's language.
- Christmas and New Year: on 24 and 31 December the last departures are the ones in the Aveirobus notice. On 25 December and 1 January no buses run and the ferry runs only from 09:30 to 16:50. The trip planner and the stop pages follow this.
- A new kind of alert for the whole network explains those four days on every line page, and on trip plans and stop pages for those days.
- Alerts, day types, timetable footnotes and public holidays are translated too. Stop names stay in Portuguese; campus buildings stay in Portuguese and English.

### v0.1.0 (10 December 2026)

- Stops are now on their official positions (539 of 549), from the operator's own data, which the Câmara Municipal de Aveiro shared with the project. Before, 74 were approximate and 2 had no position.
- Route lines on the map follow the operator's routes, except Line 12, the city-centre part of Line 11 and one school stop on Line 10.
- Most times marked ≈ now come from the operator's schedule (9,445 of 10,300). No printed time was changed.
- Corrections from that data: Patela is two stops (Lines 6 and 7, about 550 m apart); four stops were missing on Lines 6 and 10; seven stops switched to the other stop of their pair (A/B).
- End-of-line loops on Lines 2, 6, 8 and 10: a bus that carries on into its return trip is listed once on a stop page, not twice.
- The About page shows the version; releases now follow semantic versioning.

### v0.0.1 (9 December 2026)

- Feedback form: a "Give feedback" link on the first screen and on the About page.
- Credit line on the first screen: "Made by a master's student at the University of Aveiro". No name is shown.
- The map can be turned: two fingers on a phone, two buttons on the map, or Shift + mouse wheel on a computer.
- The first screen opens on the campus, the city centre and the station instead of the whole region.
- More reliable start: a loading message, a "could not start, reload" message after 15 seconds, and every file re-checked on each load so nobody runs a mix of old and new files.

### v0.0.0 (5 December 2026)

- First version: 13 bus lines and the São Jacinto ferry, transcribed from the official timetable PDFs and checked cell by cell.
- Trip planner (direct trips and trips with one change), line timetables, and stop pages with the next departures and favourites.
- Map with stops, routes, the University of Aveiro campus buildings and "My location".
- English and Portuguese, light and dark, works offline, can be installed on a phone.
- Service alerts (the Line 11 detour) and an "Open in Google Maps (live times)" link on trips and stops.
- No cookies and no analytics.
