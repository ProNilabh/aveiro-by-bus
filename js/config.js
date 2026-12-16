// The few addresses you may want to change. Everything else in the site reads them from here.

// The feedback form. It is linked under the planner on the first screen and on the About page.
// Set it to '' to hide both links.
export const FEEDBACK_URL = 'https://forms.gle/yB7ZEDnM98LBEecS7';

// Optional: your own page (portfolio or profile). When set, the words
// "a master's student at the University of Aveiro" become a link to it.
// Left as '' the credit is plain text: no link, and no name on any page.
// (Your name does appear in the LICENSE file, as the copyright holder of the code.)
export const AUTHOR_URL = '';

// Optional: the GitHub repository, for example 'https://github.com/YOUR-USERNAME/aveiro-by-bus'.
// When set, the About page shows "Source code on GitHub". Left as '' no GitHub link is shown.
export const REPO_URL = '';

// Live buses (GTFS-Realtime), read by each visitor's browser straight from the operator's data service.
// vehicles: where the buses are. trips: how late or early each trip is running at each stop.
// every: seconds between two requests while the site is open and visible (never less than 15).
// Set REALTIME to null to switch live buses off; the site then shows the timetable only.
export const REALTIME = {
  vehicles: 'https://api.control.optibus.co/opendata/v1/gtfs-rt/vehicle-positions?uid=c-e7f9ad18',
  trips: 'https://api.control.optibus.co/opendata/v1/gtfs-rt/trip-updates?uid=c-e7f9ad18',
  every: 20,
};
