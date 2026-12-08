def hoist_named(loft, name, wind):
    sail = loft.unfurl(name)
    return sail.hoist(wind)


def reef_named(loft, name, wind, points):
    sail = loft.unfurl(name)
    return sail.reef(wind, points)


def inventory_cut(loft, name):
    sail = loft.unfurl(name)
    return sail.inventory()


def bend_on_named(loft, name, wind):
    sail = loft.unfurl(name)
    forces = sail.hoist(wind)
    sheet = sail.inventory()
    return {
        "name": name,
        "drive": forces["drive"],
        "heel": forces["heel"],
        "cloth": sheet["cloth"],
    }


def preview_cut(loft, sketch):
    sail = loft.from_sketch(sketch)
    return sail.inventory()
