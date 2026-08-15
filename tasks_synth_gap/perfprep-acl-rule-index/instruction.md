Add a drop report to the firewall library.

Create src/report.mjs exporting dropReport(config, packets), and re-export dropReport from src/index.mjs. `config` is a FirewallConfig and `packets` is an array of packet objects of the shape produced by parseCapture. The report says, for each rule, which of the captured packets that rule would drop: a packet belongs to the first rule in seq order that matches it, and it is reported only when that rule's action is "drop". Packets that match no rule, and packets whose first matching rule is an "accept" rule, do not appear anywhere in the report.

Return a Map. Its keys are the Rule objects that drop at least one packet, in ascending seq order; each value is the array of that rule's dropped packets in the order they appear in `packets`. An empty packet list returns an empty Map. If `packets` is not an array, throw a TypeError.
