"""Standing job work: headlines, captions, folios, and single-line proofs."""

from __future__ import annotations

from letterpress.stick import ComposingStick


def compose_line(shop, measure_pts, text, style):
    """Compose one line of copy and cast it as a slug."""
    stick = ComposingStick(shop.case, measure_pts)
    stick.set_style(style)
    stick.compose(text)
    return stick.cast_slug()


def set_headline(shop, job, text):
    stick = shop.crib.take(shop.case, job.measure_pts)
    try:
        stick.set_style("display")
        stick.compose(text)
        return stick.cast_slug()
    finally:
        shop.crib.give(stick)


def set_caption(shop, job, text):
    stick = shop.crib.take(shop.case, job.measure_pts)
    try:
        stick.set_style("italic")
        stick.compose(text)
        return stick.cast_slug()
    finally:
        shop.crib.give(stick)


def set_folio(shop, job, text):
    stick = shop.crib.take(shop.case, job.measure_pts)
    try:
        stick.set_style("roman")
        stick.compose(text)
        return stick.cast_slug()
    finally:
        shop.crib.give(stick)


def set_running_head(shop, job, text):
    stick = shop.crib.take(shop.case, job.measure_pts)
    try:
        stick.set_style("smallcaps")
        stick.compose(text)
        return stick.cast_slug()
    finally:
        shop.crib.give(stick)


def set_dateline(shop, job, text):
    stick = shop.crib.take(shop.case, job.measure_pts)
    try:
        stick.set_style("italic")
        stick.compose(text)
        return stick.cast_slug()
    finally:
        shop.crib.give(stick)
