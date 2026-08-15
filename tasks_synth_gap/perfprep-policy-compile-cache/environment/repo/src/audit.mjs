// Renders decisions as audit log lines.

export function formatDecision(policyName, request, decision) {
  const verdict = decision.allowed ? "ALLOW" : "DENY";
  const matched =
    decision.matched.length === 0
      ? "-"
      : decision.matched.map((entry) => `${entry.index}:${entry.effect}`).join(",");
  const action = String(request.action ?? "");
  const resource = String(request.resource ?? "");
  return `${verdict} policy=${policyName} action=${action} resource=${resource} rules=${matched}`;
}
