from slateyard.models import Bargain, Sett, Slab


def make_slab(mark: str, vein: str = "Old Vein", length: int = 24, width: int = 12, thick: int = 1) -> Slab:
    return Slab(
        tally_mark=mark,
        vein=vein,
        bed="middle",
        length_in=length,
        width_in=width,
        thickness_in=thick,
        mottling="even",
        dresser="Pritchard",
    )


def make_bargain(*marks: str, sett_id: str = "Cwt-y-bugail", no: int = 14) -> Bargain:
    slabs = [make_slab(m) for m in marks]
    return Bargain(
        sett_id=sett_id,
        bargain_no=no,
        vessel="Mair",
        destination="Porthmadog",
        slabs=slabs,
    )


def sample_sett() -> Sett:
    return Sett(sett_id="Cwt-y-bugail", parish="Ffestiniog", agent="Owens")
