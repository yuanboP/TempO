from cordage import catalog
from cordage.types import Coil, EyeSplice, ParcelJob, ProofTicket


_serial = 0


def align_jenny(alley_id, hook_span_cm=None):
    global _serial
    spec = catalog.alley_spec(alley_id)
    _serial += 1
    span = spec.hook_span_cm if hook_span_cm is None else hook_span_cm
    return Jenny(
        alley_id=alley_id,
        serial="J-%04d" % _serial,
        hook_span_cm=span,
        lay=spec.lay,
        twist_register=spec.stilling_turn,
    )


class Jenny:
    def __init__(self, alley_id, serial, hook_span_cm, lay, twist_register):
        self.alley_id = alley_id
        self.serial = serial
        self.hook_span_cm = hook_span_cm
        self.lay = lay
        self.twist_register = twist_register

    def lay_hawser(self, coil):
        return Coil(
            tag=coil.tag,
            strands=coil.strands,
            length_m=coil.length_m,
            circumference_mm=coil.circumference_mm,
            fibre=coil.fibre,
        )

    def proof(self, coil):
        load = (coil.strands * coil.circumference_mm) / 40.0
        held = load < (self.hook_span_cm * 2.0)
        return ProofTicket(coil.tag, load, held, self.serial)

    def splice_eye(self, coil, throat_cm):
        return EyeSplice(coil.tag, int(throat_cm), self.serial)

    def serve(self, coil, turns):
        return ParcelJob(coil.tag, int(turns), self.serial)

    def twist_against(self, diameter_mm, fibre="hemp"):
        grade = catalog.fibre_grade(fibre)
        return round(self.twist_register / 10.0 - diameter_mm * grade.twist_allowance, 3)
