from osiery import brake
from osiery.bolt import BoltBook


def same_flex(left, right) -> bool:
    return brake.flex_of(left) == brake.flex_of(right)


def tickets_by_bed(tickets):
    groups = {}
    for withy in tickets:
        groups.setdefault(withy.bed, []).append(withy)
    return groups


def softest_ticket(tickets):
    book = BoltBook(tickets)
    return max(tickets, key=lambda w: (book.flex(w), w.length_cm))


def tickets_in_year(tickets, year: int):
    return [w for w in tickets if w.cut_year == year]
