from oasting.kiln import kiln_for
from oasting.cowl import settle_facing


def settle_draught(floor_id, wind_from="west"):
    kiln = kiln_for(floor_id)
    kiln.set_cowl(settle_facing(wind_from))
    return kiln.cowl


def turn_layer(pockets, floor_id):
    kiln = kiln_for(floor_id)
    kiln.set_cowl("windward")
    # A turn is a draw that is thrown back onto the haircloth; we still
    # return the reading so the floor man can log the half-way moisture.
    readings = []
    for pocket in pockets:
        readings.append(kiln.draw(pocket))
    return readings


def finish_floor(pockets, floor_id, wind_from="west"):
    kiln = kiln_for(floor_id)
    kiln.set_cowl(settle_facing(wind_from))
    readings = []
    for pocket in pockets:
        readings.append(kiln.draw(pocket))
    kiln.bank()
    return readings


def rake_out(floor_id):
    kiln = kiln_for(floor_id)
    kiln.bank()
    return {"floor_id": floor_id, "draws": kiln.draws, "banked": kiln.banked}
