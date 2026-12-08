"""Schedule sources shipped with the package."""

GARMENTS = """
schedule GARMENTS
base 12.5%
# preferential origins under the standing trade accord
when origin in "KR|SG|CL" rate 0.0%
when origin == "CN" rate 16.0%
when declared_value > 5000 surcharge 45.00
cap 1800.00
"""

ELECTRONICS = """
schedule ELECTRONICS
base 4.0%
when contains_battery == "yes" surcharge 30.00
when declared_value > 20000 rate 6.5%
"""

SPIRITS = """
schedule SPIRITS
base 22.0%
# excise stacks on top of the ad valorem duty
when litres > 12 surcharge 120.00
when abv > 40 surcharge 65.00
when origin in "FR|IT|ES" rate 18.0%
cap 4000.00
"""

BUILTIN = {
    "GARMENTS": GARMENTS,
    "ELECTRONICS": ELECTRONICS,
    "SPIRITS": SPIRITS,
}
