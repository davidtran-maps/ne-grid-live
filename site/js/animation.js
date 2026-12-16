// Draws small arrowheads that move along each line in the direction of the flow.
//
// They're drawn on a see-through canvas on top of the map. Every arrowhead moves
// at the same speed: the line's width already shows how much power is flowing.

import { flowWidth } from "./map.js";

const SPEED = 28;   // pixels per second
const SPACING = 34; // pixels between arrowheads
const COLOR = "rgba(255, 255, 255, 0.9)";

export function createAnimation(map, routes) {
  const canvas = document.createElement("canvas");
  canvas.id = "arrows";
  map.getCanvas().after(canvas); // above the map, but below its labels
  const pen = canvas.getContext("2d");

  let lines = {};    // the flows for the hour on screen
  let paths = [];    // each route in screen pixels
  let travelled = 0; // how far the arrowheads have moved, in pixels
  let running = false;
  let lastTime = null;

  // Convert each route from longitude/latitude to pixels, and note how far
  // along the route each point is. Needed again whenever the map moves.
  function measure() {
    paths = routes.features.map((feature) => {
      const points = feature.geometry.coordinates.map((c) => map.project(c));
      const distances = [0];
      for (let i = 1; i < points.length; i++) {
        const step = Math.hypot(points[i].x - points[i - 1].x, points[i].y - points[i - 1].y);
        distances.push(distances[i - 1] + step);
      }
      return { feature, points, distances, length: distances.at(-1) };
    });
  }

  // Match the canvas to the map's size, including on high-resolution screens.
  function resize() {
    const { clientWidth, clientHeight } = map.getContainer();
    const ratio = window.devicePixelRatio || 1;
    canvas.width = clientWidth * ratio;
    canvas.height = clientHeight * ratio;
    canvas.style.width = `${clientWidth}px`;
    canvas.style.height = `${clientHeight}px`;
    pen.setTransform(ratio, 0, 0, ratio, 0, 0);
  }

  function draw() {
    pen.clearRect(0, 0, canvas.width, canvas.height);
    pen.strokeStyle = COLOR;
    pen.lineCap = "round";
    pen.lineJoin = "round";
    for (const path of paths) {
      const { interface: id, name } = path.feature.properties;
      const line = lines[id];
      // Skip idle lines. Also skip the extra New York and New Brunswick lines,
      // because ISO-NE doesn't report the direction of each one.
      if (!line?.flow || name !== line.main_line) continue;

      // Routes run from outside to inside, so exports go backwards.
      const direction = line.flow > 0 ? 1 : -1;
      const size = Math.min(5, Math.max(2.5, flowWidth(line.flow) * 0.3));
      pen.lineWidth = Math.max(1.4, size * 0.45);
      // Short lines get closer spacing, so there's always at least one arrowhead.
      const spacing = Math.min(SPACING, path.length);
      for (let d = travelled % spacing; d < path.length; d += spacing) {
        drawArrowhead(path, direction > 0 ? d : path.length - d, direction, size);
      }
    }
  }

  function drawArrowhead(path, distance, direction, size) {
    const here = pointAt(path, distance);
    // Compare points a little before and after, so small bends don't cause wobble.
    const before = pointAt(path, distance - 5);
    const after = pointAt(path, distance + 5);
    const angle = Math.atan2((after.y - before.y) * direction, (after.x - before.x) * direction);
    pen.save();
    pen.translate(here.x, here.y);
    pen.rotate(angle);
    pen.beginPath();
    pen.moveTo(-size / 2, -size);
    pen.lineTo(size / 2, 0);
    pen.lineTo(-size / 2, size);
    pen.stroke();
    pen.restore();
  }

  // Move the arrowheads a little, then ask the browser for the next frame.
  function step(time) {
    if (!running) return;
    // The limit stops a jump when someone returns to this browser tab.
    const seconds = lastTime === null ? 0 : Math.min(0.1, (time - lastTime) / 1000);
    lastTime = time;
    travelled += SPEED * seconds;
    draw();
    requestAnimationFrame(step);
  }

  map.on("move", () => { measure(); draw(); });
  map.on("resize", () => { resize(); measure(); draw(); });
  resize();
  measure();

  return {
    // Show the flows for another hour.
    show(newLines) {
      lines = newLines;
      draw();
    },
    // Start or stop the motion. Stopped arrowheads stay visible.
    setRunning(value) {
      if (value === running) return;
      running = value;
      lastTime = null;
      if (running) requestAnimationFrame(step);
    },
  };
}

// Find the point at a given distance along a path.
function pointAt({ points, distances, length }, distance) {
  const target = Math.min(length, Math.max(0, distance));
  // Binary search: halve the range until it holds just one piece of the path.
  let low = 0;
  let high = distances.length - 1;
  while (high - low > 1) {
    const middle = (low + high) >> 1;
    if (distances[middle] <= target) low = middle;
    else high = middle;
  }
  const piece = distances[high] - distances[low];
  const part = piece === 0 ? 0 : (target - distances[low]) / piece;
  return {
    x: points[low].x + (points[high].x - points[low].x) * part,
    y: points[low].y + (points[high].y - points[low].y) * part,
  };
}
