// Minor-unit rounding and display.
const MINOR_UNITS = { BHD: 3, JOD: 3, KWD: 3, JPY: 0, KRW: 0, VND: 0 };

export function minorUnits(code) {
  return MINOR_UNITS[code] ?? 2;
}

export function roundMinor(amount, code) {
  const scale = 10 ** minorUnits(code);
  return Math.round(amount * scale) / scale;
}

export function format(amount, code) {
  return `${roundMinor(amount, code).toFixed(minorUnits(code))} ${code}`;
}
