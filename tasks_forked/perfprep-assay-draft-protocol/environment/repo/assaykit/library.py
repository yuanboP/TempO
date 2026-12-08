"""The protocols that ship with the bench."""

VISCOSITY = """
protocol viscosity_screen
temper 21C 30s
dose buffer 40uL
incubate 90s
read absorbance 340nm
dose diluent 15uL
incubate 45s
read absorbance 405nm
"""

TURBIDITY = """
# two reads either side of a quench
protocol turbidity_curve
temper 25C 20s
dose saline 60uL
read scatter 600nm
dose quench 10uL
incubate 30s
read scatter 600nm
read scatter 750nm
"""

STAIN_PANEL = """
protocol stain_panel
temper 30C 60s
dose buffer 25uL
dose stain 12uL
incubate 120s
rinse 2
read fluorescence 488nm
read fluorescence 555nm
"""


def shipped():
    return {
        "viscosity_screen": VISCOSITY,
        "turbidity_curve": TURBIDITY,
        "stain_panel": STAIN_PANEL,
    }
