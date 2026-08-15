"""Text rendering for close reports."""


def money(amount):
    """Format an amount with two decimals and thousands separators."""
    return f"{amount:,.2f}"


def pad(label, text, width=32):
    """Right-align text against a label within a fixed width."""
    gap = max(1, width - len(label) - len(text))
    return label + " " * gap + text


def render_close(report):
    """Render a close report as text lines."""
    lines = [pad("period", report["period"])]
    for account, (debits, credits) in report["movement"].items():
        lines.append(pad(account, money(debits - credits)))
    for group, delta in report["activity"].items():
        lines.append(pad("* " + group, money(delta)))
    for date in report["unbalanced"]:
        lines.append(pad("! unbalanced", date))
    return lines
