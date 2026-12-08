"""Lodging a season's paperwork with the registry."""

from .records import harvest_record, inspection_record, treatment_record


def file_inspections(gateway, yard, inspections):
    """Lodge every inspection carried out in *yard*."""
    records = [inspection_record(yard, inspection) for inspection in inspections]
    receipts = gateway.submit_batch(records)
    for inspection, receipt in zip(inspections, receipts):
        inspection.receipt = receipt.reference
    return receipts


def file_treatments(gateway, yard, treatments):
    """Lodge every treatment applied in *yard*."""
    records = [treatment_record(yard, treatment) for treatment in treatments]
    receipts = gateway.submit_batch(records)
    for treatment, receipt in zip(treatments, receipts):
        treatment.receipt = receipt.reference
    return receipts


def file_harvests(gateway, yard, harvests):
    """Lodge every harvest taken from *yard*."""
    records = [harvest_record(yard, harvest) for harvest in harvests]
    receipts = gateway.submit_batch(records)
    for harvest, receipt in zip(harvests, receipts):
        harvest.receipt = receipt.reference
    return receipts


def outstanding(events):
    """The events in *events* that carry no receipt yet."""
    return [event for event in events if event.receipt is None]
