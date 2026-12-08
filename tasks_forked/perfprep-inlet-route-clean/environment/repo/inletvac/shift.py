"""A crew's day on one truck."""

from inletvac.circuit import VacuumCircuit


class OpsShift:
    """Operator + truck holding a primed boom circuit."""

    def __init__(self, operator, truck, tank_litres=2500):
        self.operator = operator
        self.truck = truck
        self.tank_litres = tank_litres
        self.circuit = VacuumCircuit(tank_litres=tank_litres)

    def clean_one(self, inlet):
        rec = self.circuit.draw(inlet)
        return rec._replace(operator=self.operator, truck=self.truck)

    def reclean(self, inlet):
        self.circuit.draw(inlet)
        rec = self.circuit.draw(inlet)
        return rec._replace(
            operator=self.operator,
            truck=self.truck,
            pass_no=2,
        )

    def clean_pair(self, left, right):
        return (self.clean_one(left), self.clean_one(right))
