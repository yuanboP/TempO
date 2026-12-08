"""Sample shelf ledger used by the tests."""


def demo_lines(count=24):
    lines = ["# code|cooperage|fill_year|strength|residue|oak|curve"]
    houses = ["Bergeron", "Thoss", "Kaneda", "Vallen"]
    for i in range(count):
        code = "CK-%03d" % (100 + i)
        curve = ",".join("%.2f" % (0.40 + ((i * 3 + k) % 11) * 0.15) for k in range(6))
        lines.append("%s|%s|%d|%.2f|%.2f|%d|%s" % (
            code,
            houses[i % len(houses)],
            1998 + (i % 19),
            58.0 + (i % 17) * 0.35,
            1.5 + (i % 9) * 0.40,
            3 + (i % 7),
            curve,
        ))
    return lines
