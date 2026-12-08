from apiary.models import Frame, Hive


def sample_hive():
    return Hive("OUT-3", [
        Frame("BX-0001", 0, comb_age=1, brood_cells=3100, honey_cells=400),
        Frame("BX-0002", 1, comb_age=4, brood_cells=200, honey_cells=2600),
        Frame("BX-0003", 2, comb_age=0, brood_cells=0, honey_cells=120),
        Frame("BX-0007", 3, comb_age=5, brood_cells=1500, honey_cells=2000),
    ])
