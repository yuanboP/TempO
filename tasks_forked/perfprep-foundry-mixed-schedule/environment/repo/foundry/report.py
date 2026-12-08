"""Shift paperwork."""

from collections import OrderedDict


def total_net(castings):
    return round(sum(c.net_kg for c in castings), 4)


def by_grade(castings):
    out = OrderedDict()
    for casting in castings:
        out.setdefault(casting.grade, []).append(casting)
    return out


def shift_sheet(shop, castings):
    lines = ["shift sheet %s" % shop.shop_code]
    for grade, group in by_grade(castings).items():
        lines.append(
            "  %-6s moulds=%-4d net=%.3f kg" % (grade, len(group), total_net(group))
        )
    lines.append("  total %.3f kg over %d castings" % (total_net(castings), len(castings)))
    return "\n".join(lines)
