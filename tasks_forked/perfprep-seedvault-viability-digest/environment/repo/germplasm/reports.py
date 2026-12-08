"""Standing reports the curators run against the vault."""

from .util import active, group_by_chamber, seeds_held, taxa_of


class ReportDesk:
    """Prepares the reports, given a mirror and a terminal to work from."""

    def __init__(self, mirror, terminal):
        self._mirror = mirror
        self._terminal = terminal

    # -- whole-vault reports ------------------------------------------------

    def occupancy_table(self):
        """Lot and seed counts for every chamber still in service."""
        by_chamber = group_by_chamber(self._mirror.lots())
        rows = []
        for chamber in self._mirror.chambers():
            if chamber.decommissioned:
                continue
            held = active(by_chamber.get(chamber.code, ()))
            rows.append(
                {
                    "chamber": chamber.code,
                    "label": chamber.label,
                    "lots": len(held),
                    "seeds": seeds_held(held),
                }
            )
        rows.sort(key=lambda row: row["chamber"])
        return rows

    def quarantine_log(self):
        """Every quarantined lot sitting in a chamber that is still in service."""
        by_chamber = group_by_chamber(self._mirror.lots())
        rows = []
        for chamber in self._mirror.chambers():
            if chamber.decommissioned:
                continue
            for lot in by_chamber.get(chamber.code, ()):
                if lot.quarantined:
                    rows.append(
                        {"chamber": chamber.code, "lot": lot.lot_id, "taxon": lot.taxon}
                    )
        rows.sort(key=lambda row: (row["chamber"], row["lot"]))
        return rows

    def coldest_first(self):
        """Chambers still in service, coldest setpoint first, then by code."""
        in_service = [c for c in self._mirror.chambers() if not c.decommissioned]
        in_service.sort(key=lambda chamber: (chamber.setpoint_c, chamber.code))
        return [chamber.code for chamber in in_service]

    def taxon_spread(self):
        """Taxon -> the chamber codes holding it."""
        by_chamber = group_by_chamber(self._mirror.lots())
        spread = {}
        for chamber in self._mirror.chambers():
            if chamber.decommissioned:
                continue
            for lot in active(by_chamber.get(chamber.code, ())):
                spread.setdefault(lot.taxon, set()).add(chamber.code)
        return {taxon: sorted(codes) for taxon, codes in sorted(spread.items())}

    def duplication_gaps(self, floor=2):
        """Taxa held in fewer than `floor` chambers still in service."""
        spread = self.taxon_spread()
        return sorted(taxon for taxon, codes in spread.items() if len(codes) < floor)

    # -- single chamber -----------------------------------------------------

    def chamber_lots(self, code):
        """Every lot held against chamber `code`."""
        return self._terminal.scan_chamber(code)

    def chamber_audit(self, code):
        """Counts and taxa for one chamber."""
        held = active(self.chamber_lots(code))
        return {
            "chamber": code,
            "lots": len(held),
            "seeds": seeds_held(held),
            "taxa": taxa_of(held),
        }

    def restock_plan(self, code, floor):
        """Lots in one chamber sitting under `floor` seeds."""
        plan = []
        for lot in active(self.chamber_lots(code)):
            if lot.seeds < floor:
                plan.append(
                    {
                        "lot": lot.lot_id,
                        "taxon": lot.taxon,
                        "short_by": floor - lot.seeds,
                    }
                )
        plan.sort(key=lambda row: row["lot"])
        return plan
