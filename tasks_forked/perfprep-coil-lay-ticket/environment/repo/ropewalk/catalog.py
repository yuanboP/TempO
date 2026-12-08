from ropewalk.table import LaySpec, LayTable


def mill_table():
    """Lay table used on the long walk at the mill."""
    return LayTable(
        [
            LaySpec("hemp", 200, 800, 35.0, 3, 18.0, "tallow"),
            LaySpec("hemp", 801, 2000, 22.0, 3, 28.0, "tallow"),
            LaySpec("hemp", 2001, 6000, 12.0, 4, 44.0, "pine"),
            LaySpec("sisal", 250, 900, 32.0, 3, 19.0, "dry"),
            LaySpec("sisal", 901, 2400, 20.0, 3, 30.0, "dry"),
            LaySpec("sisal", 2401, 7000, 11.0, 4, 48.0, "pine"),
            LaySpec("manila", 300, 1000, 30.0, 3, 20.0, "tallow"),
            LaySpec("manila", 1001, 2800, 18.0, 3, 32.0, "tallow"),
            LaySpec("manila", 2801, 8000, 10.0, 4, 52.0, "pine"),
            LaySpec("coir", 400, 1400, 24.0, 3, 26.0, "dry"),
            LaySpec("coir", 1401, 3600, 14.0, 3, 40.0, "dry"),
            LaySpec("coir", 3601, 9000, 8.0, 4, 60.0, "none"),
            LaySpec("nylon", 150, 600, 40.0, 3, 14.0, "none"),
            LaySpec("nylon", 601, 1800, 26.0, 3, 22.0, "none"),
            LaySpec("nylon", 1801, 5000, 15.0, 4, 36.0, "none"),
            LaySpec("dacron", 180, 700, 38.0, 3, 15.0, "none"),
            LaySpec("dacron", 701, 1900, 24.0, 3, 24.0, "none"),
            LaySpec("dacron", 1901, 5200, 14.0, 4, 38.0, "none"),
            LaySpec("cotton", 120, 500, 42.0, 3, 12.0, "beeswax"),
            LaySpec("cotton", 501, 1500, 28.0, 3, 20.0, "beeswax"),
            LaySpec("cotton", 1501, 4000, 16.0, 4, 34.0, "beeswax"),
            LaySpec("flax", 160, 650, 36.0, 3, 16.0, "tallow"),
            LaySpec("flax", 651, 1700, 23.0, 3, 25.0, "tallow"),
            LaySpec("flax", 1701, 4500, 13.0, 4, 40.0, "tallow"),
        ]
    )
