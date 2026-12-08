from oasting.kiln import kindle_kiln


def dry_sample(pocket, floor_id):
    kiln = kindle_kiln(floor_id)
    reading = kiln.draw(pocket)
    kiln.bank()
    return reading


def compare_controls(first, second, floor_id):
    left = dry_sample(first, floor_id + ":a")
    right = dry_sample(second, floor_id + ":b")
    return left, right
