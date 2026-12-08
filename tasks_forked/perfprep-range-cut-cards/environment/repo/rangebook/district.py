"""District cabinet operations over bound range books."""

from rangebook.book import seal_of


def register_book(cabinet, book):
    seal = seal_of(book)
    cabinet[seal] = book.district
    return seal


def books_match(left, right):
    return seal_of(left) == seal_of(right)


def inspection_notice(book, season):
    seal = seal_of(book)
    return "DISTRICT %s SEASON %s SEAL %s MARKS %d" % (
        book.district,
        season,
        seal,
        len(book._roll),
    )


def lien_roll(book):
    seal = seal_of(book)
    lines = ["DISTRICT %s SEAL %s" % (book.district, seal)]
    for code, rec in book._roll.items():
        lines.append(
            "%s IRON %s POS %s OWNER %s" % (
                code,
                rec["iron"],
                rec["position"],
                rec["owner"],
            )
        )
    return "\n".join(lines)
