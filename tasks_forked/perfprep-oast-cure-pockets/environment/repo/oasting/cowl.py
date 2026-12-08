FACINGS = ("windward", "lee", "north", "south")


def opposite(facing):
    pairs = {"windward": "lee", "lee": "windward", "north": "south", "south": "north"}
    try:
        return pairs[facing]
    except KeyError:
        raise ValueError("unknown cowl facing: %s" % facing)


def settle_facing(wind_from):
    # Cowl mouth faces downwind so the draught lifts through the haircloth.
    if wind_from in ("west", "southwest", "northwest"):
        return "lee"
    if wind_from in ("east", "northeast", "southeast"):
        return "windward"
    if wind_from == "north":
        return "south"
    if wind_from == "south":
        return "north"
    return "windward"
