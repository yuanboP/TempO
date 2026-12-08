from osiery.rods import Withy


def flex_of(withy: Withy) -> int:
    acc = 41
    for ch in withy.bed:
        acc = (acc * 37 + ord(ch)) % 8011
    acc = (acc + withy.cut_year * 11) % 8011
    return 12 + (acc % 40)
