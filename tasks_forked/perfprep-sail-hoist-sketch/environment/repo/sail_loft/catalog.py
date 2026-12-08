from sail_loft.chest import PlanChest

STOCK = {
    "jib": "LUFF 11.0\nLEECH 10.2\nFOOT 4.4\nGORES 3\n",
    "main": "LUFF 14.5\nLEECH 15.8\nFOOT 8.0\nGORES 5\n",
    "stay": "LUFF 9.5\nLEECH 8.8\nFOOT 3.6\nGORES 3\n",
    "storm": "LUFF 7.2\nLEECH 6.4\nFOOT 2.8\nGORES 2\n",
}


def stock_chest():
    return PlanChest(STOCK)
