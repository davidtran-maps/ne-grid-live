// Loads the data for one hour and hands it to the map.
//
// By default this shows the latest hour. To see another hour, add it to the
// address in UTC, for example: ?hour=2026-01-25T17:00Z

import { createMap, showFlows } from "./map.js";

// Load one JSON file. Returns null if the file doesn't exist.
async function loadJson(path) {
  const response = await fetch(path);
  if (response.status === 404) return null;
  if (!response.ok) throw new Error(`Could not load ${path} (${response.status})`);
  return response.json();
}

// Return the month before this one: "2026-01" becomes "2025-12".
function previousMonth(month) {
  const date = new Date(`${month}-01T00:00Z`);
  date.setUTCMonth(date.getUTCMonth() - 1);
  return date.toISOString().slice(0, 7);
}

// Find the newest saved hour, looking back up to a year.
async function findLatestHour() {
  let month = new Date().toISOString().slice(0, 7);
  for (let i = 0; i < 12; i++) {
    const history = await loadJson(`data/history/${month}.json`);
    if (history) return Object.keys(history).sort().at(-1);
    month = previousMonth(month);
  }
  throw new Error("No saved hours found");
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

// Turn a UTC hour into text such as "Sunday, January 25, 2026, 12-1 PM EST".
function describeHour(hour) {
  const start = new Date(hour);
  const end = new Date(start.getTime() + 60 * 60 * 1000);
  return new Intl.DateTimeFormat("en-US", {
    timeZone: "America/New_York",
    weekday: "long", month: "long", day: "numeric", year: "numeric",
    hour: "numeric", timeZoneName: "short",
  }).formatRange(start, end);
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

async function main() {
  const asked = new URLSearchParams(location.search).get("hour");
  const hour = asked ?? (await findLatestHour());
  const month = hour.slice(0, 7);

  // Load everything at the same time, which is faster than one by one.
  const [interfaces, routes, history, limits, weather] = await Promise.all([
    loadJson("data/interfaces.json"),
    loadJson("data/lines.geojson"),
    loadJson(`data/history/${month}.json`),
    loadJson(`data/limits/${month}.json`),
    loadJson(`data/weather/${month}.json`),
  ]);
  if (!history?.[hour]) throw new Error(`No data saved for ${hour}`);

  const lines = combine(interfaces, history[hour], limits?.[hour]);
  document.getElementById("time").textContent = describeHour(hour);
  const temperature = weather?.[hour];
  if (temperature !== undefined) {
    document.getElementById("temperature").textContent =
      `${Math.round(temperature)}°F in Boston`;
  }
  fillTable(lines);

  const map = await createMap("map", routes);
  showFlows(map, routes, lines);
}

main().catch((error) => {
  console.error(error);
  document.getElementById("time").textContent = error.message;
});
