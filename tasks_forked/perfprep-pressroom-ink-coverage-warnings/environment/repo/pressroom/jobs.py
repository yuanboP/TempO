"""Jobs booked onto a press: a stack of forms plus separation data."""

from dataclasses import dataclass, field

from .press import press as get_press
from .stock import stock as get_stock


@dataclass
class Form:
    index: int
    pages: list = field(default_factory=list)
    densities: dict = field(default_factory=dict)


@dataclass
class Job:
    name: str
    press: object
    stock: object
    separations: dict = field(default_factory=dict)
    forms: list = field(default_factory=list)


def build_job(name, press_name, stock_name, form_count, page_step=8):
    """Book a job: forms are numbered from zero, pages run in reading order."""
    p = get_press(press_name)
    s = get_stock(stock_name)
    separations = {u: 150 + 25 * i for i, u in enumerate(p.units)}
    forms = []
    for f in range(form_count):
        start = f * page_step + 1
        pages = list(range(start, start + page_step))
        densities = {}
        for i, u in enumerate(p.units):
            densities[u] = round(min(0.99, 0.42 + ((f * 13 + i * 29) % 47) / 78.0), 4)
        forms.append(Form(f, pages, densities))
    return Job(name, p, s, separations, forms)
