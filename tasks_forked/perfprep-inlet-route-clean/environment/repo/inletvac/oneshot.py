"""Walk-in / citizen-complaint path: stand up a circuit for one basin."""

from inletvac.circuit import VacuumCircuit


def clean_inlet(inlet, operator="", truck="", tank_litres=2500):
    """Clean a single inlet that is not on a scheduled shift."""
    circuit = VacuumCircuit(tank_litres=tank_litres)
    rec = circuit.draw(inlet)
    return rec._replace(operator=operator, truck=truck)
