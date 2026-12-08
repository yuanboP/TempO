from malting.barley import Sack


def sack(ticket, maltster="Gurney", stones=16.0, moisture=13.5, variety="Chevallier"):
    return Sack(
        ticket=ticket,
        maltster=maltster,
        stones=stones,
        moisture=moisture,
        variety=variety,
    )
