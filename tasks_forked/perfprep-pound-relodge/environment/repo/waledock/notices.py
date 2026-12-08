from typing import List, Tuple

from waledock.binding import SillBook
from waledock.types import Craft, PassageScore
from waledock.clearance import score_craft


def board_lines(book: SillBook) -> Tuple[str, ...]:
    lines: List[str] = [
        "circular {0}".format(book.circular_id),
        "chamber beam {0:.2f}".format(book.chamber_beam),
    ]
    for pound_id in sorted(book.posts):
        post = book.posts[pound_id]
        lines.append(
            "{0} sill {1:.2f} from {2} stations".format(
                pound_id, post.water, ",".join(post.stations)
            )
        )
    return tuple(lines)


def refuse_reason(craft: Craft, book: SillBook) -> str:
    score = score_craft(craft, book)
    if score.clears:
        return ""
    parts: List[str] = []
    if score.headroom <= 0.0:
        parts.append("draft {0:.2f} against sill {1:.2f}".format(score.draft, score.sill_water))
    if craft.beam > book.chamber_beam:
        parts.append("beam {0:.2f} against chamber {1:.2f}".format(craft.beam, book.chamber_beam))
    return "; ".join(parts)


def rank_waiting(crafts: List[Craft], book: SillBook) -> List[PassageScore]:
    scored = [score_craft(craft, book) for craft in crafts]
    scored.sort(key=lambda s: (-int(s.clears), -s.headroom, s.craft_id))
    return scored
