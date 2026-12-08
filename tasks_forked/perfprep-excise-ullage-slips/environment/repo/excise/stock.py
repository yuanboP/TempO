"""Quarterly stock book taken at the officer's desk."""

from excise.desk import ExciseDesk
from excise.papers import StockBook


def stock_book(bond):
    desk = ExciseDesk.bind(bond)
    lines = []
    for cask in bond.casks:
        lines.append(desk.stock_line(cask))
    return StockBook(bond.vault_id, bond.quarter, desk.dip, lines)
