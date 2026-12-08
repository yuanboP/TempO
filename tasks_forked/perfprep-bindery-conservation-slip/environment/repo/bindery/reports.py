"""Paperwork produced at the press."""

from . import collation


def spine_label(press, volume):
    """Short label pasted on the spine."""
    folios = press.folio_index(volume)
    return "%s (%d ff.)" % (volume.shelfmark, len(folios))


def binding_slip(press, volume):
    """Slip that travels with a volume through the bindery."""
    folios = press.folio_index(volume)
    rows = []
    for gathering in volume.gatherings:
        span = collation.gathering_span(folios, gathering)
        rows.append(
            {
                "signature": gathering.signature,
                "bulk": gathering.bulk,
                "span": span,
            }
        )
    return {
        "shelfmark": volume.shelfmark,
        "binding": volume.binding,
        "gatherings": rows,
    }


def shelf_report(press, volume):
    """One line per gathering, for the shelf list."""
    folios = press.folio_index(volume)
    lines = []
    for gathering in volume.gatherings:
        span = collation.gathering_span(folios, gathering)
        if span is None:
            lines.append("%s blank" % gathering.signature)
        else:
            lines.append("%s ff. %d-%d" % (gathering.signature, span[0], span[1]))
    return lines


def folio_run(press, volume, signature):
    """Every folio number belonging to one signature, in order."""
    folios = press.folio_index(volume)
    for gathering in volume.gatherings:
        if gathering.signature == signature:
            return [folios[leaf.leaf_id] for leaf in gathering.leaves]
    return []
