from underwood.marks import cant_name


def hang_tag(coupe, roll):
    cant = cant_name(coupe, roll)
    return f"{coupe.tag}|{cant}|{coupe.cords}|{coupe.season}"


def ticket_lines(coupes, roll):
    return [hang_tag(coupe, roll) for coupe in coupes]
