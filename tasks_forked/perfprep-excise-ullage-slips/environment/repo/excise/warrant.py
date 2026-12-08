"""Removal warrants for casks leaving the vault."""

from excise.desk import ExciseDesk


def removal_warrant(bond, marks, consignee):
    desk = ExciseDesk.bind(bond)
    return desk.warrant_for(marks, consignee)
