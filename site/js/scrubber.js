// The timeline at the bottom: one month at a time, with a slider on top of two
// small charts. The upper chart is net flow from Québec and the lower one is
// temperature. They share the same time axis, but each has its own scale.

const FLOW_RANGE = [-1200, 3500]; // MW. Fixed, so months can be compared.
const TEMP_RANGE = [-10, 100];    // °F

const monthFormat = new Intl.DateTimeFormat("en-US", {
  timeZone: "America/New_York", month: "long", year: "numeric",
});
const dayFormat = new Intl.DateTimeFormat("en-US", {
  timeZone: "America/New_York", day: "numeric", hour: "numeric", hourCycle: "h23",
});

// Where a value sits in a chart, from 0 (top) to 100 (bottom).
function toY(value, [low, high]) {
  const clamped = Math.min(high, Math.max(low, value));
  return ((high - clamped) / (high - low)) * 100;
}

// Set up the timeline.
//   hours: every hour from first to last, as UTC text, with no gaps
//   quebec, temperature: functions that return an hour's value, or null
//   describe: a function that turns an hour into readable text
//   onChange: called with the chosen hour
// Returns a function that jumps to an hour.
export function createScrubber({ hours, quebec, temperature, describe, onChange }) {
  const slider = document.getElementById("slider");
  const monthSelect = document.getElementById("month");
  const previous = document.getElementById("previous");
  const next = document.getElementById("next");

  // Group the hours by month in Eastern time.
  const months = new Map();
  for (const hour of hours) {
    const name = monthFormat.format(new Date(hour));
    if (!months.has(name)) months.set(name, []);
    months.get(name).push(hour);
  }
  const names = [...months.keys()];
  for (const name of names) monthSelect.add(new Option(name));

  let shownName = null; // the month on screen
  let shown = [];       // and its hours

  function showMonth(name) {
    shownName = name;
    shown = months.get(name);
    monthSelect.value = name;
    slider.max = shown.length - 1;
    previous.disabled = name === names[0];
    next.disabled = name === names.at(-1);
    drawFlows(shown, quebec);
    drawTemperature(shown, temperature);
    drawDays(shown);
  }

  function chooseHour(hour) {
    const name = monthFormat.format(new Date(hour));
    if (name !== shownName) showMonth(name);
    slider.value = shown.indexOf(hour);
    slider.setAttribute("aria-valuetext", describe(hour)); // for screen readers
    onChange(hour);
  }

  slider.addEventListener("input", () => chooseHour(shown[slider.value]));
  monthSelect.addEventListener("change", () => chooseHour(months.get(monthSelect.value)[0]));
  previous.addEventListener("click", () => {
    chooseHour(months.get(names[names.indexOf(shownName) - 1])[0]);
  });
  next.addEventListener("click", () => {
    chooseHour(months.get(names[names.indexOf(shownName) + 1])[0]);
  });
  return chooseHour;
}

// Draw one bar per hour: imports go up from the zero line, exports go down.
function drawFlows(hours, quebec) {
  const zero = toY(0, FLOW_RANGE);
  let imports = "";
  let exports = "";
  hours.forEach((hour, i) => {
    const value = quebec(hour);
    if (value === null || value === 0) return; // leave a gap
    const bar = `M${i},${zero}V${toY(value, FLOW_RANGE)}h1V${zero}Z`;
    if (value > 0) imports += bar;
    else exports += bar;
  });
  document.getElementById("flow-chart").setAttribute("viewBox", `0 0 ${hours.length} 100`);
  document.getElementById("imports").setAttribute("d", imports);
  document.getElementById("exports").setAttribute("d", exports);
  document.getElementById("zero").setAttribute("d", `M0,${zero}H${hours.length}`);
}

// Draw temperature as a line, with a faint guide at freezing.
function drawTemperature(hours, temperature) {
  let path = "";
  let drawing = false;
  hours.forEach((hour, i) => {
    const value = temperature(hour);
    if (value !== null) path += `${drawing ? "L" : "M"}${i + 0.5},${toY(value, TEMP_RANGE)}`;
    drawing = value !== null;
  });
  document.getElementById("temp-chart").setAttribute("viewBox", `0 0 ${hours.length} 100`);
  document.getElementById("temps").setAttribute("d", path);
  document.getElementById("freezing").setAttribute("d", `M0,${toY(32, TEMP_RANGE)}H${hours.length}`);
}

// Label every fifth day below the charts.
function drawDays(hours) {
  const box = document.getElementById("days");
  box.replaceChildren();
  hours.forEach((hour, i) => {
    const parts = dayFormat.formatToParts(new Date(hour));
    const day = Number(parts.find((p) => p.type === "day").value);
    const clock = Number(parts.find((p) => p.type === "hour").value);
    if (clock !== 0 || (day !== 1 && day % 5 !== 0)) return;
    if (day === 30) return; // too close to the 31st and the next month
    const label = document.createElement("span");
    label.textContent = day;
    label.style.left = `${(i / hours.length) * 100}%`;
    box.append(label);
  });
}
