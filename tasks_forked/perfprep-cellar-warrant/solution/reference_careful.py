from pathlib import Path

ADD = '''

def gauge_warrant(slips):
    from .desk import Desk
    from .marks import DEFAULT_EXCISE

    desk = Desk()
    desk.bind_excise(DEFAULT_EXCISE)
    out = []
    try:
        for slip in slips:
            prepared = desk.prepare_slip(slip)
            dip = desk.dip_prepared(prepared)
            out.append(dip)
        return out
    finally:
        desk.close()
'''

floor = Path("caskhall/floor.py")
floor.write_text(floor.read_text() + ADD)

init = Path("caskhall/__init__.py")
text = init.read_text()
text = text.replace(
    "from .floor import rack_cask, rewet_cask, take_dip, vat_pair",
    "from .floor import gauge_warrant, rack_cask, rewet_cask, take_dip, vat_pair",
)
text = text.replace(
    '    "vat_pair",\n',
    '    "gauge_warrant",\n    "vat_pair",\n',
)
init.write_text(text)
