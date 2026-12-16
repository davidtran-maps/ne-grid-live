// Loads the data, then connects the map, the headline and the timeline.
//
// The page opens on the latest hour. A link can open another one, in UTC:
//   ?hour=2026-01-25T17:00Z

import { createMap, showFlows } from "./map.js";
import { createAnimation } from "./animation.js";
import { createScrubber } from "./scrubber.js";

const FIRST_MONTH = "2026-01"; // NECEC started on January 16, 2026

// Load one JSON file. Returns null if the file doesn't exist.
async function loadJson(path) {
  const response = await fetch(path);
  if (response.status === 404) return null;
  if (!response.ok) throw new Error(`Could not load ${path} (${response.status})`);
  return response.json();
}

// List the months from FIRST_MONTH to now, such as ["2026-01", "2026-02"].
function listMonths() {
  const months = [];
  const date = new Date(`${FIRST_MONTH}-01T00:00Z`);
  while (date <= new Date()) {
    months.push(date.toISOString().slice(0, 7));
    date.setUTCMonth(date.getUTCMonth() + 1);
  }
  return months;
}

// Load every monthly file in a folder and join them into one object, by hour.
async function loadAllMonths(folder) {
  const files = await Promise.all(
    listMonths().map((month) => loadJson(`data/${folder}/${month}.json`))
  );
  return Object.assign({}, ...files);
}

// List every hour from the first to the last, including any that are missing
// from the data, so that the timeline stays evenly spaced.
function listHours(history) {
  const saved = Object.keys(history).sort();
  const last = new Date(saved.at(-1));
  const hours = [];
  for (let t = new Date(saved[0]); t <= last; t = new Date(t.getTime() + 3600000)) {
    hours.push(t.toISOString().slice(0, 16) + "Z");
  }
  return hours;
}

// Combine an hour's flow and limit for each line into one simple object.
// Flow is positive for imports and null if it's missing. Limit is for the
// direction the power is moving, and null if unknown.
function combine(interfaces, flows, limits) {
  const result = {};
  for (const id of Object.keys(interfaces)) {
    const flow = flows?.[id] ?? null;
    const pair = limits?.[id]; // [import limit, export limit]
    let limit = null;
    if (pair) limit = flow < 0 ? pair[1] : pair[0];
    result[id] = { ...interfaces[id], flow, limit };
  }
  return result;
}

// Turn a UTC hour into text such as "Sun, January 25, 2026, 12-1 PM EST".
const hourFormat = new Intl.DateTimeFormat("en-US", {
  timeZone: "America/New_York",
  weekday: "short", month: "long", day: "numeric", year: "numeric",
  hour: "numeric", timeZoneName: "short",
});
function describeHour(hour) {
  const start = new Date(hour);
  return hourFormat.formatRange(start, new Date(start.getTime() + 3600000));
}

// Show the one big number: net flow from Québec.
function showHeadline(net) {
  const box = document.getElementById("headline");
  const number = document.getElementById("net");
  const words = document.getElementById("net-words");
  if (net === null) {
    box.className = "idle";
    number.textContent = "No data";
    words.textContent = "for this hour";
    return;
  }
  const rounded = Math.round(net);
  box.className = rounded > 0 ? "import" : rounded < 0 ? "export" : "idle";
  number.textContent = `${Math.abs(rounded).toLocaleString()} MW`;
  words.textContent = rounded > 0 ? "net, coming in from Québec"
    : rounded < 0 ? "net, going out to Québec" : "net flow with Québec";
}

// Fill in the table version of the map.
function fillTable(lines) {
  const table = document.getElementById("table");
  table.replaceChildren();
  for (const line of Object.values(lines)) {
    const row = table.insertRow();
    let flow = "No data";
    if (line.flow === 0) flow = "0 MW";
    else if (line.flow !== null) {
      const direction = line.flow > 0 ? "in" : "out";
      flow = `${Math.round(Math.abs(line.flow)).toLocaleString()} MW ${direction}`;
    }
    const limit = line.limit === null ? "Unknown" : `${line.limit.toLocaleString()} MW`;
    for (const text of [line.label, flow, limit]) row.insertCell().textContent = text;
  }
}

// Let people pause the arrows. They start paused for anyone whose device is set
// to reduce motion.
function setUpMotionButton(animation) {
  const button = document.getElementById("motion");
  let moving = !window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  function update() {
    animation.setRunning(moving);
    button.textContent = moving ? "Pause arrows" : "Move arrows";
  }
  button.addEventListener("click", () => {
    moving = !moving;
    update();
  });
  update();
}

async function main() {
  // Load everything at the same time, which is faster than one by one.
  const [interfaces, routes, history, limits, weather] = await Promise.all([
    loadJson("data/interfaces.json"),
    loadJson("data/lines.geojson"),
    loadAllMonths("history"),
    loadAllMonths("limits"),
    loadAllMonths("weather"),
  ]);
  const hours = listHours(history);
  const quebecLines = Object.keys(interfaces).filter(
    (id) => interfaces[id].neighbor === "Québec"
  );

  // Net flow from Québec for an hour, or null if any of its lines is missing.
  function quebec(hour) {
    const flows = quebecLines.map((id) => history[hour]?.[id]);
    if (flows.includes(undefined)) return null;
    return flows.reduce((sum, flow) => sum + flow, 0);
  }

  const map = await createMap("map", routes, interfaces);
  const animation = createAnimation(map, routes);
  setUpMotionButton(animation);

  let linkTimer;
  function showHour(hour) {
    const lines = combine(interfaces, history[hour], limits[hour]);
    showHeadline(quebec(hour));
    document.getElementById("time").textContent = describeHour(hour);
    const temperature = weather[hour];
    document.getElementById("temperature").textContent =
      temperature === undefined ? "" : `${Math.round(temperature)}°F in Boston`;
    fillTable(lines);
    showFlows(map, routes, lines);
    animation.show(lines);

    // Keep the address up to date so it can be shared. The short wait is
    // there because browsers object to many changes while dragging.
    clearTimeout(linkTimer);
    linkTimer = setTimeout(() => window.history.replaceState(null, "", `?hour=${hour}`), 300);
  }

  const jumpTo = createScrubber({
    hours,
    quebec,
    temperature: (hour) => weather[hour] ?? null,
    describe: describeHour,
    onChange: showHour,
  });
  for (const button of document.querySelectorAll("[data-hour]")) {
    button.addEventListener("click", () => jumpTo(button.dataset.hour));
  }
  document.getElementById("latest").addEventListener("click", () => jumpTo(hours.at(-1)));

  const asked = new URLSearchParams(location.search).get("hour");
  jumpTo(hours.includes(asked) ? asked : hours.at(-1));
}

main().catch((error) => {
  console.error(error);
  document.getElementById("time").textContent = `Something went wrong: ${error.message}`;
});
