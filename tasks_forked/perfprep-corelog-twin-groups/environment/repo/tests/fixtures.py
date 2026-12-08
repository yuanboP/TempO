from stratum.model import Core, Section

SANDSTONE = {"SiO2": 820.0, "Al2O3": 90.0, "K2O": 40.0, "Fe2O3": 50.0}
LIMESTONE = {"CaO": 900.0, "MgO": 60.0, "SiO2": 40.0}
SHALE = {"SiO2": 480.0, "Al2O3": 300.0, "Fe2O3": 120.0, "K2O": 100.0}
IRONSTONE = {"Fe2O3": 700.0, "SiO2": 200.0, "Al2O3": 100.0}


def core(core_id, readings, depth=0.0, borehole="BH-1"):
    return Core(core_id=core_id, borehole=borehole, depth_m=depth, readings=dict(readings))


def section(borehole, specs):
    cores = [
        core("%s-%02d" % (borehole, i), readings, depth=float(i), borehole=borehole)
        for i, readings in enumerate(specs)
    ]
    return Section(borehole=borehole, cores=cores)
