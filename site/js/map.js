// Everything that draws on the map.
//
// Each intertie is drawn like a pipe: a faint outer line as wide as that hour's
// limit, and a solid inner line as wide as the flow.

// Keep these in step with the colors in style.css.
const COLORS = { import: "#3d8bea", export: "#f47230", idle: "#8a8a8a" };
// Darker versions for the limit. These are solid colors because a see-through
// line shows streaks where it bends and overlaps itself.
const LIMIT_COLORS = { import: "#182c44", export: "#462615", idle: "#2c2c2c" };

const PIXELS_PER_MW = 0.012; // 1,000 MW is 12 pixels wide
const THIN = 1.5;            // the thinnest line we draw, in pixels

// Which side of its anchor point a label sits on, in MapLibre's terms.
const ANCHORS = { right: "left", left: "right", above: "bottom" };

// Create the map and wait until it's ready. Returns the map.
export async function createMap(container, routes) {
  const phone = window.innerWidth <= 640;
  const map = new maplibregl.Map({
    container,
    style: "https://tiles.openfreemap.org/styles/dark",
    // Phones need extra room on the left for the New York labels.
    bounds: phone ? [[-76.4, 40.8], [-66.2, 46.4]] : [[-74.6, 40.8], [-66.4, 46.4]],
    fitBoundsOptions: {
      // Leave room for the panel: at the left, or at the bottom on phones.
      padding: phone
        ? { top: 10, right: 10, bottom: window.innerHeight * 0.42, left: 10 }
        : { top: 30, right: 30, bottom: 30, left: 320 },
    },
    attributionControl: {
      compact: phone, // on phones, the credits fold into a small button
      customAttribution: "Lines: HIFLD, MaineGIS, © OpenStreetMap contributors | Data: ISO New England",
    },
  });
  map.addControl(new maplibregl.NavigationControl({ showCompass: false }), "top-right");
  // Wait for the map's design, but not its background tiles, which can be slow.
  await map.once("style.load");

  // Hide roads, railways and small places, so the power lines stand out.
  for (const layer of map.getStyle().layers) {
    if (/highway|road|railway|aeroway|building|suburb|village|place_other/.test(layer.id)) {
      map.setLayoutProperty(layer.id, "visibility", "none");
    }
  }

  // Draw all the layers once. showFlows() sets the widths and colors.
  map.addSource("lines", { type: "geojson", data: routes });
  const round = { "line-cap": "round", "line-join": "round" };
  map.addLayer({
    id: "limit", type: "line", source: "lines", layout: round,
    paint: { "line-color": ["get", "limitColor"], "line-width": ["get", "limitWidth"] },
  });
  map.addLayer({
    id: "flow", type: "line", source: "lines", layout: round,
    paint: { "line-color": ["get", "color"], "line-width": ["get", "flowWidth"] },
  });
  // An invisible wide line makes thin lines easier to point at.
  map.addLayer({
    id: "hover", type: "line", source: "lines",
    paint: { "line-color": "#000", "line-width": 20, "line-opacity": 0 },
  });
  addPopup(map);
  return map;
}

// Show one hour. "lines" holds the flow and limit for each interface.
export function showFlows(map, routes, lines) {
  const features = routes.features.map((feature) => {
    const line = lines[feature.properties.interface];
    const flow = line.flow ?? 0;
    const state = flow > 0 ? "import" : flow < 0 ? "export" : "idle";
    // When ISO-NE reports one total for several lines, only the main one shows it.
    const isMain = feature.properties.name === line.main_line;
    return {
      ...feature,
      properties: {
        ...feature.properties,
        color: COLORS[state],
        limitColor: LIMIT_COLORS[state],
        flowWidth: isMain ? Math.max(THIN, Math.abs(flow) * PIXELS_PER_MW) : THIN,
        limitWidth: isMain ? (line.limit ?? 0) * PIXELS_PER_MW : 0,
        title: line.label,
        summary: describeFlow(line).join(", "),
        note: line.note ?? "",
      },
    };
  });
  map.getSource("lines").setData({ type: "FeatureCollection", features });
  drawLabels(map, lines);
}

// Describe a line in words, such as ["1,091 MW in", "87% of limit"].
function describeFlow(line) {
  if (line.flow === null) return ["No data"];
  if (line.flow === 0) return [line.limit === 0 ? "Not available" : "No flow"];
  const megawatts = Math.round(Math.abs(line.flow)).toLocaleString();
  const text = `${megawatts} MW ${line.flow > 0 ? "in" : "out"}`;
  // Skip the percentage if the limit is unknown or 0, since we can't divide by 0.
  if (!line.limit) return [text];
  return [text, `${Math.round((Math.abs(line.flow) / line.limit) * 100)}% of limit`];
}

// Put a text label beside each intertie.
let labels = [];
function drawLabels(map, lines) {
  for (const label of labels) label.remove();
  labels = Object.values(lines).map((line) => {
    const element = document.createElement("div");
    element.className = "line-label";
    const name = document.createElement("strong");
    name.textContent = line.label;
    element.append(name);
    for (const text of describeFlow(line)) {
      const row = document.createElement("div");
      row.textContent = text;
      element.append(row);
    }
    return new maplibregl.Marker({
      element,
      anchor: ANCHORS[line.label_side],
      offset: line.label_side === "left" ? [-12, 0]
        : line.label_side === "right" ? [12, 0] : [0, -8],
    }).setLngLat(line.label_at).addTo(map);
  });
}

// Show details when pointing at (or tapping) a line.
function addPopup(map) {
  const popup = new maplibregl.Popup({ closeButton: false, closeOnClick: false });
  function show(event) {
    const p = event.features[0].properties;
    const box = document.createElement("div");
    const title = document.createElement("strong");
    title.textContent = p.title;
    box.append(title);
    const route = p.name + (p.approximate ? " (approximate route)" : "");
    for (const text of [p.summary, p.note, route, `Route: ${p.source}`]) {
      if (!text) continue;
      const row = document.createElement("div");
      row.textContent = text;
      box.append(row);
    }
    popup.setLngLat(event.lngLat).setDOMContent(box).addTo(map);
    map.getCanvas().style.cursor = "pointer";
  }
  map.on("mousemove", "hover", show);
  map.on("click", "hover", show);
  map.on("mouseleave", "hover", () => {
    popup.remove();
    map.getCanvas().style.cursor = "";
  });
}
