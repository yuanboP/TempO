"""Draw figures for a manifold.

Emitter plates are rated in litres per hour at the datum; the further a
tapping sits above the pump the less it actually delivers.
"""

HEAD_LOSS_PER_METRE = 0.021
MINIMUM_LIFT = 0.35
MINUTES_PER_HOUR = 60.0


def node_draw(node):
    """Litres per minute pulled by the emitters fitted on `node` itself."""
    if not node.emitters:
        return 0.0
    nominal = node.emitters * node.emitter_rate / MINUTES_PER_HOUR
    lift = 1.0 - HEAD_LOSS_PER_METRE * node.elevation
    if lift < MINIMUM_LIFT:
        lift = MINIMUM_LIFT
    return nominal * lift


def survey(root):
    """Peak draw of every node at or below `root`, keyed by node key."""
    draws = {}

    def visit(node):
        total = node_draw(node)
        for child in node.children:
            total += visit(child)
        draws[node.key] = total
        return total

    visit(root)
    return draws


def demand_of(node):
    """Peak draw of the subtree hanging off `node`."""
    return survey(node)[node.key]


def heaviest(draws, limit=5):
    """The `limit` keys pulling hardest, heaviest first."""
    ranked = sorted(draws.items(), key=lambda item: (-item[1], item[0]))
    return ranked[:limit]
