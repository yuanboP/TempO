from waledock import binding
from waledock.circulars import Circular
from waledock.types import (
    Craft,
    EmptyHold,
    Hold,
    PassageScore,
    RelodgeTicket,
)


def reduce_hold(hold: Hold) -> Craft:
    if not hold.units:
        raise EmptyHold(hold.id)
    relief = sum(unit.draught_relief for unit in hold.units)
    draft = hold.craft.draft - relief
    if draft < 0.0:
        draft = 0.0
    craft = hold.craft
    return Craft(
        id=craft.id,
        name=craft.name,
        draft=draft,
        beam=craft.beam,
        pound_id=craft.pound_id,
    )


def score_craft(craft: Craft, book: binding.SillBook) -> PassageScore:
    post = book.post(craft.pound_id)
    headroom = post.water - craft.draft
    clears = headroom > 0.0 and craft.beam <= book.chamber_beam
    return PassageScore(
        craft_id=craft.id,
        pound_id=craft.pound_id,
        draft=craft.draft,
        beam=craft.beam,
        sill_water=post.water,
        chamber_beam=book.chamber_beam,
        clears=clears,
        headroom=headroom,
        sill_margin=headroom,
    )


def score_against_circular(craft: Craft, circular: Circular) -> PassageScore:
    book = binding.bind_circular(circular)
    return score_craft(craft, book)


def ticket_from_score(hold: Hold, score: PassageScore) -> RelodgeTicket:
    return RelodgeTicket(
        hold_id=hold.id,
        craft_id=hold.craft_id,
        pound_id=score.pound_id,
        draft=score.draft,
        beam=score.beam,
        sill_water=score.sill_water,
        chamber_beam=score.chamber_beam,
        clears=score.clears,
        headroom=score.headroom,
        sill_margin=score.sill_margin,
    )


def relodge_against_circular(hold: Hold, circular: Circular) -> RelodgeTicket:
    reduced = reduce_hold(hold)
    score = score_against_circular(reduced, circular)
    return ticket_from_score(hold, score)
