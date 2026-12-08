from oast.intake import take_in


def set_draughts(slip_text, hours, house="main"):
    intake = take_in(slip_text, house=house)
    settings = []
    for hour in hours:
        settings.append(intake.draught_at(hour))
    return settings
