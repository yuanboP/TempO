// Plain-text rendering of lint findings.

export function formatFindings(findings) {
  if (findings.length === 0) return "no problems found";
  return findings.map(f => `${f.rule}: ${f.message}`).join("\n");
}
