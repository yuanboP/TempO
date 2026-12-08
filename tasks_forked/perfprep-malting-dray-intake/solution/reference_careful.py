#!/usr/bin/env python3
from pathlib import Path

Path("malting/house.py").write_text(
    '''"""A malt house: cisterns, known maltsters, and the ways barley arrives."""

from __future__ import annotations

from malting.barley import Bin, Dray, DrayNote, Lot, Piece, Sack, Slip
from malting.errors import LightSack, UnknownCistern, UnknownMaltster
from malting.steep import HouseClerk, SteepBook, log_sack


class MaltHouse:
    def __init__(self, cisterns: list[str], maltsters: list[str]) -> None:
        if not cisterns:
            raise ValueError("a house needs at least one cistern")
        self.cisterns = tuple(cisterns)
        self.maltsters = frozenset(maltsters)
        self.clerk = HouseClerk()

    def held(self, ticket: str) -> Sack | None:
        return self.clerk.sack(ticket)

    def _check_cistern(self, cistern: str) -> None:
        if cistern not in self.cisterns:
            raise UnknownCistern(cistern)

    def _check_sack(self, sack: Sack) -> None:
        if sack.maltster not in self.maltsters:
            raise UnknownMaltster(sack.maltster)
        if sack.stones <= 0:
            raise LightSack(sack.ticket)

    def accept_sample(self, sack: Sack, cistern: str) -> Slip:
        self._check_cistern(cistern)
        self._check_sack(sack)
        return log_sack(self.clerk, sack, cistern)

    def fill_from_lot(self, lot: Lot, cistern: str) -> tuple[Slip, ...]:
        self._check_cistern(cistern)
        for sack in lot.sacks:
            self._check_sack(sack)
        with SteepBook(self.clerk, cistern) as book:
            return tuple(book.add_sack(sack) for sack in lot.sacks)

    def fill_from_bin(self, bin: Bin, cistern: str) -> tuple[Slip, ...]:
        self._check_cistern(cistern)
        for sack in bin.sacks:
            self._check_sack(sack)
        with SteepBook(self.clerk, cistern) as book:
            return tuple(book.add_sack(sack) for sack in bin.sacks)

    def fill_from_piece(self, piece: Piece, cistern: str) -> tuple[Slip, ...]:
        self._check_cistern(cistern)
        for sack in piece.sacks:
            self._check_sack(sack)
        with SteepBook(self.clerk, cistern) as book:
            return tuple(book.add_sack(sack) for sack in piece.sacks)

    def fill_from_dray(self, dray: Dray, cistern: str) -> DrayNote:
        self._check_cistern(cistern)
        if dray.maltster not in self.maltsters:
            raise UnknownMaltster(dray.maltster)
        for sack in dray.sacks:
            self._check_sack(sack)
        with SteepBook(self.clerk, cistern) as book:
            slips = tuple(book.add_sack(sack) for sack in dray.sacks)
        return DrayNote(slips=slips)
'''
)
