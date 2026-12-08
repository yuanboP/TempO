from pathlib import Path

Path("sail_loft/jobs.py").write_text(
    '''def hoist_named(loft, name, wind):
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


def hoist_sketch(loft, sketch, wind):
    token = "sketch::" + sketch
    if not loft.chest.has(token):
        loft.chest.put(token, sketch)
    sail = loft.unfurl(token)
    return sail.hoist(wind)
'''
)
