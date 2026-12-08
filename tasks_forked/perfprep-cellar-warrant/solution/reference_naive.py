from pathlib import Path

ADD = '''

def gauge_warrant(slips):
    from .api import dip_cask

    return [dip_cask(slip) for slip in slips]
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
