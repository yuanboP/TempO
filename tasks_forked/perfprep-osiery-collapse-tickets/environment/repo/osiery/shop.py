from osiery.bolt import BoltBook
from osiery.rods import Withy


def reject_brittle(withies, floor: int):
    book = BoltBook(withies)
    return [w for w in withies if book.flex(w) >= floor]


def weave_ready(withies, lo: int, hi: int):
    book = BoltBook(withies)
    return [w for w in withies if lo <= book.flex(w) <= hi]


def slath_pairs(withies):
    book = BoltBook(withies)
    buckets = {}
    for withy in withies:
        buckets.setdefault(book.flex(withy), []).append(withy)
    pairs = []
    leftover = []
    for group in buckets.values():
        while len(group) >= 2:
            pairs.append((group.pop(), group.pop()))
        leftover.extend(group)
    return pairs, leftover


def sort_for_rand(withies):
    short, mid, long_ = [], [], []
    for withy in withies:
        if withy.length_cm < 90:
            short.append(withy)
        elif withy.length_cm < 140:
            mid.append(withy)
        else:
            long_.append(withy)
    return short, mid, long_


def colour_bins(withies):
    bins = {"buff": [], "brown": [], "white": []}
    for withy in withies:
        bins.setdefault(withy.colour, []).append(withy)
    return bins
