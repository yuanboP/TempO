
// Theming.

export function paint(renderer, id, colour) {
  renderer.setStyle(id, "color", colour);
  return id;
}

export function highlight(renderer, id) {
  paint(renderer, id, "yellow");
  return id;
}

export function reset(renderer, id) {
  renderer.setStyle(id, "color", "inherit");
  return id;
}
