from tea_room.flight import lift_flight


class ShowCabinet(dict):
    pass


def file_type_sample(lot, cabinet):
    flight = lift_flight(lot)
    cabinet[lot.lot_id] = flight
    return flight
