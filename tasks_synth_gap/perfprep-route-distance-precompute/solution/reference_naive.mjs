import { readFileSync, writeFileSync } from "node:fs";

const progress = [
  '// Progress reports for a position along a route.',
  '',
  'import { legLengthKm } from "./measure.mjs";',
  '',
  'export function routeProgress(route, position) {',
  '  const { leg, point } = position;',
  '  if (!Number.isInteger(leg) || leg < 0 || leg >= route.legs.length) {',
  '    throw new RangeError("leg " + leg + " is not on this route");',
  '  }',
  '  const points = route.legs[leg].points;',
  '  if (!Number.isInteger(point) || point < 0 || point >= points.length) {',
  '    throw new RangeError("point " + point + " is not on leg " + leg);',
  '  }',
  '  let traveledKm = 0;',
  '  for (let i = 0; i < leg; i++) {',
  '    traveledKm += legLengthKm(route.legs[i].points);',
  '  }',
  '  traveledKm += legLengthKm(points.slice(0, point + 1));',
  '  let totalKm = 0;',
  '  for (const l of route.legs) {',
  '    totalKm += legLengthKm(l.points);',
  '  }',
  '  return {',
  '    traveledKm,',
  '    remainingKm: totalKm - traveledKm,',
  '    percent: (traveledKm / totalKm) * 100,',
  '  };',
  '}',
  '',
].join("\n");

writeFileSync("src/progress.mjs", progress);

const index = readFileSync("src/index.mjs", "utf8");
if (!index.includes("progress.mjs")) {
  writeFileSync(
    "src/index.mjs",
    index + 'export { routeProgress } from "./progress.mjs";\n'
  );
}
console.log("naive reference applied");
